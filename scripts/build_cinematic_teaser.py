"""
DocuMind AI v3.0 — 28-Second Cinematic Product Teaser Generator
Produces:
  1. video/DocuMind_AI_Cinematic_Teaser_1080p.mp4  (1920x1080, 30fps, H.264 + AAC 48kHz stereo)
  2. video/documind-ai-preview.mp4                 (1280x720, 30fps, H.264 fast-start portfolio preview)

Preserves existing video/DocuMind_AI_v3.0_Product_Demonstration.mp4 and
video/DocuMind_AI_v3.0_Launch_Teaser.mp4 untouched.
"""

from __future__ import annotations

import asyncio
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
VIDEO_DIR = ROOT / "video"
WORK = VIDEO_DIR / "cinematic_work"

W, H = 1920, 1080
FPS = 30
SR = 48000
VOICE = "en-US-AndrewNeural"

# Palette — The Knowledge Atelier
DARK_BG = (13, 16, 18)
LIGHT_BG = (250, 248, 244)
JADE = (45, 212, 191)
JADE_DEEP = (15, 118, 110)
INK_DARK = (22, 25, 29)
PAPER = (244, 241, 234)
MUTED_LIGHT = (168, 177, 186)


def _font(size: int, bold: bool = False, serif: bool = False) -> ImageFont.FreeTypeFont:
    if serif:
        cands = [
            "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
            "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
        ]
    else:
        cands = [
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ]
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _draw_logo_badge(draw: ImageDraw.ImageDraw, x: int, y: int, s: int, accent=JADE, inner=DARK_BG) -> None:
    draw.rounded_rectangle([x, y, x + s, y + s], radius=int(s * 0.24), fill=accent)
    px, py = x + int(s * 0.26), y + int(s * 0.19)
    pw, ph = int(s * 0.48), int(s * 0.62)
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=max(4, int(s * 0.08)), fill=inner)
    lw = max(2, int(s * 0.045))
    draw.line([px + pw * 0.22, py + ph * 0.40, px + pw * 0.78, py + ph * 0.40], fill=accent, width=lw)
    draw.line([px + pw * 0.22, py + ph * 0.58, px + pw * 0.64, py + ph * 0.58], fill=accent, width=lw)
    draw.line([px + pw * 0.22, py + ph * 0.76, px + pw * 0.52, py + ph * 0.76], fill=accent, width=lw)
    r = max(3, int(s * 0.055))
    cx, cy = px + int(pw * 0.74), py + int(ph * 0.76)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent)


