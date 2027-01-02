import os
import time
import socket
import threading
import httpx
from datetime import datetime, timezone

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}

WORKER_ID = f"kaggle-{socket.gethostname()}-{os.getpid()}"
LANES = [x.strip() for x in os.getenv("WORKER_LANES", "video,audio,text").split(",")]


def claim(lane: str):
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/rpc/claim_task",
        headers=HEADERS,
        json={"p_lane": lane, "p_worker": WORKER_ID},
        timeout=15,
    )
    if r.status_code >= 400:
        print("claim error:", r.status_code, r.text[:200])
        return None
    data = r.json()
    return data[0] if data else None


def finish(task_id: int, status: str, error: str | None = None):
    body = {"status": status, "finished_at": datetime.now(timezone.utc).isoformat()}
    if error:
        body["error"] = error[:1000]
    httpx.patch(f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}", headers=HEADERS, json=body, timeout=15)


def set_eta(task_id: int, seconds: int):
    try:
        httpx.patch(
            f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
            headers=HEADERS,
            json={"eta_seconds": int(seconds)},
            timeout=10,
        )
    except Exception:
        pass


def start_heartbeat(task_id: int):
    stop = threading.Event()

    def loop():
        while not stop.is_set():
            try:
                httpx.patch(
                    f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
                    headers=HEADERS,
                    json={"heartbeat_at": datetime.now(timezone.utc).isoformat()},
                    timeout=10,
                )
            except Exception:
                pass
            stop.wait(60)

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return stop


def handle(task: dict):
    t = task["type"]
    if t in ("clip", "cartoon"):
        from worker.ffmpeg_pipeline import render_clip
        render_clip(task)
    elif t == "blogger_post":
        from worker.bloggers import handle_blogger_post
        handle_blogger_post(task)
    elif t == "streamer_episode":
        from worker.bloggers import handle_streamer_episode
        handle_streamer_episode(task)
    elif t == "song":
        from worker.songs import generate_song
        generate_song(task)
    elif t == "music_video":
        from worker.music_video import handle_music_video
        handle_music_video(task)
    elif t == "photo_video":
        from worker.photo_video import handle_photo_video
        handle_photo_video(task)
    elif t == "track_video":
        from worker.track_video import handle_track_video
        handle_track_video(task)
    elif t in ("series", "film"):
        from worker.series import handle_series
        handle_series(task)
    elif t == "export_cloud":
        from worker.export_task import handle_export_cloud
        handle_export_cloud(task)
    elif t == "publish_job":
        from worker.publish import handle_publish
        handle_publish(task)
    else:
        raise RuntimeError(f"Неизвестный тип задачи: {t}")


def _estimate(task: dict) -> int:
    t = task["type"]
    payload = task.get("payload", {})
    settings = payload.get("settings", {})
    if t in ("clip", "cartoon"):
        dur = int(settings.get("duration_sec") or 60)
        scenes = int(settings.get("clips") or max(1, (dur + 9) // 10))
        return max(15, scenes * 12)
    if t == "song":
        return 25
    if t in ("photo_video", "track_video"):
        return 30
    if t == "music_video":
        return 40
    if t in ("series", "film"):
        return 60
    if t in ("export_cloud", "publish_job"):
        return 15
    return 20


if __name__ == "__main__":
    print(f"Worker {WORKER_ID} запущен. Полосы: {LANES}")
    ticks = 0
    while True:
        worked = False
        for lane in LANES:
            task = claim(lane)
            if not task:
                continue
            worked = True
            tid = task["id"]
            print(f"[{lane}] взял #{tid} ({task['type']})")
            set_eta(tid, _estimate(task))
            hb = start_heartbeat(tid)
            try:
                handle(task)
                finish(tid, "done")
                print(f"✅ Задача #{tid} выполнена")
            except Exception as e:
                print(f"❌ Ошибка #{tid}: {e}")
                finish(tid, "error", str(e))
            finally:
                hb.set()
            break
        if not worked:
            ticks += 1
            if ticks % 60 == 0:
                try:
                    httpx.post(f"{SUPABASE_URL}/rest/v1/rpc/reap_stuck_tasks", headers=HEADERS, json={}, timeout=10)
                except Exception:
                    pass
            time.sleep(5)
