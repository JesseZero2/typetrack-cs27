
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Dictionary REST API
# Date: December 8, 2026

from threading import Lock
from time import monotonic

from flask import (
    Blueprint,
    current_app,
    jsonify,
    request
)

from flask_login import (
    current_user,
    login_required
)

from exceptions import ApiError

from services.authorization import require_role

from services.dictionary_service import (
    lookup_word
)


dictionary_api = Blueprint(
    "dictionary_api",
    __name__,
    url_prefix="/api"
)


rate_lock = Lock()


def enforce_lookup_rate_limit(user):
    """Apply bounded, per-worker account and IP limits."""

    now = monotonic()

    window = 60

    account_limit = current_app.config.get(
        "DICTIONARY_ACCOUNT_LIMIT",
        30
    )

    ip_limit = current_app.config.get(
        "DICTIONARY_IP_LIMIT",
        120
    )

    account_key = ("account", user.id)

    ip_key = (
        "ip",
        request.remote_addr or "unknown"
    )

    with rate_lock:

        state = current_app.extensions.setdefault(
            "dictionary_rate_limit",
            {}
        )

        expired = [
            key
            for key, value in state.items()
            if now - value[0] >= window
        ]

        for key in expired:
            del state[key]

        keys = [
            (account_key, account_limit),
            (ip_key, ip_limit)
        ]

        for key, limit in keys:

            if key in state:

                if state[key][1] >= limit:

                    raise ApiError(
                        "Too many dictionary lookups. "
                        "Please try again later.",
                        "rate_limit_exceeded",
                        429
                    )

        new_keys = sum(
            key not in state
            for key, limit in keys
        )

        if len(state) + new_keys > 10000:

            raise ApiError(
                "Dictionary lookup limit reached.",
                "rate_limit_exceeded",
                429
            )

        for key, limit in keys:

            started_at, count = state.get(
                key,
                (now, 0)
            )

            state[key] = (
                started_at,
                count + 1
            )


@dictionary_api.after_request
def prevent_caching(response):
    """Prevent browser caching of authenticated responses."""

    response.headers["Cache-Control"] = "no-store"

    return response


@dictionary_api.get("/dictionary/<word>")
@login_required
def dictionary_lookup(word):
    """Return a normalized dictionary definition."""

    require_role(
        current_user,
        "student",
        "instructor"
    )

    enforce_lookup_rate_limit(current_user)

    result = lookup_word(word)

    return jsonify(result), 200
