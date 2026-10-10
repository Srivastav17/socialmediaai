"""Reel renderer — narrated, multi-slide vertical videos.

build_reel() is the real deal:
  script (LLM) -> per slide: text-free AI background + on-screen headline (drawn
  by ffmpeg, never baked into the image) + Indian-accent voiceover (TTS) ->
  concatenate slides -> mix a soft music bed under the narration -> 1080x1920 MP4.

image_to_reel() remains as a simple single-image fallback.

All ffmpeg runs use relative paths with cwd=BASE_DIR so Windows drive-letter
colons never break the filtergraph.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from config import config
from modules import assets_lib, image_generator, planner, voice

log = logging.getLogger("smai.reel")

FONT = config.REEL_FONT  # relative, e.g. assets/reel_font.ttf
TEAL = "0x0EA5A4"


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _run(cmd: list[str]) -> bool:
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(config.BASE_DIR))
    if proc.returncode != 0:
        log.warning("ffmpeg failed: %s", proc.stderr[-700:])
    return proc.returncode == 0


def _rel(p: Path) -> str:
    """Path for ffmpeg with forward slashes. Project files become relative (so the
    filtergraph never sees a Windows drive colon); external files (e.g. demo assets
    outside the project) stay absolute — fine for -i inputs."""
    p = Path(p)
    try:
        return str(p.relative_to(config.BASE_DIR)).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


def _wrap(text: str, width: int = 16, max_lines: int = 3) -> str:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= width:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines[:max_lines])


def _generate_hook_video(prompt: str, out: Path, attempts: int = 3) -> Path:
    """Generate a short cinematic AI-video hook clip with Sora.

    Retries transient failures (queue/capacity blips, timeouts) before giving up,
    since Sora often returns 'failed'/raises when busy but succeeds on a retry.
    """
    from openai import OpenAI
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    cinematic = (
        "Cinematic, smooth slow camera motion, shallow depth of field, warm natural "
        f"light, professional healthcare mood. {prompt} "
        "Absolutely no text, no captions, no logos, no signage."
    )
    last_err: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            v = client.videos.create_and_poll(
                model=config.SORA_MODEL, prompt=cinematic,
                seconds=config.SORA_SECONDS, size=config.SORA_SIZE,
            )
            if v.status != "completed":
                raise RuntimeError(f"Sora returned status {v.status}: {getattr(v, 'error', '')}")
            client.videos.download_content(v.id, variant="video").write_to_file(str(out))
            log.info("Sora hook video generated: %s (attempt %d)", out, attempt)
            return out
        except Exception as e:  # noqa: BLE001
            last_err = e
            log.warning("Sora attempt %d/%d failed: %s", attempt, attempts, e)
    raise RuntimeError(f"Sora failed after {attempts} attempts: {last_err}") from last_err


def _headline(headline_txt: Path, y: str = "h-th-250") -> str:
    """Modern reel caption: centered multi-line white text in a tight teal pill,
    with an outline + drop shadow for depth and readability over any background."""
    return (
        f"drawtext=fontfile={FONT}:textfile={_rel(headline_txt)}:"
        f"fontcolor=white:fontsize=64:text_align=C:line_spacing=4:"
        f"borderw=3:bordercolor=black@0.85:"
        f"shadowcolor=black@0.45:shadowx=2:shadowy=3:"
        f"box=1:boxcolor={TEAL}@0.88:boxborderw=26:"
        f"x=(w-text_w)/2:y={y}"
    )


# Backwards-compatible alias.
def _drawtext(headline_txt: Path) -> str:
    return _headline(headline_txt)


def _logo_filter(base_label: str, logo_idx: int) -> tuple[str, str, list[str]]:
    """Overlay the brand logo (top-centre) onto `base_label`. Returns the filter
    snippet to append, the final video label, and the extra ffmpeg input args.
    Falls back to a no-op (just pixel-format) when the logo file is absent."""
    if not config.REEL_LOGO.exists():
        return f";[{base_label}]format=yuv420p[v]", "v", []
    snippet = (f";[{logo_idx}:v]scale={config.REEL_LOGO_WIDTH}:-1[lg];"
               f"[{base_label}][lg]overlay=(W-w)/2:{config.REEL_LOGO_Y},format=yuv420p[v]")
    return snippet, "v", ["-loop", "1", "-i", _rel(config.REEL_LOGO)]


def _render_slide_video(video: Path, voice_mp3: Path, headline_txt: Path, out: Path, dur: float) -> bool:
    """Render a slide whose background is an AI video (looped to narration length),
    with the headline overlaid and our voiceover as audio (Sora's audio dropped)."""
    base = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"{_drawtext(headline_txt)}[vtxt]")
    lf, vlabel, logo_in = _logo_filter("vtxt", 2)
    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", _rel(video), "-i", _rel(voice_mp3), *logo_in,
        "-filter_complex", base + lf, "-map", f"[{vlabel}]", "-map", "1:a",
        "-t", f"{dur:.2f}", "-r", "30",
        "-c:v", "libx264", "-crf", config.REEL_CRF, "-preset", config.REEL_PRESET, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", _rel(out),
    ]
    return _run(cmd)


