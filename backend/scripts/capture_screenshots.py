"""README 界面截图流水线：真实启动前后端 → 注册并播种数据 → Playwright 抓图 → 写入 img/。

用法（需先启动后端 8000 mock 模式与前端 8080）：
  backend:  $env:HEYGEM_AI_MODE='mock'; $env:HEYGEM_MOCK_DELAY_FACTOR='0.05'; python main.py
  web:      npm run dev
  然后：    python scripts/capture_screenshots.py

产物（img/）：
  v3-login.png / v3-home-empty.png / v3-works.png / v3-avatars-filled.png /
  v3-voices-filled.png / v3-editor.png / v3-works-filled.png / v3-home-filled.png /
  v3-share.png / v3-account-settings.png / v3-home-mobile.png / v3-home-light.png
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

import httpx
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8080"
API = "http://127.0.0.1:8000"
IMG = pathlib.Path(__file__).resolve().parent.parent.parent / "img"
PASSWORD = "strong-pass-2026"


def wait_backend(timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{API}/api/system/status", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("后端未就绪：请先启动 backend（HEYGEM_AI_MODE=mock）")


def make_media() -> dict[str, str]:
    """生成合法的头像视频与配音音频（时长满足业务下限）。"""
    tmp = tempfile.mkdtemp(prefix="heygem-shot-")
    video = os.path.join(tmp, "face.mp4")
    audio = os.path.join(tmp, "voice.wav")
    subprocess.run(
        f'ffmpeg -y -f lavfi -i "testsrc2=size=640x360:rate=25:duration=31" '
        f'-c:v libx264 -pix_fmt yuv420p "{video}"',
        shell=True,
        capture_output=True,
    )
    subprocess.run(
        f'ffmpeg -y -f lavfi -i "sine=frequency=440:duration=31" -c:a pcm_s16le "{audio}"',
        shell=True,
        capture_output=True,
    )
    assert os.path.exists(video) and os.path.exists(audio), "媒体生成失败（需要 ffmpeg）"
    return {"video": video, "audio": audio}


def poll(url: str, headers: dict, key: str, expect: tuple[str, ...], timeout: float = 90.0) -> dict:
    deadline = time.time() + timeout
    payload: dict = {}
    while time.time() < deadline:
        resp = httpx.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        if payload.get(key) in expect:
            return payload
        time.sleep(0.4)
    raise SystemExit(f"等待状态超时：{url} -> {payload.get(key)}")


def seed(email: str, media: dict[str, str]) -> str:
    """通过真实 API 播种：数字人 → 声音 → 作品 → 分享链接；返回分享 token。"""
    with httpx.Client(base_url=API, timeout=60) as client:
        reg = client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
        reg.raise_for_status()
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        with open(media["video"], "rb") as fh:
            avatar = client.post(
                "/api/avatars",
                headers=headers,
                data={"name": "主播 · 小禾"},
                files={"video_file": ("face.mp4", fh, "video/mp4")},
            )
            avatar.raise_for_status()
        avatar = poll(f"{API}/api/avatars/{avatar.json()['id']}", headers, "status", ("ready",))

        with open(media["audio"], "rb") as fh:
            voice = client.post(
                "/api/voices",
                headers=headers,
                data={"name": "温和女声"},
                files={"audio_file": ("voice.wav", fh, "audio/wav")},
            )
            voice.raise_for_status()
        voice = poll(f"{API}/api/voices/{voice.json()['id']}", headers, "status", ("complete",))

        videos = []
        for title, category in (
            ("新品发布口播 · 第一版", "product"),
            ("课程导学 · 三分钟讲清楚", "course"),
        ):
            with open(media["audio"], "rb") as fh:
                created = client.post(
                    "/api/videos",
                    headers=headers,
                    data={
                        "title": title,
                        "avatar_id": avatar["id"],
                        "voice_id": voice["id"],
                        "script": "大家好，今天我们聊聊这个新品的三个亮点。",
                        "category": category,
                    },
                    files={"audio_file": ("voice.wav", fh, "audio/wav")},
                )
            created.raise_for_status()
            videos.append(poll(f"{API}/api/videos/{created.json()['id']}", headers, "status", ("success",)))

        share = client.post(f"/api/videos/{videos[0]['id']}/share", headers=headers)
        share.raise_for_status()
        return share.json()["share_token"]


def main() -> int:
    wait_backend()
    IMG.mkdir(parents=True, exist_ok=True)
    media = make_media()
    stamp = int(time.time())
    empty_email = f"shot-empty-{stamp}@example.com"
    filled_email = f"shot-{stamp}@example.com"
    share_token = seed(filled_email, media)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def shot(name: str) -> None:
            page.wait_for_timeout(450)
            path = IMG / name
            page.screenshot(path=str(path))
            print(f"wrote {path.relative_to(IMG.parent)} ({path.stat().st_size // 1024} KB)")

        # 登录页（未登录态）
        page.goto(BASE + "/login", wait_until="networkidle")
        page.wait_for_timeout(700)
        shot("v3-login.png")

        # 新账号注册 → 工作台（首跑空态）→ 作品库空态
        page.get_by_role("tab").nth(1).click()
        page.wait_for_timeout(250)
        page.get_by_label("邮箱").first.fill(empty_email)
        page.get_by_label("密码", exact=True).first.fill(PASSWORD)
        confirm = page.get_by_label("确认密码")
        if confirm.count():
            confirm.first.fill(PASSWORD)
        page.locator('form button[type="submit"]').first.click()
        page.wait_for_timeout(2500)
        skip = page.locator('[aria-label="跳过"]')
        if skip.count():
            skip.first.click()
            page.wait_for_timeout(500)
        shot("v3-home-empty.png")

        page.goto(BASE + "/works", wait_until="networkidle")
        page.wait_for_timeout(700)
        shot("v3-works.png")

        # 切换到播种过数据的账号（新上下文，避免沿用空账号会话）
        ctx.close()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(BASE + "/login", wait_until="networkidle")
        page.wait_for_timeout(500)
        page.get_by_label("邮箱").first.fill(filled_email)
        page.get_by_label("密码", exact=True).first.fill(PASSWORD)
        page.locator('form button[type="submit"]').first.click()
        page.wait_for_timeout(2500)
        skip = page.locator('[aria-label="跳过"]')
        if skip.count():
            skip.first.click()
            page.wait_for_timeout(500)

        for path, name in (
            ("/avatars", "v3-avatars-filled.png"),
            ("/voices", "v3-voices-filled.png"),
            ("/editor", "v3-editor.png"),
        ):
            page.goto(BASE + path, wait_until="networkidle")
            page.wait_for_timeout(900)
            shot(name)

        # 作品库（有作品）
        page.goto(BASE + "/works", wait_until="networkidle")
        page.wait_for_timeout(900)
        shot("v3-works-filled.png")

        # 工作台（有数据：统计 + 最近作品 + 近 7 天节奏）
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(900)
        shot("v3-home-filled.png")

        # 账户设置弹窗
        settings = page.locator('button[aria-label="账户设置"]')
        if settings.count():
            settings.first.click()
            page.wait_for_timeout(600)
            shot("v3-account-settings.png")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)

        # 移动端（390 宽）
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(600)
        shot("v3-home-mobile.png")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.wait_for_timeout(400)

        # 浅色主题
        theme = page.locator('button[aria-label="切换主题"]')
        if theme.count():
            theme.first.click()
            page.wait_for_timeout(600)
            shot("v3-home-light.png")
            theme.first.click()
            page.wait_for_timeout(300)

        # 公开分享落地页（全新未登录上下文，验证免登录可达）
        guest = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        gpage = guest.new_page()
        gpage.goto(f"{BASE}/s/{share_token}", wait_until="networkidle")
        gpage.wait_for_timeout(900)
        gpage.screenshot(path=str(IMG / "v3-share.png"))
        print(f"wrote img/v3-share.png ({(IMG / 'v3-share.png').stat().st_size // 1024} KB)")
        if errors:
            print("page errors:", errors[:3])
        browser.close()

    print(f"done: {len(list(IMG.glob('v3-*.png')))} v3 screenshots in img/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
