import os
import json
import tempfile
import subprocess
import httpx
from shared.llm_router import call_llm
from worker.media_router import synthesize
from worker.ffmpeg_pipeline import (
    _download_img, _make_scene_video, _concat_scenes, _audio_duration,
    _send_video, _send_msg, update_progress, _write_ass, _burn_subs_hook, _apply_unique,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")


def handle_music_video(task: dict):
    user_id = task["user_id"]
    payload = task["payload"]
    track_id = payload.get("track_id")
    settings = payload.get("settings", {})

    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/tracks?id=eq.{track_id}&limit=1",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"},
        timeout=15,
    )
    rows = r.json() if r.status_code < 400 else []
    if not rows:
        _send_msg(user_id, f"⚠️ Трек #{track_id} не найден.")
        return

    track = rows[0]
    audio_url = track.get("audio_url") or ""
    if not audio_url:
        _send_msg(user_id, f"⚠️ У трека #{track_id} нет audio_url.")
        return

    tmpdir = tempfile.mkdtemp(prefix=f"mv_{task['id']}_")
    audio_path = os.path.join(tmpdir, "song.mp3")
    with open(audio_path, "wb") as f:
        f.write(httpx.get(audio_url, timeout=180).content)
    dur = _audio_duration(audio_path)

    n_scenes = max(3, min(6, int(settings.get("clips", 4))))
    prompt = (
        f"Ты режиссёр музыкального клипа. Песня: «{track.get('title', '')}». "
        f"Придумай {n_scenes} сцен для визуализации. "
        "Верни JSON: {\"scenes\": [{\"text\": \"...\", \"image\": \"english prompt\"}]}"
    )
    raw = call_llm(prompt)
    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        scenes = data.get("scenes", [])[:n_scenes] or [
            {"text": f"Сцена {i+1}", "image": f"music video scene {i+1}, cinematic"}
            for i in range(n_scenes)
        ]
    except Exception:
        scenes = [
            {"text": f"Сцена {i+1}", "image": f"music video scene {i+1}, cinematic"}
            for i in range(n_scenes)
        ]

    scene_files = []
    scenes_with_dur = []
    part_dur = dur / len(scenes)

    for i, sc in enumerate(scenes):
        update_progress(task["id"], f"Сцена {i+1}/{len(scenes)}")
        img = os.path.join(tmpdir, f"img_{i}.jpg")
        _download_img(sc["image"], img)
        a_part = os.path.join(tmpdir, f"a_{i}.mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(i * part_dur), "-t", str(part_dur),
             "-i", audio_path, "-c", "copy", a_part],
            check=True,
        )
        sc_mp4 = os.path.join(tmpdir, f"sc_{i}.mp4")
        _make_scene_video(img, a_part, sc_mp4, part_dur)
        scene_files.append(sc_mp4)
        scenes_with_dur.append((sc["text"], part_dur))

    joined = os.path.join(tmpdir, "joined.mp4")
    _concat_scenes(scene_files, joined, tmpdir)

    ass_path = os.path.join(tmpdir, "subs.ass")
    _write_ass(scenes_with_dur, ass_path, settings.get("color", "Жёлтый"))

    step_unique = os.path.join(tmpdir, "step_unique.mp4")
    _apply_unique(joined, step_unique, settings)

    final = os.path.join(tmpdir, "final.mp4")
    _burn_subs_hook(step_unique, final, tmpdir, settings, track.get("title", "Клип"))

    try:
        from bot.storage import upload_file_to_storage
        with open(final, "rb") as f:
            upload_file_to_storage(f"tasks/{task['id']}/final.mp4", f.read(), "video/mp4")
    except Exception as e:
        print("upload mv final failed:", e)

    _send_video(user_id, final, f"🎵 Клип под песню «{track.get('title', '')}» готов!")
