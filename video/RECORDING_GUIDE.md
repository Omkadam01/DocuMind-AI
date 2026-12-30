# Reproducible Capture & Render Commands

Prerequisites:
- Node.js 20+
- Playwright (`npx playwright install chromium`)
- FFmpeg (`winget install Gyan.FFmpeg` on Windows or `brew install ffmpeg` on macOS)

Steps:
1. Start backend (`uvicorn main:app --port 8000`) and frontend (`npm run dev`).
2. Record clean 1920x1080 capture via Playwright video context into `video/raw/`.
3. Encode master MP4 with captions burned or muxed:
   ```bash
   ffmpeg -y -i video/raw/demo.webm -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
     -c:v libx264 -pix_fmt yuv420p -r 30 -movflags +faststart \
     -i video/captions.srt -c:s mov_text video/documind_v3_demo.mp4
   ```
4. Upload large MP4 deliverables as GitHub Release assets rather than committing bulky binaries to Git history.
