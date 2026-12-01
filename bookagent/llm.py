import json
import re
import time
from importlib import import_module

try:
    _groq = import_module("groq")
    Groq = _groq.Groq
    RateLimitError = _groq.RateLimitError
    NotFoundError = _groq.NotFoundError
except ModuleNotFoundError:
    Groq = None

    class RateLimitError(Exception):
        pass

    class NotFoundError(Exception):
        pass

from . import config

_client = None
_modelo_activo = None


# prende la conexion con groq usando tu llave secreta del archivo .env
def cliente():
    global _client
    if _client is None:
        if Groq is None:
            raise ImportError("Falta la dependencia groq. Instálala con: pip install groq")
        if not config.GROQ_API_KEY:
            raise ValueError("Falta GROQ_API_KEY en el archivo .env")
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


# pregunta a groq que cerebros de ia estan prendidos en tu cuenta y escoge el mejor
def obtener_modelo_valido():
    """Consulta la API de Groq y elige un modelo realmente habilitado en tu cuenta."""
    global _modelo_activo
    if _modelo_activo:
        return _modelo_activo

    try:
        modelos = [
            m.id
            for m in cliente().models.list().data
            if not any(
                x in m.id.lower()
                for x in ("whisper", "guard", "tts", "embed", "rerank")
            )
        ]
    except Exception:
        modelos = []

    preferidos = [
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
        "qwen/qwen3-32b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
        config.TEXT_MODEL,
    ]
    for candidato in preferidos:
        if candidato and candidato in modelos:
            _modelo_activo = candidato
            return _modelo_activo

    if modelos:
        _modelo_activo = modelos[0]
        return _modelo_activo

    return "openai/gpt-oss-120b"


# borra lo que la ia penso en voz alta para dejar solo la respuesta limpia
def quitar_pensamiento(texto):
    return re.sub(
        r"<think>[\s\S]*?</think>", "", texto or "", flags=re.IGNORECASE
    ).strip()


# limpia el texto de la ia y saca los datos ordenados con llaves para que python los entienda
def extraer_json(texto):
    texto = quitar_pensamiento(texto)
    texto = re.sub(r"```(?:json)?", "", texto, flags=re.IGNORECASE).strip()
    m = re.search(r"\{[\s\S]*\}", texto)
    if not m:
        raise ValueError(f"El modelo no devolvió JSON. Respuesta: {texto[:120]}")
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON inválido del modelo: {e}")


# manda tu mensaje a la ia reintenta hasta 3 veces si falla o se satura y te regresa la respuesta limpia
def chat(messages, model=None, temperature=0.4, max_tokens=1500, json_mode=True):
    global _modelo_activo
    modelo_usar = model or obtener_modelo_valido()
    tokens_usar = max(max_tokens, 1500)

    for intento in range(1, 4):
        try:
            kwargs = {
                "model": modelo_usar,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": tokens_usar,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            r = cliente().chat.completions.create(**kwargs)
            return quitar_pensamiento(r.choices[0].message.content)
        except NotFoundError:
            _modelo_activo = None
            modelo_usar = obtener_modelo_valido()
            continue
        except RateLimitError:
            if intento == 3:
                raise
            time.sleep(10 * intento)
        except Exception as e:
            err = str(e)
            if json_mode and ("response_format" in err or "json_validate_failed" in err):
                json_mode = False
                continue
            raise