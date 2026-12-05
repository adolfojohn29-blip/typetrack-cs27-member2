"""Look up dictionary definitions with bounded requests and persistent caching."""

import json
import re
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from exceptions import ApiError
from extensions import db
from models import DictionaryCache
from pipeline.base import now, utc

SOURCE = "Free Dictionary API"
MAX_RESPONSE_BYTES = 256 * 1024


def fetch(word):
    base = current_app.config["DICTIONARY_API_BASE_URL"].rstrip("/")
    request = Request(f"{base}/{word}", headers={"Accept": "application/json"})
    with urlopen(request, timeout=3) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("Dictionary response exceeds size limit.")
    entries = json.loads(body)
    if not isinstance(entries, list):
        raise ValueError("Unexpected dictionary response.")
    definitions = []
    phonetic = ""
    for entry in entries:
        if not phonetic and isinstance(entry.get("phonetic"), str):
            phonetic = entry["phonetic"]
        for meaning in entry.get("meanings", []):
            for item in meaning.get("definitions", []):
                if isinstance(item.get("definition"), str):
                    definitions.append({"part_of_speech": meaning.get("partOfSpeech", ""),
                                        "definition": item["definition"]})
    if not definitions:
        raise ValueError("Dictionary response contained no definitions.")
    return {"word": word, "phonetic": phonetic, "definitions": definitions, "source": SOURCE}


def save_lookup(word, payload, fetched_at):
    values = {
        "status": "found" if payload else "not_found",
        "payload_json": json.dumps(payload) if payload else None,
        "fetched_at": fetched_at,
        "expires_at": fetched_at + timedelta(hours=24 if payload else 1),
    }
    result = db.session.execute(update(DictionaryCache).where(
        DictionaryCache.word == word
    ).values(**values))
    if result.rowcount == 0:
        try:
            with db.session.begin_nested():
                db.session.add(DictionaryCache(word=word, **values))
                db.session.flush()
        except IntegrityError:
            db.session.execute(update(DictionaryCache).where(
                DictionaryCache.word == word
            ).values(**values))
    db.session.commit()


def not_found():
    return ApiError("Word not found.", "dictionary_not_found", 404)


def lookup(word):
    if not re.fullmatch(r"[A-Za-z]{1,64}", word):
        raise ApiError("Use 1 to 64 ASCII letters.", "invalid_word")
    word = word.lower()
    cached = db.session.get(DictionaryCache, word)
    moment = now()
    stale = json.loads(cached.payload_json) if cached and cached.status == "found" else None
    if cached and utc(cached.expires_at) > moment:
        if stale is None:
            raise not_found()
        return dict(stale, cached=True, stale=False)

    try:
        payload = fetch(word)
    except HTTPError as exc:
        status = exc.code
        exc.close()
        if status == 404:
            save_lookup(word, None, now())
            raise not_found() from None
    except (URLError, TimeoutError, OSError, ValueError, AttributeError, TypeError):
        pass
    else:
        save_lookup(word, payload, now())
        return dict(payload, cached=False, stale=False)

    if stale is not None:
        return dict(stale, cached=True, stale=True)
    raise ApiError("Dictionary provider is unavailable.", "dictionary_unavailable", 503)
