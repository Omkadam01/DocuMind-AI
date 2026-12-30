"""
DocuMind AI v3.0.0 — Cinematic Video Renderer (FFmpeg + Pillow + Matplotlib)
Produces:
  1. video/DocuMind_AI_v3.0_Launch_Teaser.mp4          (~50s, 1920x1080, 30 FPS)
  2. video/DocuMind_AI_v3.0_Product_Demonstration.mp4  (~5m 12s, 1920x1080, 30 FPS)

Uses REAL Playwright screen recordings and real screenshots/metrics only.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "video"
ASSETS_DIR = VIDEO_DIR / "assets"
SHOTS_DIR = ROOT / "docs" / "screenshots"
RAW_DIR = VIDEO_DIR / "raw"

W, H = 1920, 1080
BG_LIGHT = (250, 248, 244)
SURFACE = (242, 239, 232)
TEAL = (15, 118, 110)
TEAL_SOFT = (230, 244, 241)
TEXT = (22, 25, 29)
MUTED = (82, 91, 100)
BG_DARK = (16, 18, 20)


def _find_bin(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
    # Common winget install location on Windows
    for base in [
        Path.home() / "AppData/Local/Microsoft/WinGet/Packages",
        Path("C:/ProgramData/chocolatey/bin"),
    ]:
        if base.exists():
            matches = list(base.rglob(f"{name}.exe"))
            if matches:
                return str(matches[0])
    if name == "ffprobe":
        return ""
    raise FileNotFoundError(f"{name} not found in PATH or standard install folders.")


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def make_title_card(filename: str, kicker: str, title: str, subtitle: str, dark: bool = False) -> Path:
    bg = BG_DARK if dark else BG_LIGHT
    fg = (236, 234, 228) if dark else TEXT
    accent = (45, 212, 191) if dark else TEAL
    sub_fg = (163, 171, 181) if dark else MUTED

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Subtle editorial frame & corner accent bar
    border_col = (42, 47, 55) if dark else (228, 223, 212)
    draw.rounded_rectangle([64, 64, W - 64, H - 64], radius=32, outline=border_col, width=3)
    draw.rectangle([140, 320, 260, 328], fill=accent)

    # Geometric folded-folio logo badge
    lx, ly, ls = 140, 170, 92
    draw.rounded_rectangle([lx, ly, lx + ls, ly + ls], radius=22, fill=accent)
    draw.rounded_rectangle([lx + 24, ly + 18, lx + 68, ly + 74], radius=6, fill=bg)
    draw.line([lx + 34, ly + 42, lx + 58, ly + 42], fill=accent, width=4)
    draw.line([lx + 34, ly + 53, lx + 52, ly + 53], fill=accent, width=4)
    draw.ellipse([lx + 52, ly + 60, lx + 60, ly + 68], fill=accent)

    draw.text((140, 360), kicker.upper(), font=_font(28, bold=True), fill=accent)
    draw.text((140, 420), title, font=_font(76, bold=True), fill=fg)
    draw.text((140, 540), subtitle, font=_font(34, bold=False), fill=sub_fg)
    draw.text((140, H - 150), "DocuMind AI v3.0.0  ·  The Knowledge Atelier  ·  Om Kiran Kadam", font=_font(24), fill=sub_fg)

    out = ASSETS_DIR / filename
    img.save(out)
    return out


def make_benchmark_slide(filename: str) -> Path:
    bench_path = ROOT / "backend/eval/benchmark_v2_results.json"
    data = json.loads(bench_path.read_text(encoding="utf-8"))
    comps = data["comparisons"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(19.2, 10.8), dpi=100, facecolor="#FAF8F4")
    fig.subplots_adjust(left=0.08, right=0.95, top=0.76, bottom=0.16, wspace=0.22)

    modes = [c["mode"].upper() for c in comps]
    r1 = [c["recall_at_1"] for c in comps]
    r3 = [c["recall_at_3"] for c in comps]
    mrr = [c["mrr"] for c in comps]

    x = range(len(modes))
    width = 0.25
    ax1.set_facecolor("#F2EFE8")
    ax1.bar([i - width for i in x], r1, width, label="Recall@1", color="#0F766E")
    ax1.bar(list(x), r3, width, label="Recall@3", color="#14B8A6")
    ax1.bar([i + width for i in x], mrr, width, label="MRR", color="#334155")
    ax1.set_ylim(0, 1.15)
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(modes, fontsize=13, fontweight="bold")
    ax1.set_title("Retrieval Quality (4-Doc Corpus, 13 Answerable Queries)", fontsize=15, fontweight="bold", pad=14)
    ax1.legend(loc="lower right", frameon=True, fontsize=12)
    ax1.grid(axis="y", alpha=0.3)

    lat = [c["avg_latency_ms"] for c in comps]
    ax2.set_facecolor("#F2EFE8")
    bars = ax2.bar(modes, lat, color=["#64748B", "#0EA5E9", "#0F766E"], width=0.45)
    for b, val in zip(bars, lat):
        ax2.text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f} ms", ha="center", fontsize=13, fontweight="bold")
    ax2.set_title("Average Query Latency (ms)", fontsize=15, fontweight="bold", pad=14)
    ax2.set_ylabel("Milliseconds", fontsize=12)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle(
        "Measured RAG Benchmark — BM25 vs TF-IDF vs Hybrid RRF",
        fontsize=28,
        fontweight="bold",
        color="#16191D",
        y=0.91,
    )
    fig.text(
        0.5,
        0.84,
        f"Corpus: {data['corpus_docs']} original PDFs · {data['total_chunks']} chunks · {data['total_queries']} queries (including 3 cross-doc & 3 unanswerable)",
        ha="center",
        fontsize=15,
        color="#525B64",
    )
    fig.text(
        0.5,
        0.04,
        "Measured directly via backend/eval/run_benchmark_v2.py — zero fabricated metrics",
        ha="center",
        fontsize=13,
        color="#78828C",
    )

    out = ASSETS_DIR / filename
    fig.savefig(out, dpi=100, facecolor="#FAF8F4")
    plt.close(fig)
    return out


def make_screenshot_slide(shot_name: str, out_name: str, caption: str, sub: str) -> Path:
    shot_path = SHOTS_DIR / shot_name
    canvas = Image.new("RGB", (W, H), BG_LIGHT)
    draw = ImageDraw.Draw(canvas)

    # Top header bar
    draw.rectangle([0, 0, W, 112], fill=SURFACE)
    draw.line([0, 112, W, 112], fill=(228, 223, 212), width=2)
    draw.text((72, 26), caption, font=_font(34, bold=True), fill=TEXT)
    draw.text((72, 68), sub, font=_font(21), fill=MUTED)

    if shot_path.exists():
        shot = Image.open(shot_path).convert("RGB")
        max_w, max_h = W - 120, H - 156
        shot.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        px = (W - shot.width) // 2
        py = 132 + (max_h - shot.height) // 2
        draw.rounded_rectangle([px - 4, py - 4, px + shot.width + 4, py + shot.height + 4], radius=14, outline=(207, 199, 184), width=3)
        canvas.paste(shot, (px, py))

    out = ASSETS_DIR / out_name
    canvas.save(out)
    return out


def _render_image_segment(ffmpeg: str, img_path: Path, out_mp4: Path, duration: float) -> None:
    fade_out_start = max(0.2, duration - 0.5)
    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,"
        f"fade=t=in:st=0:d=0.4,fade=t=out:st={fade_out_start:.2f}:d=0.4,format=yuv420p"
    )
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error",
            "-loop", "1", "-t", f"{duration:.2f}", "-i", str(img_path),
            "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            str(out_mp4),
        ],
        check=True,
    )


def _render_video_segment(ffmpeg: str, src_video: Path, out_mp4: Path, max_dur: float | None = None) -> None:
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(src_video)]
    if max_dur:
        cmd.extend(["-t", f"{max_dur:.2f}"])
    cmd.extend([
        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-r", "30", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        str(out_mp4),
    ])
    subprocess.run(cmd, check=True)


def _concat_segments(ffmpeg: str, segments: list[Path], out_mp4: Path, srt_path: Path | None = None) -> None:
    list_file = out_mp4.with_suffix(".txt")
    list_file.write_text("\n".join(f"file '{s.resolve().as_posix()}'" for s in segments), encoding="utf-8")
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if srt_path and srt_path.exists():
        cmd.extend(["-i", str(srt_path), "-c:v", "copy", "-c:s", "mov_text", "-movflags", "+faststart"])
    else:
        cmd.extend(["-c:v", "copy", "-movflags", "+faststart"])
    cmd.append(str(out_mp4))
    subprocess.run(cmd, check=True)
    list_file.unlink(missing_ok=True)


def main() -> None:
    ffmpeg = _find_bin("ffmpeg")
    ffprobe = _find_bin("ffprobe")
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # ── Build high-craft 1920x1080 visual plates ───────────────────────────
    c_intro = make_title_card(
        "card_01_intro.png",
        "Version 3.0.0 · Product Release",
        "DocuMind AI",
        "Turn information into intelligence.  An evidence-grounded research workspace.",
    )
    c_arch = make_title_card(
        "card_02_arch.png",
        "Engineering Architecture",
        "Modular FastAPI · Hybrid RAG · SSE",
        "PBKDF2 Auth  ·  SQLite WAL (Zero Pickle)  ·  BM25 + Semantic RRF  ·  Live Token Streams",
        dark=True,
    )
    c_bench = make_benchmark_slide("card_03_benchmark.png")
    c_close = make_title_card(
        "card_04_close.png",
        "Open Source Release",
        "Explore DocuMind AI v3.0",
        "Author: Om Kiran Kadam   ·   github.com/Omkadam01/DocuMind-AI",
        dark=True,
    )

    s_landing_l = make_screenshot_slide("01_landing_desktop_light.png", "slide_landing_l.png", "Landing Page — Light Theme", "The Knowledge Atelier: warm alabaster paper surfaces and mineral jade accent")
    s_landing_d = make_screenshot_slide("02_landing_desktop_dark.png", "slide_landing_d.png", "Landing Page — Dark Theme", "Refined graphite studio mode with full contrast and accessible focus states")
    s_chat = make_screenshot_slide("03_workspace_chat_light.png", "slide_chat.png", "Sample Research Workspace", "Isolated demo session preloaded with two genuine indexed sample PDFs")
    s_inspect = make_screenshot_slide("04_evidence_inspector_light.png", "slide_inspect.png", "Evidence Inspector (Flagship Feature)", "Click inline [C1] citations to inspect exact source filename, page number & passage")
    s_inspect_d = make_screenshot_slide("05_workspace_inspector_dark.png", "slide_inspect_d.png", "Evidence Inspector — Dark Mode", "Resizable side drawer synced seamlessly with both light and dark themes")
    s_lib = make_screenshot_slide("06_document_library_light.png", "slide_lib.png", "Document Library", "PDF, DOCX, TXT & Markdown uploads with real XHR progress & SHA-256 deduplication")
    s_res = make_screenshot_slide("07_research_studio_light.png", "slide_res.png", "Research Studio", "Executive summaries, cross-document comparisons, contradictions, methodology & gaps")
    s_study = make_screenshot_slide("08_study_studio_light.png", "slide_study.png", "Study Studio", "Active learning: flashcards, scored MCQ quizzes with explanations & definitions")
    s_art = make_screenshot_slide("09_artifacts_light.png", "slide_art.png", "Artifacts & Real Exports", "Edit generated outputs and export to Markdown, TXT, CSV, PDF, or OpenXML DOCX")
    s_set = make_screenshot_slide("10_settings_diagnostics_light.png", "slide_set.png", "Settings & Diagnostics", "Theme selector, verified Groq models, retrieval top-K & live backend health")
    s_cmd = make_screenshot_slide("11_command_palette_light.png", "slide_cmd.png", "Keyboard-First Command Palette", "Press Ctrl/Cmd+K to navigate studios, toggle themes, or enter focus mode")
    s_mob = make_screenshot_slide("14_workspace_mobile_390.png", "slide_mob.png", "Responsive Mobile Workspace (390×844)", "Tested across Desktop 1440px, Tablet 768px, and Mobile 390px viewports")

    raw_clips = sorted(RAW_DIR.glob("*.webm"))
    raw_mp4 = ASSETS_DIR / "seg_real_walkthrough.mp4"
    has_raw = False
    if raw_clips:
        _render_video_segment(ffmpeg, raw_clips[0], raw_mp4, max_dur=28.0)
        has_raw = True

    # ── 1. Launch Teaser (~50s) ────────────────────────────────────────────
    teaser_items = [
        (c_intro, 5.5),
        (s_landing_l, 4.5),
        (s_landing_d, 4.0),
        (s_chat, 5.0),
        (s_inspect, 6.0),
        (s_lib, 4.5),
        (s_res, 4.5),
        (s_study, 4.0),
        (c_bench, 6.5),
        (c_close, 5.5),
    ]
    teaser_segs = []
    for idx, (img, dur) in enumerate(teaser_items):
        seg = ASSETS_DIR / f"teaser_{idx:02d}.mp4"
        _render_image_segment(ffmpeg, img, seg, dur)
        teaser_segs.append(seg)
    teaser_out = VIDEO_DIR / "DocuMind_AI_v3.0_Launch_Teaser.mp4"
    _concat_segments(ffmpeg, teaser_segs, teaser_out, VIDEO_DIR / "captions.srt")

    # ── 2. Full Product Demonstration (~5m 12s) ────────────────────────────
    demo_plan = [
        (c_intro, 10.0),
        (s_landing_l, 16.0),
        (s_landing_d, 14.0),
        (s_chat, 20.0),
        (s_inspect, 24.0),
        (s_inspect_d, 16.0),
        (s_lib, 22.0),
        (s_res, 22.0),
        (s_study, 20.0),
        (s_art, 18.0),
        (s_set, 16.0),
        (s_cmd, 14.0),
        (s_mob, 16.0),
        (c_arch, 20.0),
        (c_bench, 24.0),
        (c_close, 12.0),
    ]
    demo_segs = []
    for idx, (img, dur) in enumerate(demo_plan):
        seg = ASSETS_DIR / f"demo_{idx:02d}.mp4"
        _render_image_segment(ffmpeg, img, seg, dur)
        demo_segs.append(seg)
        if idx == 3 and has_raw:
            demo_segs.append(raw_mp4)
    demo_out = VIDEO_DIR / "DocuMind_AI_v3.0_Product_Demonstration.mp4"
    _concat_segments(ffmpeg, demo_segs, demo_out, VIDEO_DIR / "captions.srt")

    # Verify both with ffprobe (or ffmpeg -i when standalone ffprobe is absent)
    for out_file in (teaser_out, demo_out):
        if ffprobe:
            info = subprocess.run(
                [
                    ffprobe, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=codec_name,width,height,r_frame_rate",
                    "-show_entries", "format=duration,size",
                    "-of", "json", str(out_file),
                ],
                capture_output=True, text=True, check=True,
            )
            print(f"\nFFPROBE {out_file.name}:")
            print(info.stdout)
        else:
            info = subprocess.run([ffmpeg, "-i", str(out_file)], capture_output=True, text=True)
            print(f"\nFFMPEG INSPECT {out_file.name} ({out_file.stat().st_size} bytes):")
            for ln in (info.stderr or "").splitlines():
                if any(k in ln for k in ("Duration:", "Stream #0:")):
                    print(" ", ln.strip())


if __name__ == "__main__":
    main()
