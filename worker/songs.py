import os
import tempfile
import subprocess
import urllib.parse
import httpx
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TDRC, TCON, APIC

from shared.llm_router import call_llm
from worker.media_router import synthesize

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")


def _audio_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).decode().strip()
    return float(out)


def _send_audio(chat_id: int, path: str, caption: str = ""):
    with open(path, "rb") as f:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendAudio",
            data={"chat_id": chat_id, "caption": caption[:1000]},
            files={"audio": f}, timeout=180
        )


def _send_photo(chat_id: int, path: str, caption: str = ""):
    if not os.path.exists(path):
        return
    with open(path, "rb") as f:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
            data={"chat_id": chat_id, "caption": caption[:1000]},
            files={"photo": f}, timeout=120
        )


def _send_msg(chat_id: int, text: str):
    httpx.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": chat_id, "text": text[:4000]}, timeout=30
    )


def _make_cover(title: str, out_jpg: str):
    try:
        url = (
            "https://image.pollinations.ai/prompt/"
            + urllib.parse.quote(f"album cover, {title}, modern, vibrant, no text, square")
            + "?width=1024&height=1024&model=flux&nologo=true"
        )
        r = httpx.get(url, timeout=90)
        with open(out_jpg, "wb") as f:
            f.write(r.content)
    except Exception as e:
        print("Cover generation failed:", e)


def _embed_tags(mp3: str, title: str, artist: str, genre: str, cover: str | None):
    try:
        tags = ID3(mp3)
    except Exception:
        from mutagen.mp3 import MP3
        MP3(mp3).add_tags()
        tags = ID3(mp3)
    tags.add(TIT2(encoding=3, text=title[:60]))
    tags.add(TPE1(encoding=3, text=artist[:60]))
    tags.add(TALB(encoding=3, text="AI Singles"))
    tags.add(TDRC(encoding=3, text="2026"))
    tags.add(TCON(encoding=3, text=genre[:40]))
    if cover and os.path.exists(cover):
        with open(cover, "rb") as f:
            tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="Cover", data=f.read()))
    tags.save()


def _extract_title(text: str, fallback: str) -> tuple[str, str]:
    lines = (text or "").strip().splitlines()
    if lines and lines[0].upper().startswith("TITLE:"):
        title = lines[0].split(":", 1)[1].strip() or fallback
        rest = "\n".join(lines[1:]).strip()
        return title[:60], rest or text
    return fallback[:60], text


def _upload_track(user_id: int, mp3_path: str, title: str, lyrics: str, settings: dict) -> int | None:
    try:
        # 1. создаём запись в tracks (без audio_url)
        row = {
            "user_id": user_id,
            "title": title,
            "lyrics": lyrics[:5000],
            "genre": settings.get("song_genre", "Поп"),
            "mood": settings.get("song_mood", "Весёлое"),
            "bpm": int(settings.get("song_bpm", 100) or 100),
            "vocal_type": settings.get("song_vocal_type", "solo"),
            "language": settings.get("song_language", "ru"),
            "duration_sec": int(settings.get("song_duration_sec", 60) or 60),
            "status": "done",
        }
        r = httpx.post(
            f"{SUPABASE_URL}/rest/v1/tracks",
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {SUPABASE_KEY}",
                "Content-Type": "application/json",
                "Prefer": "return=representation",
            },
            json=row, timeout=15
        )
        r.raise_for_status()
        track_id = r.json()[0]["id"]

        # 2. загружаем mp3 в Storage
        with open(mp3_path, "rb") as f:
            data = f.read()
        path = f"tracks/{track_id}.mp3"
        up = httpx.post(
            f"{SUPABASE_URL}/storage/v1/object/bot-media/{path}",
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {SUPABASE_KEY}",
                "Content-Type": "audio/mpeg",
                "x-upsert": "true",
            },
            content=data, timeout=120
        )
        up.raise_for_status()
        audio_url = f"{SUPABASE_URL}/storage/v1/object/public/bot-media/{path}"

        # 3. обновляем audio_url
        httpx.patch(
            f"{SUPABASE_URL}/rest/v1/tracks?id=eq.{track_id}",
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {SUPABASE_KEY}",
                "Content-Type": "application/json",
            },
            json={"audio_url": audio_url}, timeout=15
        )
        return track_id
    except Exception as e:
        print("upload track failed:", e)
        return None


