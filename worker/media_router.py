import os
import asyncio
import tempfile
import subprocess
import httpx

VOICE_MAP = {
    "dasha": ("dasha", "good", "ru-RU-SvetlanaNeural"),
    "masha": ("masha", "good", "ru-RU-SvetlanaNeural"),
    "julia": ("julia", "neutral", "ru-RU-SvetlanaNeural"),
    "alena": ("alena", "neutral", "ru-RU-SvetlanaNeural"),
    "ermil": ("ermil", "good", "ru-RU-DmitryNeural"),
    "zahar": ("zahar", "good", "ru-RU-DmitryNeural"),
    "filipp": ("filipp", "neutral", "ru-RU-DmitryNeural"),
}


def _split_text(text: str, limit: int = 230):
    parts, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > limit and cur:
            parts.append(cur.strip())
            cur = w
        else:
            cur += (" " if cur else "") + w
    if cur:
        parts.append(cur.strip())
    return parts or [text]


def synth_yandex(text: str, out_mp3: str, voice: str = "dasha", speed: float = 1.0):
    key = os.getenv("YANDEX_KEY", "")
    if not key:
        raise RuntimeError("YANDEX_KEY не задан")

    y_voice, y_role, _ = VOICE_MAP.get(voice, VOICE_MAP["dasha"])
    print(f"[TTS] Yandex voice={y_voice}, role={y_role}, speed={speed}")
    chunks = _split_text(text)
    tmpdir = tempfile.mkdtemp()
    files = []
    url = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"
    headers = {"Authorization": f"Api-Key {key}"}

    for i, ch in enumerate(chunks):
        base = {
            "text": ch, "lang": "ru-RU", "voice": y_voice,
            "format": "mp3", "sampleRateHertz": "48000",
            "speed": f"{max(0.8, min(1.4, float(speed or 1.0))):.2f}",
        }
        ok = False
        for extra in ({"role": y_role}, {"role": "neutral"}, {}):
            data = dict(base)
            data.update(extra)
            r = httpx.post(url, headers=headers, data=data, timeout=120)
            if r.status_code < 400:
                content = r.content
                ok = True
                break
        if not ok:
            raise RuntimeError(f"Yandex TTS error: {r.status_code} {r.text[:200]}")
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
        check=True
    )
    return out_mp3


def synth_edge(text: str, out_mp3: str, voice: str = "ru-RU-SvetlanaNeural"):
    import edge_tts
    print(f"[TTS] Edge fallback voice={voice}")
    async def _run():
        c = edge_tts.Communicate(text, voice)
        await c.save(out_mp3)
    asyncio.run(_run())
    return out_mp3


def synthesize(text: str, out_mp3: str, voice: str | None = None, speed: float = 1.0) -> str:
    voice = (voice or "dasha").strip().lower()
    if voice not in VOICE_MAP:
        voice = "dasha"
    try:
        return synth_yandex(text, out_mp3, voice=voice, speed=speed)
    except Exception as e:
        print("Yandex TTS failed, fallback Edge:", e)
        _, _, edge_voice = VOICE_MAP[voice]
        return synth_edge(text, out_mp3, voice=edge_voice)
