"""
DocuMind AI v3.0.0 — Playwright E2E Verification & Screenshot Capture
Captures real screenshots across Light & Dark themes at Desktop (1440x900),
Tablet (768x1024), and Mobile (390x844), plus records real 1920x1080 demo video.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS_DIR = ROOT / "docs" / "screenshots"
VIDEO_RAW = ROOT / "video" / "raw"
BASE_URL = "http://127.0.0.1:3000"


def main() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    VIDEO_RAW.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    checks: list[dict] = []

    def record(name: str, passed: bool, detail: str = ""):
        checks.append({"check": name, "passed": passed, "detail": detail})
        print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")

        # ── 1. Desktop 1440x900 (Light + Dark) ──────────────────────────────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)

        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(600)
        assert "DocuMind" in page.content()
        page.screenshot(path=str(SHOTS_DIR / "01_landing_desktop_light.png"), full_page=False)
        record("landing_desktop_light", True)

        # Check no horizontal overflow on desktop
        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        record("no_horizontal_overflow_desktop", not overflow)

        # Toggle dark mode on landing
        page.get_by_role("button", name="Toggle theme").click()
        page.wait_for_timeout(350)
        page.screenshot(path=str(SHOTS_DIR / "02_landing_desktop_dark.png"), full_page=False)
        record("landing_desktop_dark", "dark" in (page.evaluate("document.documentElement.className") or ""))

        # Switch back to light for workspace walkthrough
        page.get_by_role("button", name="Toggle theme").click()
        page.wait_for_timeout(300)

        # Click "Try sample workspace" — hits real /auth/demo endpoint!
        page.get_by_role("button", name="Try sample workspace").click()
        page.wait_for_selector("text=Sample Research Workspace", timeout=15000)
        page.wait_for_timeout(900)
        page.screenshot(path=str(SHOTS_DIR / "03_workspace_chat_light.png"), full_page=False)
        record("sample_workspace_loaded", True)

        # Click citation pill [C1] to open Evidence Inspector
        c1 = page.locator("button.citation-pill").first
        c1.click()
        page.wait_for_selector("text=Evidence Inspector", timeout=8000)
        page.wait_for_timeout(700)
        page.screenshot(path=str(SHOTS_DIR / "04_evidence_inspector_light.png"), full_page=False)
        record("evidence_inspector_opened", True)

        # Dark mode workspace with Evidence Inspector open
        page.get_by_role("button", name="Toggle light/dark theme").click()
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOTS_DIR / "05_workspace_inspector_dark.png"), full_page=False)
        record("workspace_dark_mode", True)

        # Close inspector & switch back to light
        page.get_by_role("button", name="Close evidence inspector").click()
        page.get_by_role("button", name="Toggle light/dark theme").click()
        page.wait_for_timeout(300)

        # Document Library
        page.get_by_role("button", name="Library").click()
        page.wait_for_selector("text=Document Library", timeout=8000)
        page.wait_for_timeout(600)
        page.screenshot(path=str(SHOTS_DIR / "06_document_library_light.png"), full_page=False)
        record("document_library_view", "Hybrid_RAG_Architecture_Brief_2026.pdf" in page.content())

        # Research Studio
        page.get_by_role("button", name="Research Studio").click()
        page.wait_for_selector("text=Deep document synthesis", timeout=8000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOTS_DIR / "07_research_studio_light.png"), full_page=False)
        record("research_studio_view", True)

        # Study Studio
        page.get_by_role("button", name="Study Studio").click()
        page.wait_for_selector("text=Active learning from your documents", timeout=8000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOTS_DIR / "08_study_studio_light.png"), full_page=False)
        record("study_studio_view", True)

        # Artifacts
        page.get_by_role("button", name="Artifacts").click()
        page.wait_for_selector("text=Artifacts & Exports", timeout=8000)
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOTS_DIR / "09_artifacts_light.png"), full_page=False)
        record("artifacts_view", True)

        # Settings & Diagnostics
        page.get_by_role("button", name="Settings").click()
        page.wait_for_selector("text=System Diagnostics", timeout=8000)
        page.wait_for_timeout(700)
        page.screenshot(path=str(SHOTS_DIR / "10_settings_diagnostics_light.png"), full_page=False)
        record("settings_diagnostics_view", True)

        # Command Palette via keyboard shortcut Ctrl+K
        page.keyboard.press("Control+k")
        page.wait_for_selector("input[placeholder*='Jump to a studio']", timeout=5000)
        page.wait_for_timeout(300)
        page.screenshot(path=str(SHOTS_DIR / "11_command_palette_light.png"), full_page=False)
        page.keyboard.press("Escape")
        record("command_palette_shortcut", True)
        ctx.close()

        # ── 2. Tablet 768x1024 ──────────────────────────────────────────────
        t_ctx = browser.new_context(viewport={"width": 768, "height": 1024})
        t_page = t_ctx.new_page()
        t_page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        t_page.wait_for_timeout(400)
        t_page.screenshot(path=str(SHOTS_DIR / "12_landing_tablet_768.png"), full_page=False)
        t_overflow = t_page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        record("no_horizontal_overflow_tablet", not t_overflow)
        t_ctx.close()

        # ── 3. Mobile 390x844 (Landing + Workspace) ─────────────────────────
        m_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        m_page = m_ctx.new_page()
        m_page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        m_page.wait_for_timeout(400)
        m_page.screenshot(path=str(SHOTS_DIR / "13_landing_mobile_390.png"), full_page=False)
        m_overflow = m_page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        record("no_horizontal_overflow_mobile", not m_overflow)

        m_page.get_by_role("button", name="Try sample workspace").click()
        m_page.get_by_text("Sample Research Workspace").locator("visible=true").first.wait_for(timeout=15000)
        m_page.wait_for_timeout(700)
        m_page.screenshot(path=str(SHOTS_DIR / "14_workspace_mobile_390.png"), full_page=False)
        record("workspace_mobile_loaded", True)
        m_ctx.close()

        # ── 4. Record real 1920x1080 walkthrough clip for video assembly ────
        v_ctx = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(VIDEO_RAW),
            record_video_size={"width": 1920, "height": 1080},
        )
        vp = v_ctx.new_page()
        vp.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        vp.wait_for_timeout(2500)
        vp.evaluate("window.scrollTo({top: 420, behavior: 'smooth'})")
        vp.wait_for_timeout(2200)
        vp.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        vp.wait_for_timeout(1500)
        vp.get_by_role("button", name="Toggle theme").click()
        vp.wait_for_timeout(1600)
        vp.get_by_role("button", name="Toggle theme").click()
        vp.wait_for_timeout(1200)
        vp.get_by_role("button", name="Try sample workspace").click()
        vp.wait_for_selector("text=Sample Research Workspace", timeout=15000)
        vp.wait_for_timeout(2600)
        vp.locator("button.citation-pill").first.click()
        vp.wait_for_selector("text=Evidence Inspector", timeout=8000)
        vp.wait_for_timeout(3200)
        vp.get_by_role("button", name="Toggle light/dark theme").click()
        vp.wait_for_timeout(2200)
        vp.get_by_role("button", name="Close evidence inspector").click()
        vp.get_by_role("button", name="Library").click()
        vp.wait_for_timeout(2800)
        vp.get_by_role("button", name="Research Studio").click()
        vp.wait_for_timeout(2800)
        vp.get_by_role("button", name="Study Studio").click()
        vp.wait_for_timeout(2600)
        vp.get_by_role("button", name="Artifacts").click()
        vp.wait_for_timeout(2200)
        vp.get_by_role("button", name="Settings").click()
        vp.wait_for_timeout(2600)
        recorded_path = vp.video.path()
        v_ctx.close()
        record("video_capture_saved", Path(recorded_path).exists(), recorded_path)

        browser.close()

    result = {
        "checks": checks,
        "passed": sum(1 for c in checks if c["passed"]),
        "total": len(checks),
        "console_errors": console_errors,
    }
    (SHOTS_DIR / "e2e_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"\nE2E SUMMARY: {result['passed']}/{result['total']} checks passed, {len(console_errors)} console error(s)")


if __name__ == "__main__":
    main()
