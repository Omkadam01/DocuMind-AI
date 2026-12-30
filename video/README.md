# DocuMind AI v3.0 — Cinematic Product Demonstration Videos

Both final videos have been rendered at **1920×1080, 30 FPS (H.264)** and mastered with:
- **Neural English Voiceover:** `edge-tts` (`en-US-AndrewNeural`) synced scene-by-scene
- **Original Ambient Electronic Score:** 48 kHz stereo procedural soundtrack (`Cmaj9 → Am9 → Fmaj7 → G6add9`) with automatic speech-envelope ducking
- **Subtle Sound Design:** Opening brand chime, soft scene-transition sweeps, closing resolution chord
- **Broadcast Mastering:** Peak-normalized to `-1.0 dBFS`, encoded **AAC stereo 48 kHz (~195 kbps)**, with embedded `mov_text` subtitles

## Verified Deliverables

| File | Duration | Size | Video | Audio | Volume (`volumedetect`) |
|---|---:|---:|---|---|---|
| `DocuMind_AI_v3.0_Launch_Teaser.mp4` | `00:00:49.85` | `2.23 MB` | H.264 High `1920×1080` `30 fps` | AAC LC `48 kHz` stereo `195 kb/s` | mean `-18.9 dB`, max `-1.0 dB` |
| `DocuMind_AI_v3.0_Product_Demonstration.mp4` | `00:04:43.85` | `10.58 MB` | H.264 High `1920×1080` `30 fps` | AAC LC `48 kHz` stereo `195 kb/s` | mean `-18.8 dB`, max `-1.1 dB` |

Silent backups are preserved locally in `video/backup_silent/` (git-ignored). Synchronized subtitle tracks are stored in `video/teaser_captions.srt` and `video/captions.srt`.

## Reproducible Scripts
- `scripts/capture_screenshots_and_e2e.py` — Playwright screenshot & 1080p capture
- `scripts/generate_video.py` — FFmpeg visual assembly
- `scripts/add_video_audio.py` — Voiceover, ambient score, SFX, ducking, normalization & AAC muxing