def make_opening_plate() -> Path:
    """Scene 1 (0-4s): Overwhelming layered documents drifting in depth + bold hook."""
    base = Image.new("RGB", (W, H), DARK_BG)
    # Soft radial jade glow in center
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 520, H // 2 - 360, W // 2 + 520, H // 2 + 360], fill=(15, 118, 110, 52))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(base, "RGBA")

    # Drifting paper stack cards representing dense documents
    rng = np.random.default_rng(7)
    cards = [
        (110, 120, 320, 420, -10),
        (260, 540, 300, 390, 7),
        (1490, 90, 330, 430, 9),
        (1340, 520, 310, 400, -6),
        (60, 620, 260, 340, -14),
        (1610, 560, 270, 350, 12),
        (520, -60, 280, 340, 5),
        (1120, -40, 280, 340, -7),
        (560, 790, 280, 330, -5),
        (1110, 810, 290, 330, 8),
    ]
    for cx, cy, cw, ch, angle in cards:
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=14, fill=(28, 33, 38, 185), outline=(66, 78, 88, 160), width=2)
        cd.rectangle([24, 28, int(cw * 0.62), 38], fill=(45, 212, 191, 95))
        y = 66
        while y < ch - 36:
            lw = int(cw * rng.uniform(0.45, 0.80))
            cd.rectangle([24, y, lw, y + 7], fill=(168, 177, 186, 48))
            y += 22
        rot = card.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        base.paste(rot, (cx, cy), rot)

    # Dark vignette scrim behind center headline for crisp contrast
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    sd.rounded_rectangle([320, 330, W - 320, 750], radius=36, fill=(10, 12, 14, 170))
    scrim = scrim.filter(ImageFilter.GaussianBlur(radius=30))
    base = Image.alpha_composite(base.convert("RGBA"), scrim).convert("RGB")
    draw = ImageDraw.Draw(base)

    draw.text((W // 2, 415), "DOCUMIND AI  ·  v3.0", font=_font(24, bold=True), fill=JADE, anchor="mm")
    draw.text((W // 2, 515), "Your documents hold", font=_font(84, bold=False, serif=True), fill=PAPER, anchor="mm")
    draw.text((W // 2, 615), "more than answers.", font=_font(84, bold=True, serif=True), fill=JADE, anchor="mm")

    out = WORK / "plate_01_hook.png"
    base.save(out)
    return out


def make_framed_shot(
    shot_name: str,
    out_name: str,
    kicker: str,
    headline: str,
    meta: str,
    dark_frame: bool = False,
) -> Path:
    """Wrap a real DocuMind AI screenshot in an editorial cinema frame with bold muted-friendly captions."""
    bg = DARK_BG if dark_frame else (240, 236, 228)
    card_bg = (22, 26, 30) if dark_frame else (255, 255, 255)
    fg = PAPER if dark_frame else INK_DARK
    accent = JADE if dark_frame else JADE_DEEP
    sub = MUTED_LIGHT if dark_frame else (82, 91, 100)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas, "RGBA")

    # Place real screenshot large and crisp
    shot_path = SHOTS / shot_name
    shot = Image.open(shot_path).convert("RGB")
    max_w, max_h = W - 120, H - 150
    shot.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    px = (W - shot.width) // 2
    py = 44

    # Soft shadow + border
    draw.rounded_rectangle([px - 4, py + 8, px + shot.width + 4, py + shot.height + 16], radius=18, fill=(0, 0, 0, 55))
    canvas.paste(shot, (px, py))
    draw.rounded_rectangle([px - 2, py - 2, px + shot.width + 2, py + shot.height + 2], radius=16, outline=(190, 183, 170) if not dark_frame else (58, 66, 76), width=3)

    # Bottom editorial caption strip (crisp readability even with audio muted!)
    strip_y = H - 128
    draw.rounded_rectangle([72, strip_y, W - 72, H - 28], radius=18, fill=(*card_bg, 240), outline=(accent[0], accent[1], accent[2], 95), width=2)
    draw.rectangle([98, strip_y + 24, 105, H - 52], fill=accent)
    draw.text((126, strip_y + 18), kicker.upper(), font=_font(18, bold=True), fill=accent)
    draw.text((126, strip_y + 42), headline, font=_font(34, bold=True, serif=False), fill=fg)
    draw.text((W - 108, strip_y + 52), meta, font=_font(20, bold=False), fill=sub, anchor="rm")

    out = WORK / out_name
    canvas.save(out)
    return out


def make_closing_plate() -> Path:
    """Scene 6 (23-28s): Official brand mark reveal + closing statement."""
    base = Image.new("RGB", (W, H), DARK_BG)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 480, H // 2 - 340, W // 2 + 480, H // 2 + 340], fill=(15, 118, 110, 62))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=95))
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(base)

    draw.rounded_rectangle([58, 58, W - 58, H - 58], radius=30, outline=(42, 48, 56), width=2)
    _draw_logo_badge(draw, W // 2 - 58, 190, 116, accent=JADE, inner=DARK_BG)

    draw.text((W // 2, 370), "DocuMind AI", font=_font(82, bold=True, serif=True), fill=PAPER, anchor="mm")
    draw.text((W // 2, 468), "From information to understanding.", font=_font(44, bold=False, serif=True), fill=JADE, anchor="mm")
    draw.text((W // 2, 565), "Discover what your knowledge can become.", font=_font(30, bold=False), fill=MUTED_LIGHT, anchor="mm")

    draw.rectangle([W // 2 - 90, 645, W // 2 + 90, 649], fill=JADE)
    draw.text(
        (W // 2, 710),
        "v3.0 Release Candidate  ·  The Knowledge Atelier",
        font=_font(24, bold=True),
        fill=PAPER,
        anchor="mm",
    )
    draw.text(
        (W // 2, 756),
        "Om Kiran Kadam   ·   github.com/Omkadam01/DocuMind-AI",
        font=_font(22),
        fill=MUTED_LIGHT,
        anchor="mm",
    )

    out = WORK / "plate_06_closing.png"
    base.save(out)
    return out


def render_ken_burns(ffmpeg: str, img_path: Path, out_mp4: Path, dur: float, zoom_dir: str = "in", fade_in: float = 0.28, fade_out: float = 0.28) -> None:
    """Smooth 30fps Ken Burns camera motion with subtle editorial crossfade."""
    frames = int(round(dur * FPS))
    if zoom_dir == "in":
        z_expr = f"1.0+0.055*(on/{max(1, frames)})"
    elif zoom_dir == "out":
        z_expr = f"1.055-0.055*(on/{max(1, frames)})"
    else:
        z_expr = "1.03"
    fo_start = max(0.05, dur - fade_out)
    vf = (
        f"scale=2160:1215,zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
        f"fade=t=in:st=0:d={fade_in:.2f},fade=t=out:st={fo_start:.2f}:d={fade_out:.2f},format=yuv420p"
    )
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error", "-i", str(img_path),
            "-vf", vf, "-frames:v", str(frames), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out_mp4),
        ],
        check=True,
    )


async def synth_voice(text: str, out_mp3: Path) -> None:
    if out_mp3.exists() and out_mp3.stat().st_size > 1000:
        return
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text=text, voice=VOICE, rate="-2%", pitch="-1Hz")
            await comm.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 500:
                return
        except Exception:
            await asyncio.sleep(1.5 * (attempt + 1))


def decode_pcm48(ffmpeg: str, path: Path) -> np.ndarray:
    res = subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "2", "pipe:1"],
        capture_output=True, check=True,
    )
    return (np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def make_score_28s(dur: float) -> np.ndarray:
    n = int(SR * dur)
    chords = [
        [130.81, 196.00, 246.94, 329.63],  # Cmaj7
        [110.00, 164.81, 196.00, 261.63],  # Am7
        [87.31,  130.81, 174.61, 220.00],  # Fmaj7
        [98.00,  146.83, 196.00, 293.66],  # G6
    ]
    bar = dur / len(chords)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    for ci, freqs in enumerate(chords):
        s = int(ci * bar * SR)
        e = min(n, int((ci + 1) * bar * SR))
        lt = np.arange(e - s, dtype=np.float32) / SR
        fn = min((e - s) // 3, int(1.2 * SR))
        env = np.ones(e - s, dtype=np.float32)
        env[:fn] = np.sin(np.linspace(0, np.pi / 2, fn)) ** 2
        env[-fn:] = np.cos(np.linspace(0, np.pi / 2, fn)) ** 2
        pl = np.zeros(e - s, dtype=np.float32)
        pr = np.zeros(e - s, dtype=np.float32)
        for fi, f in enumerate(freqs):
            w = 0.28 / (1.0 + fi * 0.25)
            det = 1.0 + (0.002 if fi % 2 == 0 else -0.002)
            pl += w * np.sin(2 * np.pi * f * lt)
            pr += w * np.sin(2 * np.pi * f * det * lt)
        pulse = (0.14 * np.exp(-((lt % 1.0) * 4.5)) * np.sin(2 * np.pi * (freqs[0] * 0.5) * lt)).astype(np.float32)
        L[s:e] += (pl + pulse) * env
        R[s:e] += (pr + pulse) * env
    m = np.stack([L, R], axis=1)
    m[: int(0.8 * SR)] *= np.linspace(0, 1, int(0.8 * SR))[:, None]
    m[-int(2.2 * SR) :] *= np.linspace(1, 0, int(2.2 * SR))[:, None]
    return (m / (float(np.max(np.abs(m))) or 1.0)) * 0.28


def make_chime(freq: float, dur: float, gain: float = 0.16) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.sin(np.minimum(t / 0.025, 1.0) * np.pi / 2) * np.exp(-t * 3.0)
    s = env * (0.72 * np.sin(2 * np.pi * freq * t) + 0.28 * np.sin(2 * np.pi * freq * 1.5 * t)) * gain
    return np.stack([s * 0.95, s], axis=1)


def write_wav(path: Path, arr: np.ndarray) -> None:
    pcm = (np.clip(arr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


async def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    WORK.mkdir(parents=True, exist_ok=True)

    # Generate cinematic plates from real v3.0 screenshots
    p_hook = make_opening_plate()
    p_lib = make_framed_shot("06_document_library_light.png", "plate_02_lib.png", "Multi-Document Workspace", "Upload, deduplicate, and index every source.", "PDF · DOCX · TXT · MD")
    p_qa = make_framed_shot("03_workspace_chat_light.png", "plate_03_qa.png", "Source-Grounded Answers", "Ask complex questions with live SSE streaming.", "Hybrid RAG · Groq LLaMA 3.3")
    p_ev_l = make_framed_shot("04_evidence_inspector_light.png", "plate_04_ev_l.png", "Evidence Inspector", "Verify every claim against its exact source page.", "Inline [C1] Citations")
    p_ev_d = make_framed_shot("05_workspace_inspector_dark.png", "plate_04_ev_d.png", "Evidence Inspector · Dark Mode", "Light & graphite dark themes built for focus.", "The Knowledge Atelier", dark_frame=True)
    p_res = make_framed_shot("07_research_studio_light.png", "plate_05a_res.png", "Research Studio", "Synthesize across documents in seconds.", "7 Analysis Modes")
    p_stu = make_framed_shot("08_study_studio_light.png", "plate_05b_stu.png", "Study Studio", "Flashcards, scored quizzes, and notes.", "Active Learning")
    p_art = make_framed_shot("09_artifacts_light.png", "plate_05c_art.png", "Artifacts & Exports", "Editable reports with citations preserved.", "MD · TXT · CSV · PDF · DOCX")
    p_cmd = make_framed_shot("11_command_palette_light.png", "plate_05d_cmd.png", "Command Palette", "Navigate every studio from the keyboard.", "Ctrl / ⌘ K")
    p_close = make_closing_plate()

    # Exact 28.0s storyboard
    plan = [
        (p_hook, 4.0, "in",  0.35, 0.25),   # 0–4s
        (p_lib,  4.0, "in",  0.22, 0.22),   # 4–8s
        (p_qa,   5.0, "out", 0.22, 0.22),   # 8–13s
        (p_ev_l, 2.7, "in",  0.20, 0.18),   # 13–15.7s
        (p_ev_d, 2.3, "out", 0.18, 0.20),   # 15.7–18s
        (p_res,  1.25, "in", 0.12, 0.12),   # 18–19.25s
        (p_stu,  1.25, "out", 0.12, 0.12),  # 19.25–20.5s
        (p_art,  1.25, "in", 0.12, 0.12),   # 20.5–21.75s
        (p_cmd,  1.25, "out", 0.12, 0.18),  # 21.75–23s
        (p_close, 5.0, "in", 0.28, 0.55),   # 23–28s
    ]
    segs = []
    for i, (img, dur, zd, fi, fo) in enumerate(plan):
        out_s = WORK / f"seg_{i:02d}.mp4"
        render_ken_burns(ffmpeg, img, out_s, dur, zd, fi, fo)
        segs.append(out_s)

    list_file = WORK / "concat.txt"
    list_file.write_text("\n".join(f"file '{s.resolve().as_posix()}'" for s in segs), encoding="utf-8")
    silent_1080 = WORK / "silent_1080.mp4"
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c:v", "copy", str(silent_1080)],
        check=True,
    )

    # Audio track (28.0s): concise voiceover + ambient score + subtle chimes
    total_dur = 28.0
    n = int(SR * total_dur)
    voice_bus = np.zeros((n, 2), dtype=np.float32)
    sfx_bus = np.zeros((n, 2), dtype=np.float32)

    sfx_cues = [
        (0.05, 523.25, 1.3, 0.16),
        (0.28, 783.99, 1.1, 0.10),
        (13.0, 587.33, 0.9, 0.09),
        (23.0, 659.25, 1.8, 0.13),
        (23.35, 523.25, 2.2, 0.11),
    ]
    for st, fr, du, ga in sfx_cues:
        ch = make_chime(fr, du, ga)
        si = int(st * SR)
        ei = min(n, si + len(ch))
        sfx_bus[si:ei] += ch[: ei - si]

    vo_lines = [
        (0.2,  3.8, "Your documents hold more than answers."),
        (4.2,  7.8, "Meet the DocuMind multi-document workspace."),
        (8.2,  12.7, "Ask complex questions with real, source-grounded intelligence."),
        (13.2, 17.7, "Verify every claim with exact page-level citations."),
        (18.2, 22.8, "Research Studio, Study Studio, Library, and instant exports."),
        (23.2, 27.6, "DocuMind AI. From information to understanding."),
    ]
    for i, (st, en, text) in enumerate(vo_lines):
        mp3 = WORK / f"vo_{i:02d}.mp3"
        await synth_voice(text, mp3)
        if mp3.exists() and mp3.stat().st_size > 500:
            clip = decode_pcm48(ffmpeg, mp3)
            max_len = (en - st) - 0.1
            cdur = len(clip) / SR
            if cdur > max_len:
                tempo = min(1.3, cdur / max_len)
                fit_wav = WORK / f"vo_{i:02d}_fit.wav"
                subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(mp3), "-filter:a", f"atempo={tempo:.3f}", "-ar", str(SR), "-ac", "2", str(fit_wav)], check=True)
                clip = decode_pcm48(ffmpeg, fit_wav)
            si = int(st * SR)
            ei = min(n, si + len(clip))
            voice_bus[si:ei] += clip[: ei - si]

    vp = float(np.max(np.abs(voice_bus)) or 1.0)
    if vp > 0.01:
        voice_bus = (voice_bus / vp) * 0.80

    music_bus = make_score_28s(total_dur)
    win = int(0.16 * SR)
    duck_env = np.convolve(np.mean(np.abs(voice_bus), axis=1), np.ones(win, dtype=np.float32) / win, mode="same")
    duck = 1.0 - 0.65 * np.clip(duck_env / 0.035, 0.0, 1.0)
    mix = voice_bus + music_bus * duck[:, None] + sfx_bus
    mix = (mix / (float(np.max(np.abs(mix))) or 1.0)) * 0.89
    wav_out = WORK / "teaser28_master_48k.wav"
    write_wav(wav_out, mix)

    # Export 1: 1080p master
    out_1080 = VIDEO_DIR / "DocuMind_AI_Cinematic_Teaser_1080p.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error",
            "-i", str(silent_1080), "-i", str(wav_out),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
            "-shortest", "-movflags", "+faststart", str(out_1080),
        ],
        check=True,
    )

    # Export 2: 720p optimized fast-start portfolio preview
    out_720 = VIDEO_DIR / "documind-ai-preview.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error",
            "-i", str(out_1080),
            "-vf", "scale=1280:720,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SR), "-ac", "2",
            "-movflags", "+faststart", str(out_720),
        ],
        check=True,
    )

    # Verify both with ffmpeg -i & volumedetect
    for f in (out_1080, out_720):
        info = subprocess.run([ffmpeg, "-i", str(f)], capture_output=True, text=True)
        vol = subprocess.run([ffmpeg, "-i", str(f), "-af", "volumedetect", "-f", "null", "NUL"], capture_output=True, text=True)
        print(f"\n=== VERIFIED {f.name} ({f.stat().st_size} bytes) ===")
        for ln in (info.stderr or "").splitlines():
            if any(k in ln for k in ("Duration:", "Stream #0:")):
                print(" ", ln.strip())
        for ln in (vol.stderr or "").splitlines():
            if any(k in ln for k in ("mean_volume:", "max_volume:")):
                print(" ", ln.strip())


if __name__ == "__main__":
    asyncio.run(main())
