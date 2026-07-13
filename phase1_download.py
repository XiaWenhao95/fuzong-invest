"""
Phase 1: 仅下载 — 用 Edge 登录态拦截视频URL并下载
不跑 ASR，速度快，崩了不心疼
"""
import subprocess, sys, json, time, re, requests, os
from pathlib import Path
from playwright.sync_api import sync_playwright

WORK = Path("C:/work/fuzong")
LINKS = WORK / "video_links.txt"
PROG = WORK / "download_progress.json"
OUT = WORK / "transcripts"
EDGE_DATA = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")


def load_prog():
    if PROG.exists():
        try: return json.loads(PROG.read_text(encoding="utf-8"))
        except: pass
    return {"ok": [], "fail": []}


def save_prog(p):
    tmp = str(PROG) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    os.replace(tmp, str(PROG))


def main():
    OUT.mkdir(exist_ok=True)

    urls = list(dict.fromkeys([
        l.strip() for l in LINKS.read_text(encoding="utf-8").split("\n")
        if l.strip() and "/video/" in l
    ]))

    prog = load_prog()
    ok_ids = {item["vid"] for item in prog["ok"]}

    # Also check disk
    for d in os.listdir(str(OUT)):
        vp = OUT / d / "video.mp4"
        if vp.exists() and vp.stat().st_size > 1000000:
            ok_ids.add(d)

    print(f"Total: {len(urls)}, downloaded: {len(ok_ids)}")

    # Copy Edge profile
    temp = str(WORK / "_edge_prof")
    if os.path.exists(temp):
        import shutil
        shutil.rmtree(temp, ignore_errors=True)
    import shutil
    shutil.copytree(EDGE_DATA, temp, symlinks=False,
                    ignore=shutil.ignore_patterns(
                        "SingletonLock", "SingletonSocket", "SingletonCookie",
                        "Lockfile", "*.tmp", "*.log", "Cache", "GPUCache"))

    print("Opening browser (headless)...")
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=temp, channel="msedge", headless=True)
        page = ctx.new_page()
        page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        logged = page.evaluate("() => !document.querySelector('.login-modal')")
        print(f"Login: {'OK' if logged else '?'}")

        for i, url in enumerate(urls):
            vid = re.search(r"/video/(\d+)", url).group(1)
            if vid in ok_ids:
                continue

            done = len(ok_ids) + 1
            print(f"[{done}/{len(urls)}] {vid}", end="", flush=True)
            t0 = time.time()

            try:
                vp = ctx.new_page()
                video_urls = []
                vp.on("request", lambda r: video_urls.append(r.url)
                      if "douyinvod" in r.url and r.url not in video_urls else None)

                try:
                    vp.goto(url, wait_until="domcontentloaded", timeout=20000)
                except: pass
                time.sleep(3)

                title = (vp.title() or "").replace(" - 抖音", "").strip()[:80] or vid
                vp.close()

                if not video_urls:
                    print(" NO_URL")
                    prog["fail"].append({"vid": vid, "err": "NO_URL"})
                    save_prog(prog)
                    continue

                # Download
                d = OUT / vid
                d.mkdir(exist_ok=True)
                vpath = d / "video.mp4"

                if not vpath.exists():
                    hdrs = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": "https://www.douyin.com/",
                    }
                    r = requests.get(video_urls[-1], headers=hdrs, stream=True, timeout=300)
                    r.raise_for_status()
                    with open(vpath, "wb") as f:
                        for c in r.iter_content(8192):
                            if c: f.write(c)

                mb = vpath.stat().st_size / 1048576
                elapsed = time.time() - t0
                print(f" {title[:15]} {mb:.0f}MB {elapsed:.0f}s", flush=True)

                # Save meta
                (d / "meta.json").write_text(
                    json.dumps({"vid": vid, "url": url, "title": title}, ensure_ascii=False), encoding="utf-8")

                ok_ids.add(vid)
                prog["ok"].append({"vid": vid, "title": title})
                save_prog(prog)

            except Exception as e:
                print(f" ERR:{type(e).__name__}"[:60])
                try: vp.close()
                except: pass
                prog["fail"].append({"vid": vid, "err": str(e)[:100]})
                save_prog(prog)

        ctx.close()

    shutil.rmtree(temp, ignore_errors=True)
    print(f"\nDone: {len(prog['ok'])} ok + {len(prog['fail'])} fail")


if __name__ == "__main__":
    main()