def _render_slide(bg: Path, voice_mp3: Path, headline_txt: Path, out: Path,
                  dur: float, fg_width: int = 920) -> bool:
    base = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"gblur=sigma=30,eq=brightness=-0.18[bg];"
        f"[0:v]scale={fg_width}:-1[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2-180[base];"
        f"[base]{_headline(headline_txt)}[vtxt]"
    )
    lf, vlabel, logo_in = _logo_filter("vtxt", 2)
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", _rel(bg), "-i", _rel(voice_mp3), *logo_in,
        "-filter_complex", base + lf, "-map", f"[{vlabel}]", "-map", "1:a",
        "-t", f"{dur:.2f}", "-r", "30",
        "-c:v", "libx264", "-crf", config.REEL_CRF, "-preset", config.REEL_PRESET, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        _rel(out),
    ]
    return _run(cmd)


# Where in the cropped screenshot to push the zoom toward (fx, fy in 0..1).
_FOCUS = {
    "top": (0.5, 0.18), "center": (0.5, 0.5), "middle": (0.5, 0.5),
    "bottom": (0.5, 0.82), "left": (0.22, 0.5), "right": (0.8, 0.5),
    "topleft": (0.2, 0.2), "topright": (0.82, 0.2),
    "bottomleft": (0.2, 0.8), "bottomright": (0.82, 0.8),
}


def _render_screenshot_slide(shot: Path, voice_mp3: Path, headline_txt: Path,
                             out: Path, dur: float, focus: str = "center") -> bool:
    """Render a desktop-UI screenshot for a vertical reel: drop the left nav,
    upscale for headroom, then slow-zoom into the focus region so the actual
    feature is large and legible on a phone. Headline at the bottom."""
    fps = 30
    frames = max(int(dur * fps), 1)
    fx, fy = _FOCUS.get((focus or "center").lower(), (0.5, 0.5))
    base = (
        # Main panel only (skip ~13% left nav + a little chrome), upscaled for zoom.
        f"[0:v]crop=iw*0.86:ih*0.94:iw*0.13:ih*0.03,scale=2400:-1,"
        f"zoompan=z='min(1.08+0.0011*in,1.5)':d={frames}:"
        f"x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}':s=1080x675:fps={fps}[fg];"
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"gblur=sigma=30,eq=brightness=-0.28[bg];"
        f"[bg][fg]overlay=(W-w)/2:430[base];"
        f"[base]{_headline(headline_txt)}[vtxt]"
    )
    lf, vlabel, logo_in = _logo_filter("vtxt", 2)
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", _rel(shot), "-i", _rel(voice_mp3), *logo_in,
        "-filter_complex", base + lf, "-map", f"[{vlabel}]", "-map", "1:a",
        "-t", f"{dur:.2f}", "-r", str(fps),
        "-c:v", "libx264", "-crf", config.REEL_CRF, "-preset", config.REEL_PRESET, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        _rel(out),
    ]
    return _run(cmd)


