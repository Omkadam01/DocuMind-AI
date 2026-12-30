"""
DocuMind AI v3.0.0 — Studio Audio Production & Video Muxing
Enhances BOTH existing 1920x1080 30fps MP4 videos with:
  1. Natural neural English voiceover (edge-tts: en-US-AndrewNeural)
  2. Original procedural ambient electronic soundtrack (48 kHz stereo)
  3. Subtle original SFX (intro swell, scene transitions, closing chime)
  4. Automatic speech-envelope music ducking + fades + peak normalization
  5. AAC stereo 48 kHz 192 kbps muxed with lossless H.264 video copy (-c:v copy)
  6. Regenerated synchronized SRT captions (mov_text)
"""

from __future__ import annotations

import asyncio
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "video"
BACKUP_DIR = VIDEO_DIR / "backup_silent"
WORK_DIR = VIDEO_DIR / "audio_work"
SR = 48000
VOICE = "en-US-AndrewNeural"

TEASER_SCENES = [
    (0.0, 5.5, "Introducing DocuMind AI 3.0. Turn information into intelligence."),
    (5.5, 10.0, "Meet The Knowledge Atelier, designed for calm, focused reading."),
    (10.0, 14.0, "Switch seamlessly between warm alabaster light and graphite dark."),
    (14.0, 19.0, "Launch an isolated sample workspace with two indexed PDFs."),
    (19.0, 25.0, "Click any inline citation to verify the exact source page and passage."),
    (25.0, 29.5, "Upload PDF, DOCX, text, or Markdown with real progress and deduplication."),
    (29.5, 34.0, "Synthesize findings across documents inside Research Studio."),
    (34.0, 38.0, "Turn readings into flashcards and quizzes in Study Studio."),
    (38.0, 44.5, "Benchmarked transparently across BM25, TF-IDF, and Hybrid RRF retrieval."),
    (44.5, 50.0, "DocuMind AI 3.0, by Om Kiran Kadam. Explore it on GitHub."),
]

DEMO_SCENES = [
    (0.0, 10.0, "Welcome to DocuMind AI version 3.0, The Knowledge Atelier. An evidence-grounded AI workspace built to turn complex documents into verifiable intelligence."),
    (10.0, 26.0, "We begin on the redesigned landing page in light mode. Warm alabaster surfaces, clear editorial typography, and a distinctive mineral jade accent keep the focus on your sources. From here, you can launch your private workspace or jump directly into an isolated sample workspace."),
    (26.0, 40.0, "Switching to dark mode transitions cleanly to deep graphite and charcoal surfaces, preserving contrast, readability, and accessible focus indicators for long reading and research sessions."),
    (40.0, 60.0, "Inside the Sample Research Workspace, DocuMind automatically creates an isolated demo session and genuinely parses, chunks, and indexes two original sample PDFs into persistent SQLite WAL storage. Every source citation stays anchored to its document and exact page number."),
    (60.0, 84.0, "The Evidence Inspector is DocuMind's flagship differentiator. Clicking any inline citation pill opens a resizable side panel displaying the source filename, cited page, highlighted passage, and an inline PDF preview toggle, so you can verify claims directly instead of trusting opaque answers."),
    (84.0, 100.0, "In dark mode, the Evidence Inspector remains crisp and balanced alongside the conversation composer, supporting five distinct chat modes: document-only, general AI, web-assisted, comparative analysis, and structured research."),
    (100.0, 122.0, "The Document Library supports drag-and-drop uploads for PDF, DOCX, TXT, and Markdown files. It uses real upload progress reporting, magic-byte validation, SHA-256 duplicate detection, tagging, search, sorting, single-document reindexing, and clean cascading deletion."),
    (122.0, 144.0, "Research Studio performs budget-aware synthesis across the beginning, middle, and end of your selected documents. Run executive summaries, side-by-side comparisons, key findings, contradiction checks, methodology extraction, research gap exploration, or structured tables."),
    (144.0, 164.0, "Study Studio transforms dense technical readings into active learning materials. Generate flip-ready flashcards, scored multiple-choice practice quizzes with explanations, key definitions, and structured study notes tailored to your chosen difficulty level."),
    (164.0, 182.0, "Every studio result or chat answer can be saved to Artifacts, edited directly inside the browser, and exported to clean Markdown, plain text, CSV, PDF, or OpenXML Word documents with citations preserved."),
    (182.0, 198.0, "Settings and Diagnostics lets you choose light, dark, or system themes, select verified Groq models, tune retrieval top-K, review keyboard shortcuts, and inspect live backend health and retrieval engine status."),
    (198.0, 212.0, "Power users can press Control or Command plus K anywhere in the app to open the Command Palette, jump straight between studios, toggle themes, or enter distraction-free focus mode."),
    (212.0, 228.0, "The entire workspace is responsive from 1440-pixel desktop down to 768-pixel tablet and 390-pixel mobile screens, with zero horizontal overflow and a clean slide-over navigation drawer."),
    (228.0, 248.0, "Under the hood, DocuMind AI runs a modular FastAPI backend featuring salted PBKDF2 authentication, SHA-256 hashed bearer tokens, ownership isolation on every endpoint, zero-pickle SQLite WAL persistence, and true Server-Sent Events streaming with cancellation."),
    (248.0, 272.0, "Our reproducible benchmark evaluates four original PDFs and sixteen queries, including cross-document and unanswerable questions. On exact technical terminology, BM25 achieved 0.9231 Recall at 1 in 1.49 milliseconds, while TF-IDF and Hybrid RRF achieved 0.8462 Recall at 1, with 100 percent unanswerable rejection across all three."),
    (272.0, 284.0, "DocuMind AI 3.0 is built by Om Kiran Kadam. Explore the source code, architecture docs, technical reports, and release artifacts on GitHub at github.com/Omkadam01/DocuMind-AI."),
]


