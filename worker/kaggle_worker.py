import os
import time
import socket
import threading
from datetime import datetime, timezone
import httpx

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}

WORKER_ID = f"kaggle-{socket.gethostname()}-{os.getpid()}"
LANES = [x.strip() for x in os.getenv("WORKER_LANES", "video").split(",")]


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
    body = {
        "status": status,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    if error:
        body["error"] = error[:1000]
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
        headers=HEADERS,
        json=body,
        timeout=15,
    )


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
    if t == "clip":
        from worker.ffmpeg_pipeline import render_clip
        render_clip(task)
    else:
        raise RuntimeError(f"Неизвестный тип задачи: {t}")


if __name__ == "__main__":
    print(f"Worker {WORKER_ID} запущен. Полосы: {LANES}")
    while True:
        worked = False
        for lane in LANES:
            task = claim(lane)
            if not task:
                continue
            worked = True
            tid = task["id"]
            print(f"[{lane}] взял #{tid} ({task['type']})")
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
            time.sleep(5)