# Pleasant, license-free chord progression (C - G - Am - F), Hz per chord.
_PROGRESSION = [
    [261.63, 329.63, 392.00],   # C
    [196.00, 246.94, 293.66],   # G
    [220.00, 261.63, 329.63],   # Am
    [174.61, 220.00, 261.63],   # F
]


def _build_music_bed(total: float, work: Path) -> Path | None:
    """Synthesize a soft chord-progression music bed covering `total` seconds."""
    work.mkdir(parents=True, exist_ok=True)
    cd = 3.0  # seconds per chord
    segs = []
    for i, notes in enumerate(_PROGRESSION):
        expr = "+".join(f"0.22*sin(2*PI*{f}*t)" for f in notes)
        seg = work / f"chord_{i}.wav"
        ok = _run([
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"aevalsrc={expr}:s=44100:d={cd}",
            "-af", f"afade=t=in:st=0:d=0.5,afade=t=out:st={cd-0.6:.1f}:d=0.6,lowpass=f=2600",
            "-c:a", "pcm_s16le", _rel(seg),
        ])
        if not ok:
            return None
        segs.append(seg)
    listf = work / "music_list.txt"
    listf.write_text("".join(f"file '{s.name}'\n" for s in segs), encoding="utf-8")
    prog = work / "prog.wav"
    if not _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", _rel(listf),
                 "-c", "copy", _rel(prog)]):
        return None
    loops = int(total // (cd * len(_PROGRESSION))) + 2
    bed = work / "bed.wav"
    if not _run(["ffmpeg", "-y", "-stream_loop", str(loops), "-i", _rel(prog),
                 "-t", f"{total:.2f}", "-c:a", "pcm_s16le", _rel(bed)]):
        return None
    return bed


def _add_music(voiced: Path, out: Path, total: float, work: Path) -> bool:
    """Mix music under narration: voice boosted, music a real bed that ducks under
    the voice, then loudness-normalized so the whole thing is properly loud."""
    vg, mg, lufs = config.REEL_VOICE_GAIN, config.REEL_MUSIC_GAIN, config.REEL_LOUDNESS
    afmt = "aformat=sample_rates=44100:channel_layouts=stereo"

    if config.REEL_MUSIC_FILE.exists():
        music = config.REEL_MUSIC_FILE
        inputs = ["-i", _rel(voiced), "-stream_loop", "-1", "-i", _rel(music)]
    else:
        bed = _build_music_bed(total, work)
        if bed is None:
            return False
        inputs = ["-i", _rel(voiced), "-i", _rel(bed)]

    # Gentle ducking (high threshold, low ratio) so the music stays clearly audible
    # under the voice instead of disappearing whenever someone speaks.
    fc = (
        f"[0:a]volume={vg},{afmt},asplit=2[v1][vsc];"
        f"[1:a]volume={mg},{afmt},atrim=0:{total:.2f}[mraw];"
        "[mraw][vsc]sidechaincompress=threshold=0.2:ratio=2:attack=30:release=350:makeup=1[mduck];"
        f"[v1][mduck]amix=inputs=2:normalize=0:duration=first[mx];"
        f"[mx]loudnorm=I={lufs}:TP=-1.0:LRA=11[a]"
    )
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", fc,
           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           _rel(out)]
    return _run(cmd)


