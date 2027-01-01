"""Austauschbare Sprachmodelle. Standard ist Ollama lokal (keine Kosten, keine Daten nach aussen)."""
import json
import os
import urllib.request


def _post(url, body, headers=None, timeout=600):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def ask(cfg, system, prompt, as_json=True, timeout=600):
    provider, base, model = cfg["llm_provider"], cfg["llm_base_url"].rstrip("/"), cfg["llm_model"]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    if provider == "ollama":
        body = {"model": model, "messages": messages, "stream": False, "keep_alive": "1m",  # VRAM für Blender freigeben
                "options": {"temperature": 0.8, "num_ctx": 16384}}
        if as_json:
            body["format"] = "json"
        text = _post(base + "/api/chat", body, timeout=timeout)["message"]["content"]
    elif provider == "openai":  # auch FreeLLMAPI und andere kompatible Dienste
        key = os.environ.get("LLM_API_KEY", "")
        body = {"model": model, "messages": messages}
        text = _post(base + "/v1/chat/completions", body, {"Authorization": "Bearer " + key})["choices"][0]["message"]["content"]
    elif provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY fehlt (Umgebungsvariable)")
        body = {"model": model, "max_tokens": 8000, "system": system, "messages": messages[1:]}
        r = _post("https://api.anthropic.com/v1/messages", body, {"x-api-key": key, "anthropic-version": "2023-06-01"})
        text = "".join(b.get("text", "") for b in r["content"])
    else:
        raise RuntimeError(f"Unbekannter LLM-Anbieter {provider}")
    if not as_json:
        return text
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Modell hat kein JSON geliefert")
    return json.loads(text[start:end + 1])
