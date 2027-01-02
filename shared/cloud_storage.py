import os
import time
import httpx

YANDEX_TOKEN = os.getenv("YANDEX_DISK_TOKEN", "")
YANDEX_API = "https://cloud-api.yandex.net/v1/disk"


def _yh():
    if not YANDEX_TOKEN:
        raise RuntimeError("YANDEX_DISK_TOKEN не задан")
    return {"Authorization": f"OAuth {YANDEX_TOKEN}"}


def yandex_ensure_folder(path: str):
    if not path:
        return
    r = httpx.put(
        f"{YANDEX_API}/resources",
        headers=_yh(),
        params={"path": path},
        timeout=15,
    )
    if r.status_code not in (201, 409):
        r.raise_for_status()


def yandex_upload_bytes(data: bytes, remote_path: str, publish: bool = True) -> dict:
    folder = remote_path.rsplit("/", 1)[0] if "/" in remote_path else ""
    yandex_ensure_folder(folder)

    r = httpx.get(
        f"{YANDEX_API}/resources/upload",
        headers=_yh(),
        params={"path": remote_path, "overwrite": "true"},
        timeout=20,
    )
    r.raise_for_status()
    href = r.json()["href"]

    httpx.put(href, content=data, timeout=180)

    public_url = ""
    if publish:
        p = httpx.put(
            f"{YANDEX_API}/resources/publish",
            headers=_yh(),
            params={"path": remote_path},
            timeout=15,
        )
        if p.status_code < 400:
            meta = httpx.get(
                f"{YANDEX_API}/resources",
                headers=_yh(),
                params={"path": remote_path, "fields": "public_url"},
                timeout=15,
            ).json()
            public_url = meta.get("public_url", "")

    return {"path": remote_path, "public_url": public_url}


def save_video_to_yandex(data: bytes, filename: str) -> dict:
    month = time.strftime("%Y-%m")
    remote = f"AI_Factory/{month}/videos/{filename}"
    return yandex_upload_bytes(data, remote)


def save_track_to_yandex(data: bytes, filename: str) -> dict:
    month = time.strftime("%Y-%m")
    remote = f"AI_Factory/{month}/songs/{filename}"
    return yandex_upload_bytes(data, remote)
