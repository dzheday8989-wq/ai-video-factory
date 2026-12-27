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
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"scope": "GIGACHAT_API_PERS"},
            verify=False,
            timeout=30,
        )
        if r.status_code >= 400:
            print("GigaChat oauth error:", r.status_code, r.text[:200])
            return None
        j = r.json()
        _giga_token["token"] = j["access_token"]
        _giga_token["exp"] = time.time() + 25 * 60

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    r = httpx.post(
        "https://gigachat.devices.sberbank.ru/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {_giga_token['token']}"},
        json={
            "model": os.getenv("GIGACHAT_MODEL", "GigaChat"),
            "messages": messages,
            "temperature": 0.7,
        },
        verify=False,
        timeout=60,
    )
    if r.status_code >= 400:
        print("GigaChat chat error:", r.status_code, r.text[:200])
        return None
    return r.json()["choices"][0]["message"]["content"]


def _openai_compat(url: str, key: str, model: str, prompt: str, system: str = "") -> str | None:
    if not key:
        return None
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    try:
        r = httpx.post(
            url,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": messages, "temperature": 0.7},
            timeout=60,
        )
        if r.status_code >= 400:
            print("LLM fallback error:", url, r.status_code, r.text[:200])
            return None
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print("LLM fallback exception:", e)
        return None


def call_llm(prompt: str, system: str = "") -> str:
    ans = _gigachat(prompt, system)
    if ans:
        return ans.strip()

    ans = _openai_compat(
        "https://api.groq.com/openai/v1/chat/completions",
        os.getenv("GROQ_API_KEY", ""),
        os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        prompt,
        system,
    )
    if ans:
        return ans.strip()

    ans = _openai_compat(
        "https://openrouter.ai/api/v1/chat/completions",
        os.getenv("OPENROUTER_API_KEY", ""),
        os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-chat-v3-0324:free"),
        prompt,
        system,
    )
    if ans:
        return ans.strip()

    return "{}"
