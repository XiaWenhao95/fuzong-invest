"""
Phase 2: 仅转写 — 扫描已下载的视频，提取音频并 ASR
独立运行，断点续跑，每完成一条立即写入进度
"""
import subprocess, sys, json, time, os
from pathlib import Path
from datetime import datetime
from faster_whisper import WhisperModel

OUT = Path("C:/work/fuzong/transcripts")
MODEL_DIR = "C:/work/fuzong/models/small"
PROG = Path("C:/work/fuzong/transcribe_progress.json")


def main():
    if not OUT.exists():
        print("No transcripts dir yet")
        return

    # Find all videos without transcripts
    videos = []
    for d in sorted(os.listdir(str(OUT))):
        dp = OUT / d
        if not dp.is_dir():
            continue
        vpath = dp / "video.mp4"
        tpath = dp / "transcript.md"
        if vpath.exists() and vpath.stat().st_size > 1000000:
            if not (tpath.exists() and tpath.stat().st_size > 500):
                meta = dp / "meta.json"
                title = d
                if meta.exists():
                    try:
                        m = json.loads(meta.read_text(encoding="utf-8"))
                        title = m.get("title", d)
                    except: pass
                videos.append((d, str(vpath), title))

    print(f"Found {len(videos)} videos needing transcription")

    if not videos:
        print("All done!")
        return

    # Load progress
    done = set()
    if PROG.exists():
        try: done = set(json.loads(PROG.read_text(encoding="utf-8")).get("done", []))
        except: pass

    pending = [(v, p, t) for v, p, t in videos if v not in done]
    print(f"Already done: {len(done)}, pending: {len(pending)}")

    if not pending:
        print("All done!")
        return

    print("Loading ASR model...")
    model = WhisperModel(MODEL_DIR, device="cpu", compute_type="int8")
    print("Ready.\n")

    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    for i, (vid, vpath, title) in enumerate(pending):
        dp = OUT / vid
        apath = dp / "audio.wav"
        tpath = dp / "transcript.md"
        n = len(done) + 1
        total = len(videos)

        print(f"[{n}/{total}] {vid[:10]}... {title[:25]}", end="", flush=True)
        t0 = time.time()

        try:
            # Extract audio if needed
            if not apath.exists():
                subprocess.run(
                    [ffmpeg, "-i", vpath, "-ac", "1", "-ar", "16000", "-y", str(apath)],
                    capture_output=True, check=True, timeout=120,
                )

            # Transcribe
            segments, info = model.transcribe(str(apath), language="zh", beam_size=5, vad_filter=True)

            count = 0
            with open(tpath, "w", encoding="utf-8") as f:
                f.write(f"# {title}\n\n")
                f.write(f"Date: {datetime.now():%Y-%m-%d %H:%M}\n")
                f.write(f"Lang: {info.language} ({info.language_probability:.2f})\n\n---\n\n")
                f.flush()
                for seg in segments:
                    text = seg.text.strip()
                    if text:
                        f.write(f"[{seg.start:.0f}s] {text}\n")
                        count += 1
                        if count % 100 == 0:
                            f.flush()
                f.flush()

            elapsed = time.time() - t0
            kb = tpath.stat().st_size // 1024
            print(f" -> {count}seg {kb}KB {elapsed:.0f}s", flush=True)

            done.add(vid)
            json.dump({"done": list(done)}, open(str(PROG), "w", encoding="utf-8"))

        except Exception as e:
            print(f" ERR: {type(e).__name__}: {str(e)[:60]}", flush=True)
            # Remove broken transcript
            if tpath.exists():
                tpath.unlink()

    print(f"\nDone: {len(done)} transcripts")


if __name__ == "__main__":
    main()
