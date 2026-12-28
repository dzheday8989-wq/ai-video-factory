import os
import asyncio
import tempfile
import subprocess
import httpx


def _split_text(text: str, limit: int = 240):
    parts, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > limit:
            parts.append(cur.strip())
            cur = word
        else:
            cur += (" " if cur else "") + word
    if cur:
        parts.append(cur.strip())
    return parts or [text]


VOICE_ROLES = {
    "dasha": "friendly",
    "masha": "friendly",
    "lera": "friendly",
    "ermil": "good",
    "zahar": "good",
    "julia": "neutral",
    "filipp": "neutral",
    "alena": "neutral",
    "oksana": "neutral",
}

VOICE_FALLBACK_EDGE = {
    "dasha": "ru-RU-SvetlanaNeural",
    "masha": "ru-RU-SvetlanaNeural",
    "lera": "ru-RU-SvetlanaNeural",
    "julia": "ru-RU-SvetlanaNeural",
    "ermil": "ru-RU-DmitryNeural",
    "zahar": "ru-RU-DmitryNeural",
    "filipp": "ru-RU-DmitryNeural",
}


def _synth_yandex_chunk(text: str, key: str, voice: str, role: str, speed: float) -> bytes:
    base_data = {
        "text": text,
        "lang": "ru-RU",
        "voice": voice,
        "format": "mp3",
        "sampleRateHertz": "48000",
        "speed": f"{speed:.2f}",
    }
    data_with_role = dict(base_data)
    if role:
        data_with_role["role"] = role

    headers = {"Authorization": f"Api-Key {key}"}
    url = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"

    r = httpx.post(url, headers=headers, data=data_with_role, timeout=120)
    if r.status_code >= 400 and role:
        r = httpx.post(url, headers=headers, data=base_data, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"Yandex TTS {r.status_code}: {r.text[:200]}")
    return r.content


def synth_yandex(text: str, out_mp3: str, voice: str = "dasha", speed: float = 1.0):
    key = os.getenv("YANDEX_KEY", "")
    if not key:
        raise RuntimeError("YANDEX_KEY не задан")

    speed = max(0.8, min(1.4, float(speed or 1.0)))
    role = VOICE_ROLES.get(voice, "neutral")
    chunks = _split_text(text, limit=230)
    tmpdir = tempfile.mkdtemp()
    files = []

    for i, ch in enumerate(chunks):
        content = _synth_yandex_chunk(ch, key, voice, role, speed)
        p = os.path.join(tmpdir, f"{i}.mp3")
        with open(p, "wb") as f:
            f.write(content)
        files.append(p)

    if len(files) == 1:
        os.replace(files[0], out_mp3)
        return out_mp3

    listfile = os.path.join(tmpdir, "list.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        for p in files:
            f.write(f"file '{p}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-c", "copy", out_mp3],
        check=True,
    )
    return out_mp3


def synth_edge(text: str, out_mp3: str, voice: str = "ru-RU-SvetlanaNeural"):
    import edge_tts

    async def _run():
        c = edge_tts.Communicate(text, voice)
        await c.save(out_mp3)

    asyncio.run(_run())
    return out_mp3


def synthesize(text: str, out_mp3: str, voice: str | None = None, speed: float = 1.0) -> str:
    voice = voice or "dasha"
    try:
        return synth_yandex(text, out_mp3, voice=voice, speed=speed)
    except Exception as e:
        print("Yandex TTS failed, fallback to Edge:", e)
        edge_voice = VOICE_FALLBACK_EDGE.get(voice, "ru-RU-SvetlanaNeural")
        return synth_edge(text, out_mp3, voice=edge_voice)