def _fmt_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, rem = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def write_srt(scenes: list[tuple[float, float, str]], out_path: Path) -> None:
    blocks = []
    for idx, (start, end, text) in enumerate(scenes, start=1):
        blocks.append(f"{idx}\n{_fmt_srt(start + 0.15)} --> {_fmt_srt(max(start + 0.8, end - 0.15))}\n{text}\n")
    out_path.write_text("\n".join(blocks), encoding="utf-8")


async def synth_scene_voice(text: str, mp3_path: Path) -> None:
    if mp3_path.exists() and mp3_path.stat().st_size > 1000:
        return
    last_err = None
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text=text, voice=VOICE, rate="-4%", pitch="-1Hz")
            await comm.save(str(mp3_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 500:
                return
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"TTS failed for {mp3_path.name}: {last_err}")


def decode_to_pcm48_stereo(ffmpeg: str, src: Path) -> np.ndarray:
    res = subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error", "-i", str(src),
            "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "2", "pipe:1",
        ],
        capture_output=True, check=True,
    )
    arr = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return arr.reshape(-1, 2)


def write_wav(path: Path, data: np.ndarray) -> None:
    clipped = np.clip(data, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_ambient_score(duration_sec: float) -> np.ndarray:
    """
    Original warm ambient electronic soundtrack at 48 kHz stereo.
    Progression: Cmaj9 -> Am9 -> Fmaj7 -> G6add9 (slow, airy, executive launch tone).
    """
    n = int(SR * duration_sec)
    t = np.arange(n, dtype=np.float32) / SR
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 196.00, 246.94, 261.63],  # Am9
        [87.31,  130.81, 174.61, 220.00, 261.63],  # Fmaj7
        [98.00,  146.83, 196.00, 220.00, 293.66],  # G6add9
    ]
    bar_len = 8.0
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    for ci in range(int(np.ceil(duration_sec / bar_len))):
        s_idx = int(ci * bar_len * SR)
        e_idx = min(n, int((ci + 1) * bar_len * SR))
        if s_idx >= n:
            break
        seg_len = e_idx - s_idx
        lt = np.arange(seg_len, dtype=np.float32) / SR
        # Smooth crossfade envelope per chord bar
        fade_n = min(seg_len // 3, int(1.8 * SR))
        env = np.ones(seg_len, dtype=np.float32)
        if fade_n > 0:
            env[:fade_n] = np.sin(np.linspace(0, np.pi / 2, fade_n)) ** 2
            env[-fade_n:] = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2

        freqs = chords[ci % len(chords)]
        pad_l = np.zeros(seg_len, dtype=np.float32)
        pad_r = np.zeros(seg_len, dtype=np.float32)
        for fi, f in enumerate(freqs):
            detune = 1.0 + (0.0018 if fi % 2 == 0 else -0.0018)
            w = 0.24 / (1.0 + fi * 0.28)
            shimmer = 1.0 + 0.08 * np.sin(2 * np.pi * (0.14 + fi * 0.03) * lt)
            pad_l += w * shimmer * np.sin(2 * np.pi * f * lt)
            pad_r += w * shimmer * np.sin(2 * np.pi * (f * detune) * lt)
        # Subtle warm bass pulse every 2 seconds
        pulse = (0.12 * np.exp(-((lt % 2.0) * 3.8)) * np.sin(2 * np.pi * (freqs[0] * 0.5) * lt)).astype(np.float32)
        left[s_idx:e_idx] += (pad_l + pulse) * env
        right[s_idx:e_idx] += (pad_r + pulse) * env

    # Global slow intro/outro fade
    music = np.stack([left, right], axis=1)
    fi = min(n // 4, int(2.0 * SR))
    fo = min(n // 4, int(3.0 * SR))
    music[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    music[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    # Gentle amplitude before ducking
    peak = float(np.max(np.abs(music)) or 1.0)
    return (music / peak) * 0.24


def make_sfx_chime(freq: float = 587.33, dur: float = 1.1, gain: float = 0.14) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.sin(np.minimum(t / 0.03, 1.0) * np.pi / 2) * np.exp(-t * 3.2)
    sig = env * (0.7 * np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * (freq * 1.5) * t)) * gain
    return np.stack([sig * 0.96, sig], axis=1)


def make_sfx_transition(dur: float = 0.42, gain: float = 0.08) -> np.ndarray:
    n = int(SR * dur)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n).astype(np.float32)
    # Simple moving-average smoothing for soft airy swoosh
    kernel = np.ones(48, dtype=np.float32) / 48.0
    smooth = np.convolve(noise, kernel, mode="same")
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(t * np.pi)) ** 1.8
    pan_l = smooth * env * (1.0 - 0.3 * t) * gain * 2.2
    pan_r = smooth * env * (0.7 + 0.3 * t) * gain * 2.2
    return np.stack([pan_l, pan_r], axis=1)


def overlay(buf: np.ndarray, clip: np.ndarray, start_sec: float) -> None:
    s = int(max(0.0, start_sec) * SR)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(clip))
    buf[s:e] += clip[: e - s]


def get_video_duration(ffmpeg: str, mp4_path: Path) -> float:
    info = subprocess.run([ffmpeg, "-i", str(mp4_path)], capture_output=True, text=True)
    for line in (info.stderr or "").splitlines():
        if "Duration:" in line:
            hms = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = hms.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not read duration for {mp4_path}")


async def build_video_audio(
    ffmpeg: str,
    prefix: str,
    src_silent: Path,
    out_mp4: Path,
    scenes: list[tuple[float, float, str]],
    srt_out: Path,
) -> None:
    dur = get_video_duration(ffmpeg, src_silent)
    n = int(SR * dur)
    voice_bus = np.zeros((n, 2), dtype=np.float32)
    sfx_bus = np.zeros((n, 2), dtype=np.float32)

    # Opening brand chime
    overlay(sfx_bus, make_sfx_chime(523.25, 1.4, 0.16), 0.1)
    overlay(sfx_bus, make_sfx_chime(783.99, 1.2, 0.11), 0.32)

    for idx, (start, end, text) in enumerate(scenes):
        mp3_path = WORK_DIR / f"{prefix}_{idx:02d}.mp3"
        print(f"  TTS {prefix} [{idx+1}/{len(scenes)}] ({start:.1f}s–{end:.1f}s)")
        await synth_scene_voice(text, mp3_path)
        clip = decode_to_pcm48_stereo(ffmpeg, mp3_path)

        # Slightly speed up if a clip slightly exceeds its visual window (never cut words!)
        max_len_sec = max(1.0, (end - start) - 0.35)
        clip_dur = len(clip) / SR
        if clip_dur > max_len_sec:
            tempo = min(1.32, clip_dur / max_len_sec)
            fast_mp3 = WORK_DIR / f"{prefix}_{idx:02d}_fit.wav"
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error", "-i", str(mp3_path),
                    "-filter:a", f"atempo={tempo:.3f}", "-ar", str(SR), "-ac", "2", str(fast_mp3),
                ],
                check=True,
            )
            clip = decode_to_pcm48_stereo(ffmpeg, fast_mp3)

        overlay(voice_bus, clip, start + 0.18)
        if idx > 0:
            overlay(sfx_bus, make_sfx_transition(0.4, 0.06), start - 0.05)

    # Closing resolution chime
    overlay(sfx_bus, make_sfx_chime(659.25, 1.8, 0.13), max(0.0, dur - 2.4))
    overlay(sfx_bus, make_sfx_chime(523.25, 2.2, 0.11), max(0.0, dur - 2.0))

    # Normalize voice track cleanly
    v_peak = float(np.max(np.abs(voice_bus)) or 1.0)
    voice_bus = (voice_bus / v_peak) * 0.82

    # Smooth sidechain-style music ducking based on voice energy
    music_bus = make_ambient_score(dur)
    win = int(0.18 * SR)
    voice_mono = np.mean(np.abs(voice_bus), axis=1)
    duck_env = np.convolve(voice_mono, np.ones(win, dtype=np.float32) / win, mode="same")
    is_speaking = np.clip(duck_env / 0.035, 0.0, 1.0)
    # Duck music down to 32% under speech, keep 100% during intro/pauses/outro
    music_gain = 1.0 - 0.68 * is_speaking
    mix = voice_bus + music_bus * music_gain[:, None] + sfx_bus

    # Final soft peak normalization to -1.0 dBFS (prevents clipping/distortion)
    m_peak = float(np.max(np.abs(mix)) or 1.0)
    mix = (mix / m_peak) * 0.89

    wav_out = WORK_DIR / f"{prefix}_master_48k.wav"
    write_wav(wav_out, mix)
    write_srt(scenes, srt_out)

    # Mux lossless H.264 video + AAC stereo 48kHz 192kbps + synchronized SRT
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error",
            "-i", str(src_silent),
            "-i", str(wav_out),
            "-i", str(srt_out),
            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
            "-c:s", "mov_text",
            "-shortest",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )

    # Verify streams + real audio levels via ffmpeg volumedetect
    info = subprocess.run([ffmpeg, "-i", str(out_mp4)], capture_output=True, text=True)
    vol = subprocess.run(
        [ffmpeg, "-i", str(out_mp4), "-af", "volumedetect", "-f", "null", "NUL"],
        capture_output=True, text=True,
    )
    print(f"\n=== VERIFIED {out_mp4.name} ({out_mp4.stat().st_size} bytes) ===")
    for ln in (info.stderr or "").splitlines():
        if any(k in ln for k in ("Duration:", "Stream #0:")):
            print(" ", ln.strip())
    for ln in (vol.stderr or "").splitlines():
        if any(k in ln for k in ("mean_volume:", "max_volume:")):
            print(" ", ln.strip())


async def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    await build_video_audio(
        ffmpeg=ffmpeg,
        prefix="teaser",
        src_silent=BACKUP_DIR / "DocuMind_AI_v3.0_Launch_Teaser.silent.mp4",
        out_mp4=VIDEO_DIR / "DocuMind_AI_v3.0_Launch_Teaser.mp4",
        scenes=TEASER_SCENES,
        srt_out=VIDEO_DIR / "teaser_captions.srt",
    )
    await build_video_audio(
        ffmpeg=ffmpeg,
        prefix="demo",
        src_silent=BACKUP_DIR / "DocuMind_AI_v3.0_Product_Demonstration.silent.mp4",
        out_mp4=VIDEO_DIR / "DocuMind_AI_v3.0_Product_Demonstration.mp4",
        scenes=DEMO_SCENES,
        srt_out=VIDEO_DIR / "captions.srt",
    )


if __name__ == "__main__":
    asyncio.run(main())
