import os
import time
import uuid
import httpx

_giga_token = {"token": None, "exp": 0}


def _gigachat(prompt: str, system: str = "") -> str | None:
    key = os.getenv("GIGACHAT_KEY", "")
    if not key:
        return None
    if not _giga_token["token"] or time.time() > _giga_token["exp"]:
        r = httpx.post(
            "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
            headers={
                "Authorization": f"Basic {key}",
                "RqUID": str(uuid.uuid4()),
                "Content-Type
