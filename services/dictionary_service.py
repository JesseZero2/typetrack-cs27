import json
import re
import requests

# Developer: Codex; activity: live Dictionary timeout and sanitized diagnostics.
# Developer: Codex; activity: exact-word Datamuse fallback for upstream outages.

# Batch 5 - Codex, for Jesse: bounded recursion over the provider's real schema.

from datetime import datetime, timedelta, timezone
from time import monotonic
from urllib.parse import quote, urlsplit

from flask import current_app

from sqlalchemy.dialects.sqlite import (
    insert as sqlite_insert
)

from sqlalchemy.dialects.postgresql import (
    insert as postgresql_insert
)

from exceptions import ApiError
from extensions import db
from models import DictionaryCache


# Exact endpoint documented by the provider.
PROVIDER_URL = (
    "https://api.dictionaryapi.dev/api/v2/entries/en"
)

SUCCESS_TTL = timedelta(hours=24)
NOT_FOUND_TTL = timedelta(hours=1)

MAX_DEFINITIONS = 3
MAX_DEFINITION_LENGTH = 1000

# Allow external DNS/TLS and response latency without retries or unbounded waits.
REQUEST_TIMEOUT = (5, 10)
DATAMUSE_URL = "https://api.datamuse.com/words"


class DictionaryServiceError(ApiError):
    """Represents a controlled dictionary provider failure."""

    def __init__(self, allow_stale=False, allow_fallback=False):

        super().__init__(
            "Dictionary service is temporarily unavailable.",
            "dictionary_unavailable",
            503
        )

        self.allow_stale = allow_stale
        self.allow_fallback = allow_fallback


def normalize_word(word):
    """Validate a word before constructing a provider URL."""

    if (
        not isinstance(word, str)
        or not re.fullmatch(r"[A-Za-z]{1,64}", word)
    ):
        raise ApiError(
            "Enter a word containing 1 to 64 ASCII letters.",
            "invalid_dictionary_word",
            400
        )

    return word.lower()


