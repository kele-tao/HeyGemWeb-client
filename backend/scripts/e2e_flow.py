"""前端创作全链路 E2E：注册 → 上传数字人 → 上传声音 → 编辑器四步 → 作品库 → 分享落地页。

用法（需先启动后端 8000 mock 模式与前端 8080）：
  python scripts/e2e_flow.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8080"
API = "http://127.0.0.1:8000"
TITLE = "E2E 全链路作品"

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  <- {detail}" if detail and not ok else ""))


def make_media() -> dict[str, str]:
    tmp = tempfile.mkdtemp(prefix="heygem-e2e-")
    video = os.path.join(tmp, "face.mp4")
    audio = os.path.join(tmp, "sample.wav")
    subprocess.run(
        f'ffmpeg -y -f lavfi -i "testsrc=size=320x240:rate=15:duration=31" '
        f'-c:v libx264 -pix_fmt yuv420p "{video}"',
        shell=True,
        capture_output=True,
    )
    subprocess.run(
        f'ffmpeg -y -f lavfi -i "sine=frequency=440:duration=31" -c:a pcm_s16le "{audio}"',
        shell=True,
        capture_output=True,
    )
    assert os.path.exists(video) and os.path.exists(audio), "媒体生成失败"
    return {"video": video, "audio": audio}


def wait_backend(timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{API}/api/system/status", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("后端未就绪")


def next_step(page) -> None:
    """点击编辑器底部「下一步」（最后一步是「提交生成」）。"""
    page.locator("button.btn-primary", has_text="下一步").first.click()
    page.wait_for_timeout(400)


def wait_video_done(page, timeout: float = 60.0) -> bool:
    """作品库轮询：直到卡片出现「已完成」。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        page.wait_for_timeout(1500)
        body = page.locator("body").inner_text()
        if TITLE in body and "已完成" in body:
            return True
    return False


def share_url_of(page) -> str:
    """读取作品分享地址（用页面内 fetch 带登录令牌查询作品列表）。"""
    return page.evaluate(
        """async (title) => {
            const raw = localStorage.getItem('heygem.access')
            if (!raw) return ''
            const token = JSON.parse(raw).token
            const res = await fetch('/api/videos', { headers: { Authorization: 'Bearer ' + token } })
            if (!res.ok) return ''
            const list = await res.json()
            const hit = list.find((v) => v.title === title)
            return hit && hit.share_url ? hit.share_url : ''
        }""",
        TITLE,
    )


def main() -> int:
    wait_backend()
    media = make_media()
    email = f"flow-{int(time.time())}@example.com"
    password = "strong-pass-2026"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # 1) 注册
        page.goto(BASE + "/login", wait_until="networkidle")
        page.locator('button[role="tab"]').nth(1).click()
        page.wait_for_timeout(250)
        page.get_by_label("邮箱").first.fill(email)
        page.get_by_label("密码", exact=True).first.fill(password)
        confirm = page.get_by_label("确认密码")
        if confirm.count():
            confirm.first.fill(password)
        page.locator('form button[type="submit"]').first.click()
        page.wait_for_timeout(3500)
        skip = page.locator('[aria-label="跳过"]')
        if skip.count():
            skip.first.click()
            page.wait_for_timeout(400)
        check("register", "/login" not in page.url, page.url)

        # 2) 上传数字人
        page.goto(BASE + "/avatars", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.locator("button", has_text="上传数字人").first.click()
        page.wait_for_timeout(700)
        page.locator('input[accept*="video"]').first.set_input_files(media["video"])
        page.wait_for_timeout(500)
        page.locator('input[id$="-name"]').first.fill("E2E 数字人")
        page.locator('button[type="submit"]').last.click()
        page.wait_for_timeout(8000)
        body = page.locator("body").inner_text()
        check("avatar-created", "E2E 数字人" in body or "处理中" in body or "可用" in body, body[:200])

        # 3) 上传声音
        page.goto(BASE + "/voices", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.locator("button", has_text="克隆声音").first.click()
        page.wait_for_timeout(700)
        page.locator('input[accept*="audio"]').first.set_input_files(media["audio"])
        page.wait_for_timeout(500)
        page.locator('input[id$="-name"]').first.fill("E2E 声音")
        page.locator('button[type="submit"]').last.click()
        page.wait_for_timeout(8000)
        body = page.locator("body").inner_text()
        check("voice-created", "E2E 声音" in body or "训练中" in body or "可用" in body, body[:200])

        # 4) 编辑器四步：选形象 → 选声音 → 写脚本并生成配音 → 提交
        page.goto(BASE + "/editor", wait_until="networkidle")
        page.wait_for_timeout(1200)
        check("editor-route", "/editor" in page.url, page.url)
        page.locator("button[aria-pressed]").first.click()  # 选数字人
        page.wait_for_timeout(300)
        next_step(page)
        page.locator("button[aria-pressed]").first.click()  # 选声音
        page.wait_for_timeout(300)
        next_step(page)
        page.fill("#script-input", "大家好，这是端到端链路生成的测试口播。")
        page.wait_for_timeout(200)
        page.locator("button", has_text="生成配音").first.click()
        page.wait_for_selector("audio", timeout=20000)
        check("speech-generated", page.locator("audio").count() > 0)
        next_step(page)
        page.fill("#title-input", TITLE)
        page.wait_for_timeout(200)
        page.locator("button", has_text="提交生成").first.click()
        page.wait_for_timeout(2500)
        check("submit-returns-works", "/works" in page.url, page.url)

        # 5) 作品库：等生成完成
        done = wait_video_done(page)
        check("video-succeeded", done, page.locator("body").inner_text()[:200])

        # 6) 分享：点分享按钮 → 取到分享地址 → 未登录上下文可打开落地页
        share_btn = page.locator('button[aria-label="分享"]').first
        if share_btn.count():
            share_btn.click()
            page.wait_for_timeout(1200)
        share_url = share_url_of(page)
        check("share-issued", "/api/share/" in share_url, share_url or "<empty>")
        token = share_url.rsplit("/api/share/", 1)[-1] if "/api/share/" in share_url else ""

        guest = browser.new_context(viewport={"width": 1440, "height": 900})
        gpage = guest.new_page()
        gpage.goto(f"{BASE}/s/{token}", wait_until="networkidle")
        gpage.wait_for_timeout(1200)
        gbody = gpage.locator("body").inner_text()
        check("share-page-opens-public", "/login" not in gpage.url and TITLE in gbody, gpage.url)
        check("share-page-has-video", gpage.locator("video").count() > 0, gbody[:200])
        gpage.goto(f"{BASE}/s/not-a-real-token", wait_until="networkidle")
        gpage.wait_for_timeout(1200)
        gcheck = gpage.locator("body").inner_text()
        check("share-page-invalid-state", "分享链接已失效" in gcheck, gcheck[:200])
        guest.close()

        check("no-page-errors", len(errors) == 0, " | ".join(errors[:2]))
        if errors:
            page.screenshot(path="../img/v3-e2e-failure.png")
        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