def generate_song(task: dict):
    user_id = task["user_id"]
    payload = task["payload"]
    prompt = payload.get("prompt", "песня про лето")
    s = payload.get("settings", {})
    artist_name = payload.get("artist_name") or "AI Artist"

    genre = s.get("song_genre", "Поп")
    mood = s.get("song_mood", "Весёлое")
    bpm = s.get("song_bpm", 100)
    vocal_type = s.get("song_vocal_type", "solo")
    lang = s.get("song_language", "ru")
    struct = s.get("song_structure", "auto")
    instr = s.get("song_instruments", "")

    auto_mode = bool(payload.get("auto")) or str(prompt).upper() == "AUTO"

    if auto_mode:
        _send_msg(user_id, "🎼 Взял задачу: 🤖 сам придумываю актуальную тему и текст песни...")
    else:
        _send_msg(user_id, f"🎼 Взял песню в работу: «{prompt}».\nПишу текст ({genre}, {mood}, BPM {bpm})...")

    structure_hint = {
        "auto": "[Intro][Verse 1][Chorus][Verse 2][Chorus][Bridge][Outro]",
        "verse-chorus": "[Verse][Chorus][Verse][Chorus]",
        "verse-chorus-bridge": "[Verse][Chorus][Verse][Chorus][Bridge][Chorus]",
        "short": "[Verse][Chorus]",
    }.get(struct, "[Verse][Chorus]")

    if auto_mode:
        lyrics_prompt = (
            f"Ты популярный songwriter. Придумай сам цепляющую, актуальную тему и напиши текст песни на языке {lang}.\n"
            f"Жанр: {genre}. Настроение: {mood}. BPM: {bpm}. Вокал: {vocal_type}. "
            f"Инструменты: {instr or 'на усмотрение'}.\n"
            f"Разметь структуру тегами: {structure_hint}.\n"
            f"Верни сначала строку TITLE: название, затем сам текст с тегами."
        )
    else:
        lyrics_prompt = (
            f"Напиши текст песни на языке {lang} по теме: «{prompt}».\n"
            f"Жанр: {genre}. Настроение: {mood}. BPM: {bpm}. Вокал: {vocal_type}. "
            f"Инструменты: {instr or 'на усмотрение'}.\n"
            f"Разметь структуру тегами: {structure_hint}.\n"
            f"Верни только текст с тегами."
        )

    raw_lyrics = call_llm(lyrics_prompt)
    default_title = "AI Song" if auto_mode else prompt[:40].strip().capitalize()
    title, lyrics = _extract_title(raw_lyrics, default_title)

    tmpdir = tempfile.mkdtemp(prefix=f"song_{task['id']}_")
    v1 = os.path.join(tmpdir, "v1.mp3")
    voice1 = s.get("tts_voice", "dasha")
    synthesize(lyrics, v1, voice=voice1, speed=0.95)

    inputs = ["-i", v1]
    if vocal_type == "duet":
        v2 = os.path.join(tmpdir, "v2.mp3")
        voice2 = "ermil" if voice1 != "ermil" else "dasha"
        synthesize(lyrics, v2, voice=voice2, speed=0.92)
        inputs += ["-i", v2]
        fc = "[0:a]volume=1.0[a0];[1:a]volume=0.7,adelay=300|300[a1];[a0][a1]amix=inputs=2:duration=first[out]"
    elif vocal_type == "choir":
        v2 = os.path.join(tmpdir, "v2.mp3")
        v3 = os.path.join(tmpdir, "v3.mp3")
        synthesize(lyrics, v2, voice="masha", speed=0.92)
        synthesize(lyrics, v3, voice="ermil", speed=0.9)
        inputs += ["-i", v2, "-i", v3]
        fc = (
            "[0:a]volume=0.9[a0];[1:a]volume=0.6,adelay=200|200[a1];"
            "[2:a]volume=0.6,adelay=400|400[a2];"
            "[a0][a1][a2]amix=inputs=3:duration=first,aecho=0.8:0.7:60:0.3[out]"
        )
    else:
        fc = "[0:a]volume=1.0[out]"

    out_mp3 = os.path.join(tmpdir, "song.mp3")
    subprocess.run(["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "[out]", out_mp3], check=True)

    target_sec = max(10, min(600, int(s.get("song_duration_sec") or 60)))
    cur_dur = _audio_duration(out_mp3)

    if cur_dur > target_sec + 1:
        trimmed = os.path.join(tmpdir, "song_trim.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-i", out_mp3, "-t", str(target_sec),
            "-c:a", "libmp3lame", "-b:a", "192k", trimmed
        ], check=True)
        os.replace(trimmed, out_mp3)
    elif cur_dur < target_sec - 1:
        padded = os.path.join(tmpdir, "song_pad.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-i", out_mp3,
            "-af", f"apad=whole_dur={target_sec}",
            "-t", str(target_sec),
            "-c:a", "libmp3lame", "-b:a", "192k", padded
        ], check=True)
        os.replace(padded, out_mp3)

    cover = os.path.join(tmpdir, "cover.jpg")
    _make_cover(title, cover)
    _embed_tags(out_mp3, title, artist_name, genre, cover)

    _send_audio(user_id, out_mp3, f"🎼 {title} ({vocal_type}, {genre}, {mood}, ~{target_sec} сек)")
    _send_photo(user_id, cover, "🖼 Обложка")

    track_id = _upload_track(user_id, out_mp3, title, lyrics, s)

    if track_id:
        _send_msg(
            user_id,
            f"💾 Песня сохранена как трек #{track_id}. "
            + ("🎬 Клип запустится автоматически (включено «Сразу делать клип»)." if s.get("make_clip") else "Можешь нажать «🎵 Клип под песню».")
        )
        if s.get("make_clip"):
            try:
                httpx.post(
                    f"{SUPABASE_URL}/rest/v1/tasks",
                    headers={
                        "apikey": SUPABASE_KEY,
                        "Authorization": f"Bearer {SUPABASE_KEY}",
                        "Content-Type": "application/json",
                        "Prefer": "return=representation",
                    },
                    json={
                        "user_id": user_id,
                        "type": "music_video",
                        "lane": "video",
                        "mode": "music_video",
                        "priority": 5,
                        "payload": {"track_id": track_id, "settings": s},
                        "status": "queued",
                    },
                    timeout=15
                )
            except Exception as e:
                print("enqueue music_video failed:", e)
    else:
        _send_msg(user_id, f"💾 Песня готова, но сохранить трек в БД не удалось. Текст:\n{lyrics[:1500]}")
