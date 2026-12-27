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


def synth_yandex(text: str, out_mp3: str, voice: str = "filipp"):
    key = os.getenv("YANDEX_KEY", "")
    if not key:
        raise RuntimeError("YANDEX_KEY не задан")

    chunks = _split_text(text)
    tmpdir = tempfile.mkdtemp()
    files = []

    for i, ch in enumerate(chunks):
        r = httpx.post(
            "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize",
            headers={"Authorization": f"Api-Key {key}"},
            data={
                "text": ch,
                "lang": "ru-RU",
                "voice": voice,
                "format": "mp3",
                "sampleRateHertz": "48000",
            },
            timeout=120,
        )
        if r.status_code >= 400:
            raise RuntimeError(f"Yandex TTS {r.status_code}: {r.text[:200]}")
        p = os.path.join(tmpdir, f"{i}.mp3")
        with open(p, "wb") as f:
            f.write(r.content)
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


def synth_edge(text: str, out_mp3: str, voice: str = "ru-RU-DmitryNeural"):
    import edge_tts

    async def _run():
        c = edge_tts.Communicate(text, voice)
        await c.save(out_mp3)

    asyncio.run(_run())
    return out_mp3


def synthesize(text: str, out_mp3: str, voice: str | None = None) -> str:
    try:
        return synth_yandex(text, out_mp3, voice or "filipp")
    except Exception as e:
        print("Yandex TTS failed, fallback to Edge:", e)
        return synth_edge(text, out_mp3)