def utc_datetime(value):
    """Normalize SQLite or PostgreSQL timestamps to UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def clean_text(value, max_length):
    """Accept only nonempty strings with bounded length."""

    if not isinstance(value, str):
        return ""

    return value.strip()[:max_length]


def trusted_attribution_url(value, hosts):
    """Allow supported attribution URLs only."""

    if not isinstance(value, str) or len(value) > 300:
        return ""

    try:
        parsed = urlsplit(value)

        if (
            parsed.scheme == "https"
            and parsed.hostname in hosts
            and not parsed.username
            and not parsed.password
        ):
            return value

    except ValueError:
        pass

    return ""


def build_source(entries):
    """Preserve provider attribution and supported licenses."""

    parts = ["Free Dictionary API"]

    for entry in entries:

        if not isinstance(entry, dict):
            continue

        license_data = entry.get("license")

        if isinstance(license_data, dict):

            name = clean_text(
                license_data.get("name"),
                80
            )

            url = trusted_attribution_url(
                license_data.get("url"),
                {"creativecommons.org"}
            )

            if name:
                value = f"License: {name}"

                if url:
                    value += f" ({url})"

                if value not in parts:
                    parts.append(value)

        source_urls = entry.get("sourceUrls")

        if isinstance(source_urls, list):

            for value in source_urls:

                url = trusted_attribution_url(
                    value,
                    {"en.wiktionary.org", "wiktionary.org"}
                )

                if url and url not in parts:
                    parts.append(url)

    return " | ".join(parts)[:1000]


def iter_definition_records(node, path=("meanings", "definitions"), part_of_speech=""):
    """Walk the provider's two-level tree, never arbitrary untrusted JSON depth.

    Each recursive call consumes one schema key. The leaf emits a normalized
    definition; malformed branches emit nothing, matching the existing policy.
    Only these suffixes are valid: at most two recursive calls (three frames).
    """
    if path not in (("meanings", "definitions"), ("definitions",), ()):
        raise ValueError("Unsupported dictionary traversal depth or path.")
    if not isinstance(node, dict):
        return
    if not path:
        definition = clean_text(node.get("definition"), MAX_DEFINITION_LENGTH)
        if definition and part_of_speech:
            yield {"part_of_speech": part_of_speech, "definition": definition}
        return
    if path == ("definitions",):
        part_of_speech = clean_text(node.get("partOfSpeech"), 40)
        if not part_of_speech:
            return
    children = node.get(path[0], [])
    if not isinstance(children, list):
        return
    for child in children:
        yield from iter_definition_records(child, path[1:], part_of_speech)


def normalize_provider_payload(word, raw):
    """Extract only the supported dictionary fields."""

    if not isinstance(raw, list) or not raw:
        raise DictionaryServiceError()

    definitions = []
    phonetic = ""

    entries = []

    for entry in raw:

        if not isinstance(entry, dict):
            continue

        provider_word = entry.get("word")

        if (
            not isinstance(provider_word, str)
            or provider_word.lower() != word
        ):
            continue

        entries.append(entry)

        if not phonetic:

            phonetic = clean_text(
                entry.get("phonetic"),
                120
            )

        if not phonetic:

            phonetics = entry.get("phonetics", [])

            if isinstance(phonetics, list):

                for item in phonetics:

                    if not isinstance(item, dict):
                        continue

                    phonetic = clean_text(
                        item.get("text"),
                        120
                    )

                    if phonetic:
                        break

        if len(definitions) >= MAX_DEFINITIONS:
            continue

        for normalized in iter_definition_records(entry):
            if normalized not in definitions:
                definitions.append(normalized)
            if len(definitions) >= MAX_DEFINITIONS:
                break

    if not definitions:
        raise DictionaryServiceError()

    return {
        "word": word,
        "phonetic": phonetic or None,
        "definitions": definitions,
        "source": build_source(entries)
    }


def fetch_primary_provider(word):
    """Fetch a validated word from the fixed external API."""

    started_at = monotonic()

    def log_failure(reason, status=None, error=None):
        # Never log words, URLs, response bodies, credentials or exception text.
        current_app.logger.warning(
            "Dictionary provider failure reason=%s status=%s elapsed_ms=%d exception=%s",
            reason, status, int((monotonic() - started_at) * 1000),
            type(error).__name__ if error is not None else "none"
        )

    configured_url = current_app.config.get(
        "DICTIONARY_API_BASE_URL",
        PROVIDER_URL
    )

    if (
        not isinstance(configured_url, str)
        or configured_url.rstrip("/") != PROVIDER_URL
    ):
        log_failure("configuration_mismatch")
        raise DictionaryServiceError()

    encoded_word = quote(word, safe="")

    url = f"{PROVIDER_URL}/{encoded_word}"

    try:
        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )

    except requests.RequestException as error:

        reason = (
            "timeout" if isinstance(error, requests.Timeout)
            else "connection_failure" if isinstance(error, requests.ConnectionError)
            else "request_failure"
        )
        log_failure(reason, error=error)
        raise DictionaryServiceError(
            allow_stale=True,
            allow_fallback=isinstance(error, (requests.Timeout, requests.ConnectionError))
        ) from error

    status = response.status_code

    if status == 404:
        return None

    if status == 429 or 500 <= status <= 599:

        log_failure("rate_limited" if status == 429 else "upstream_server_error", status)
        raise DictionaryServiceError(
            allow_stale=True, allow_fallback=True
        )

    try:
        response.raise_for_status()

    except requests.RequestException as error:

        log_failure("http_403" if status == 403 else "http_error", status, error)
        raise DictionaryServiceError(allow_fallback=status in (401, 403)) from error

    if status != 200:
        log_failure("http_403" if status == 403 else "unexpected_status", status)
        raise DictionaryServiceError(allow_fallback=status in (401, 403))

    try:
        raw = response.json()

    except ValueError as error:

        log_failure("invalid_json", status, error)
        raise DictionaryServiceError() from error

    try:
        return normalize_provider_payload(word, raw)
    except DictionaryServiceError as error:
        log_failure("normalization_failure", status, error)
        raise


def normalize_datamuse_payload(word, raw):
    """Adapt exact matches only; Datamuse defs contain POS + tab + definition."""
    if not isinstance(raw, list) or not raw:
        raise DictionaryServiceError()
    meanings = []
    parts = {"n": "noun", "v": "verb", "adj": "adjective",
             "adv": "adverb", "u": "other"}
    for entry in raw:
        if not isinstance(entry, dict) or entry.get("word") != word:
            continue
        # Do not silently present another headword's definitions as this word.
        if entry.get("defHeadword", word) != word:
            continue
        definitions = entry.get("defs")
        if not isinstance(definitions, list):
            continue
        for value in definitions:
            if not isinstance(value, str):
                continue
            code, separator, definition = value.partition("\t")
            if separator and code in parts and definition.strip():
                meanings.append({"partOfSpeech": parts[code],
                                 "definitions": [{"definition": definition}]})
    # Reuse the bounded recursive normalizer and its limits/deduplication.
    payload = normalize_provider_payload(word, [{"word": word, "meanings": meanings}])
    payload["source"] = (
        "Datamuse API (https://www.datamuse.com/api/) | "
        "Definition sources: Wiktionary and WordNet | "
        f"https://en.wiktionary.org/wiki/{word} | https://wordnet.princeton.edu/"
    )
    return payload


def fetch_datamuse(word):
    """Make one bounded request to the separate, documented fallback provider."""
    started_at = monotonic()
    params = {"sp": word, "md": "d", "max": 1}
    try:
        response = requests.get(DATAMUSE_URL, params=params,
                                timeout=REQUEST_TIMEOUT, allow_redirects=False)
        if response.status_code != 200:
            raise DictionaryServiceError()
        return normalize_datamuse_payload(word, response.json())
    except (requests.RequestException, ValueError, DictionaryServiceError) as error:
        # Never log request URLs/params, words or bodies.
        current_app.logger.warning(
            "Dictionary fallback failure provider=datamuse elapsed_ms=%d exception=%s",
            int((monotonic() - started_at) * 1000), type(error).__name__
        )
        raise DictionaryServiceError() from error


def fetch_provider(word):
    """Keep the primary authoritative; use Datamuse only for access/outage errors."""
    try:
        return fetch_primary_provider(word)
    except DictionaryServiceError as primary_error:
        if not primary_error.allow_fallback:
            raise
        try:
            return fetch_datamuse(word)
        except DictionaryServiceError:
            # Preserve the primary failure's existing stale-cache policy.
            raise primary_error from None


def save_cache(word, status, payload, now):
    """Insert or update a cache entry atomically."""

    ttl = (
        SUCCESS_TTL
        if status == "found"
        else NOT_FOUND_TTL
    )

    values = {
        "word": word,
        "status": status,
        "payload_json": (
            json.dumps(payload, ensure_ascii=True)
            if payload is not None
            else None
        ),
        "fetched_at": now,
        "expires_at": now + ttl
    }

    dialect = db.engine.dialect.name

    if dialect == "sqlite":

        statement = sqlite_insert(
            DictionaryCache.__table__
        ).values(**values)

    elif dialect == "postgresql":

        statement = postgresql_insert(
            DictionaryCache.__table__
        ).values(**values)

    else:
        raise RuntimeError(
            "Unsupported dictionary cache database."
        )

    statement = statement.on_conflict_do_update(
        index_elements=["word"],
        set_={
            "status": statement.excluded.status,
            "payload_json": statement.excluded.payload_json,
            "fetched_at": statement.excluded.fetched_at,
            "expires_at": statement.excluded.expires_at
        },
        where=(
            DictionaryCache.fetched_at
            <= statement.excluded.fetched_at
        )
    )

    try:
        db.session.execute(statement)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise


def read_cached_payload(entry):
    """Read a previously normalized successful response."""

    if (
        entry is None
        or entry.status != "found"
        or not entry.payload_json
    ):
        return None

    try:
        payload = json.loads(entry.payload_json)

    except (TypeError, ValueError):
        return None

    if not isinstance(payload, dict):
        return None

    if set(payload) != {
        "word",
        "phonetic",
        "definitions",
        "source"
    }:
        return None

    if payload["word"] != entry.word:
        return None

    if (
        not isinstance(payload["definitions"], list)
        or not 1 <= len(payload["definitions"]) <= 3
    ):
        return None

    return payload


def word_not_found():
    """Create a controlled not-found response."""

    return ApiError(
        "No definition was found for this word.",
        "dictionary_word_not_found",
        404
    )


def build_response(payload, cached, stale):
    """Return the required REST response fields."""

    return {
        "word": payload["word"],
        "phonetic": payload["phonetic"],
        "definitions": payload["definitions"],
        "cached": cached,
        "stale": stale,
        "source": payload["source"]
    }


def lookup_word(word, now=None):
    """Retrieve a definition using the database cache."""

    word = normalize_word(word)

    now = (
        datetime.now(timezone.utc)
        if now is None
        else utc_datetime(now)
    )

    entry = db.session.get(
        DictionaryCache,
        word
    )

    cached_payload = read_cached_payload(entry)

    if entry is not None:

        fresh = (
            utc_datetime(entry.expires_at) > now
        )

        if fresh:

            if entry.status == "not_found":
                raise word_not_found()

            if cached_payload is not None:

                return build_response(
                    cached_payload,
                    cached=True,
                    stale=False
                )

    try:
        payload = fetch_provider(word)

    except DictionaryServiceError as error:

        if (
            error.allow_stale
            and cached_payload is not None
        ):
            return build_response(
                cached_payload,
                cached=True,
                stale=True
            )

        raise

    if payload is None:

        save_cache(
            word,
            "not_found",
            None,
            now
        )

        raise word_not_found()

    save_cache(
        word,
        "found",
        payload,
        now
    )

    return build_response(
        payload,
        cached=False,
        stale=False
    )