def build_reel(brand: dict, draft: dict, n_slides: int | None = None,
               video_mode: str = "hook") -> Path:
    """Render a narrated multi-slide reel for a draft. Returns the mp4 path.

    video_mode: 'none' = all image slides; 'hook' = AI video on slide 1 only;
    'all' = every slide is AI video (most cinematic + most expensive).
    """
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg not found on PATH — install it to make reels.")
    n_slides = n_slides or config.REEL_SLIDES
    slides = planner.generate_reel_script(brand, draft["slot"], n_slides)

    work = config.IMAGES_DIR / f"reel_{draft['id']}"
    work.mkdir(parents=True, exist_ok=True)
    clips, total = [], 0.0
    # Track AI-video slides: how many we attempted vs how many actually rendered
    # as Sora video (vs fell back to an image). Recorded on the draft so the UI
    # can tell the user when the AI hook silently degraded to an image.
    ai_wanted = ai_rendered = 0
    ai_error = ""

    for i, s in enumerate(slides):
        vmp3 = voice.synthesize(s["narration"], work / f"voice_{i}.mp3")
        dur = max(voice.audio_duration(vmp3) + 0.4, 2.6)
        htxt = work / f"head_{i}.txt"
        htxt.write_text(_wrap(s["headline"]), encoding="utf-8")
        clip = work / f"slide_{i}.mp4"

        ok = False
        # Priority 1: a REAL product screenshot the script chose for this slide.
        shot = assets_lib.resolve_screenshot(s.get("screenshot", ""))
        if shot:
            ok = _render_screenshot_slide(shot, vmp3, htxt, clip, dur,
                                          focus=s.get("focus", "center"))
            if ok:
                log.info("Slide %d uses real screenshot: %s (focus=%s)",
                         i, shot.name, s.get("focus", "center"))

        # Priority 2: AI video (Sora) for the hook / all slides, per video_mode.
        use_video = not ok and (video_mode == "all" or (video_mode == "hook" and i == 0))
        if use_video:
            ai_wanted += 1
            try:
                vid = _generate_hook_video(s["bg_prompt"], work / f"video_{i}.mp4")
                ok = _render_slide_video(vid, vmp3, htxt, clip, dur)
                if ok:
                    ai_rendered += 1
                else:
                    ai_error = ai_error or f"slide {i}: video render (ffmpeg) failed"
                    log.warning("Sora slide %d render failed; using an image instead.", i)
            except Exception as e:  # noqa: BLE001
                ai_error = ai_error or f"slide {i}: {e}"
                log.warning("Sora slide %d failed (%s); using an image instead.", i, e)

        # Priority 3: a generated AI image (portrait + high quality for reels).
        if not ok:
            bg = work / f"bg_{i}.png"
            image_generator.generate_image(s["bg_prompt"], bg, size=config.REEL_IMAGE_SIZE)
            ok = _render_slide(bg, vmp3, htxt, clip, dur, fg_width=1080)
        if not ok:
            raise RuntimeError(f"Failed to render slide {i}")
        clips.append(clip)
        total += dur

    # Concatenate slides (same codec/params -> stream copy).
    listfile = work / "list.txt"
    listfile.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    voiced = work / "voiced.mp4"
    if not _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                 "-i", _rel(listfile), "-c", "copy", _rel(voiced)]):
        raise RuntimeError("Failed to concatenate slides")

    out = config.IMAGES_DIR / f"reel-{draft['id']}.mp4"
    if not _add_music(voiced, out, total, work):
        # If music mux fails, ship the voiced reel anyway.
        shutil.copy(voiced, out)

    # Record AI-video outcome on the draft so callers/UI can surface a degrade.
    draft["ai_video_wanted"] = ai_wanted
    draft["ai_video_rendered"] = ai_rendered
    draft["ai_video_error"] = ai_error if ai_rendered < ai_wanted else ""
    if ai_wanted and ai_rendered < ai_wanted:
        log.warning("Reel %s: %d/%d AI-video slide(s) fell back to image (%s)",
                    draft["id"], ai_rendered, ai_wanted, ai_error)
    log.info("Reel built: %s (%d slides, %.1fs)", out, len(slides), total)
    return out


def image_to_reel(image_path: str | Path, out_path: str | Path, duration: int = 7) -> Path:
    """Simple single-image vertical reel (Ken Burns), silent fallback."""
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg not found on PATH.")
    fps = 30
    fancy = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"gblur=sigma=25,eq=brightness=-0.08[bg];[0:v]scale=1040:-1[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"zoompan=z='min(1.0+0.00035*in,1.18)':d=1:x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps},format=yuv420p[v]"
    )
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(duration),
        "-filter_complex", fancy, "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-crf", config.REEL_CRF, "-preset", config.REEL_PRESET, "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", "128k", "-shortest", str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr[-400:]}")
    return Path(out_path)
