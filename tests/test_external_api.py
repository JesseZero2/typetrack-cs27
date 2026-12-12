
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - External Dictionary API Tests
# Date: December 8, 2026
# Developer: Codex; activity: live Dictionary diagnostic regression coverage.
# Developer: Codex; activity: exact-word fallback and provider isolation coverage.

import unittest
import requests

from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from app import create_app
from extensions import db

from models import User, DictionaryCache

from services.dictionary_service import (
    normalize_word,
    utc_datetime,
    SUCCESS_TTL,
    NOT_FOUND_TTL,
    PROVIDER_URL,
    fetch_provider,
    DATAMUSE_URL,
    normalize_datamuse_payload,
    DictionaryServiceError
)

from exceptions import ApiError


def provider_payload():
    """Controlled provider response for offline tests."""

    return [
        {
            "word": "hello",

            "phonetics": [
                {"audio": ""},
                {"text": "/hello/"}
            ],

            "meanings": [
                {
                    "partOfSpeech": "noun",
                    "definitions": [
                        {"definition": "A greeting."},
                        {"definition": "A salutation."}
                    ]
                },
                {
                    "partOfSpeech": "verb",
                    "definitions": [
                        {"definition": "To greet."},
                        {"definition": "Extra definition."}
                    ]
                }
            ],

            "license": {
                "name": "CC BY-SA 3.0",
                "url": (
                    "https://creativecommons.org/"
                    "licenses/by-sa/3.0"
                )
            },

            "sourceUrls": [
                "https://en.wiktionary.org/wiki/hello"
            ]
        }
    ]


class TestExternalDictionaryAPI(unittest.TestCase):
    """Test dictionary access, caching and provider failures."""

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True,
            "DICTIONARY_API_BASE_URL": PROVIDER_URL
        })

        self.client = self.app.test_client()

        self.password = "TestPassword123!"

        with self.app.app_context():

            db.create_all()

            for role in ("student", "instructor"):

                user = User(
                    full_name=f"Test {role}",
                    email=f"{role}@example.com",
                    role=role
                )

                user.set_password(self.password)

                db.session.add(user)

            db.session.commit()

        # All provider calls are mocked.
        self.patcher = patch(
            "services.dictionary_service.requests.get"
        )

        self.mock_get = self.patcher.start()

        self.addCleanup(self.patcher.stop)

        self.mock_provider()

    def tearDown(self):

        with self.app.app_context():

            db.session.remove()

            db.drop_all()

            db.engine.dispose()

    def mock_provider(self, status=200, payload=None):

        response = Mock()

        response.status_code = status

        response.json.return_value = (
            provider_payload()
            if payload is None
            else payload
        )

        self.mock_get.side_effect = None

        self.mock_get.return_value = response

        return response

    def login(self, role="student"):

        csrf_response = self.client.get(
            "/api/auth/csrf"
        )

        self.assertEqual(
            csrf_response.status_code,
            200
        )

        token = csrf_response.get_json()[
            "csrf_token"
        ]

        response = self.client.post(
            "/api/auth/login",

            json={
                "email": f"{role}@example.com",
                "password": self.password
            },

            headers={
                "X-CSRFToken": token
            }
        )

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

    def lookup(self, word="hello"):

        return self.client.get(
            f"/api/dictionary/{word}"
        )

    def cache_count(self):

        with self.app.app_context():

            return db.session.scalar(
                db.select(
                    db.func.count(DictionaryCache.word)
                )
            )

    def expire_cache(self, word="hello"):

        with self.app.app_context():

            entry = db.session.get(
                DictionaryCache,
                word
            )

            now = datetime.now(timezone.utc)

            entry.fetched_at = now - timedelta(
                hours=25
            )

            entry.expires_at = now - timedelta(
                hours=1
            )

            db.session.commit()

    def test_successful_lookup(self):

        self.login()

        response = self.lookup()

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertEqual(
            set(result),
            {
                "word",
                "phonetic",
                "definitions",
                "cached",
                "stale",
                "source"
            }
        )

        self.assertEqual(
            result["word"], "hello"
        )

        self.assertEqual(
            result["phonetic"], "/hello/"
        )

        self.assertEqual(
            len(result["definitions"]), 3
        )

        self.assertFalse(result["cached"])
        self.assertFalse(result["stale"])

        self.assertIn(
            "CC BY-SA 3.0",
            result["source"]
        )

        self.assertIn(
            "en.wiktionary.org",
            result["source"]
        )

        self.mock_get.assert_called_once_with(
            PROVIDER_URL + "/hello",
            timeout=(5, 10),
            allow_redirects=False
        )

        self.assertEqual(
            response.headers["Cache-Control"],
            "no-store"
        )

        with self.app.app_context():

            entry = db.session.get(
                DictionaryCache,
                "hello"
            )

            self.assertEqual(
                entry.status, "found"
            )

            self.assertEqual(
                utc_datetime(entry.expires_at)
                - utc_datetime(entry.fetched_at),
                SUCCESS_TTL
            )

    def fallback_response(self, payload=None):
        return Mock(status_code=200, json=Mock(return_value=(
            [{"word": "hello", "defs": ["n\tA greeting.", "v\tTo greet."]}]
            if payload is None else payload
        )))

    def test_access_failure_uses_exact_fallback_and_caches_attribution(self):
        self.login()
        primary = self.mock_provider(status=403)
        primary.raise_for_status.side_effect = requests.HTTPError("private")
        self.mock_get.side_effect = [primary, self.fallback_response()]
        response = self.lookup()
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["definitions"], [
            {"part_of_speech": "noun", "definition": "A greeting."},
            {"part_of_speech": "verb", "definition": "To greet."}
        ])
        self.assertIsNone(result["phonetic"])
        self.assertIn("Datamuse API", result["source"])
        self.assertNotIn("Free Dictionary API", result["source"])
        self.assertFalse(result["cached"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.mock_get.assert_called_with(
            DATAMUSE_URL, params={"sp": "hello", "md": "d", "max": 1},
            timeout=(5, 10), allow_redirects=False
        )
        cached = self.lookup().get_json()
        self.assertTrue(cached["cached"])
        self.assertEqual(cached["source"], result["source"])
        self.assertEqual(self.mock_get.call_count, 2)

    def test_fallback_triggers_only_on_access_or_unavailability(self):
        with self.app.app_context():
            for status in (401, 403, 429, 500, 503, 599):
                with self.subTest(status=status):
                    primary = self.mock_provider(status=status)
                    if status in (401, 403):
                        primary.raise_for_status.side_effect = requests.HTTPError()
                    self.mock_get.side_effect = [primary, self.fallback_response()]
                    self.assertIn("Datamuse", fetch_provider("hello")["source"])
            for error in (requests.Timeout(), requests.ConnectionError()):
                self.mock_get.side_effect = [error, self.fallback_response()]
                self.assertIn("Datamuse", fetch_provider("hello")["source"])
            for status in (404, 400, 302):
                with self.subTest(status=status):
                    self.mock_get.reset_mock()
                    primary = self.mock_provider(status=status)
                    if status == 400:
                        primary.raise_for_status.side_effect = requests.HTTPError()
                    if status == 404:
                        self.assertIsNone(fetch_provider("hello"))
                    else:
                        with self.assertRaises(DictionaryServiceError):
                            fetch_provider("hello")
                    self.assertEqual(self.mock_get.call_count, 1)

    def test_fallback_rejects_suggestions_and_malformed_definitions(self):
        invalid = [None, {}, [], [{"word": "help", "defs": ["n\tUnrelated."]}],
                   [{"word": "hello", "defHeadword": "other", "defs": ["n\tWrong."]}],
                   [{"word": "hello", "defs": "n\tWrong container"}],
                   [{"word": "hello", "defs": [None, {}, "missing separator", "n\t", "bad\tText"]}]]
        for payload in invalid:
            with self.subTest(payload=payload):
                with self.assertRaises(DictionaryServiceError):
                    normalize_datamuse_payload("hello", payload)

    def test_fallback_normalization_limits_and_deduplication(self):
        payload = normalize_datamuse_payload("hello", [{"word": "hello", "defs": [
            "n\t First. ", "n\tFirst.", "v\t" + "x" * 1200,
            "adj\tThird.", "adv\tFourth."
        ]}])
        self.assertEqual(len(payload["definitions"]), 3)
        self.assertEqual(payload["definitions"][0]["definition"], "First.")
        self.assertEqual(len(payload["definitions"][1]["definition"]), 1000)

    def test_failed_fallback_is_not_negative_cached(self):
        self.login()
        for fallback in (self.fallback_response([]), self.fallback_response([
            {"word": "help", "defs": ["n\tUnrelated."]}]),
            Mock(status_code=403), Mock(status_code=429), Mock(status_code=503),
            Mock(status_code=302), Mock(status_code=200, json=Mock(side_effect=ValueError())),
            requests.Timeout()):
            with self.subTest(fallback=fallback):
                primary = self.mock_provider(status=403)
                primary.raise_for_status.side_effect = requests.HTTPError()
                self.mock_get.side_effect = [primary, fallback]
                response = self.lookup()
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.get_json()["code"], "dictionary_unavailable")
                self.assertEqual(self.cache_count(), 0)

    def test_expired_fallback_cache_refreshes_with_primary(self):
        self.login()
        primary = self.mock_provider(status=503)
        self.mock_get.side_effect = [primary, self.fallback_response()]
        self.assertEqual(self.lookup().status_code, 200)
        self.expire_cache()
        self.mock_provider()
        result = self.lookup().get_json()
        self.assertIn("Free Dictionary API", result["source"])
        self.assertFalse(result["cached"])

    def test_cache_hit_normalizes_word(self):

        self.login()

        first = self.lookup("HELLO")

        second = self.lookup("hello")

        self.assertEqual(
            first.status_code, 200
        )

        self.assertEqual(
            second.status_code, 200
        )

        self.assertFalse(
            first.get_json()["cached"]
        )

        self.assertTrue(
            second.get_json()["cached"]
        )

        self.assertFalse(
            second.get_json()["stale"]
        )

        self.assertEqual(
            self.mock_get.call_count, 1
        )

        self.assertEqual(
            self.cache_count(), 1
        )

    def test_unknown_word_cached(self):

        self.login()

        self.mock_provider(status=404)

        first = self.lookup()

        second = self.lookup()

        self.assertEqual(
            first.status_code, 404
        )

        self.assertEqual(
            second.status_code, 404
        )

        self.assertEqual(
            first.get_json()["code"],
            "dictionary_word_not_found"
        )

        self.assertEqual(
            self.mock_get.call_count, 1
        )

        with self.app.app_context():

            entry = db.session.get(
                DictionaryCache,
                "hello"
            )

            self.assertEqual(
                entry.status, "not_found"
            )

            self.assertIsNone(
                entry.payload_json
            )

            self.assertEqual(
                utc_datetime(entry.expires_at)
                - utc_datetime(entry.fetched_at),
                NOT_FOUND_TTL
            )

    def test_expired_success_cache_refreshed(self):

        self.login()

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        self.expire_cache()

        response = self.lookup()

        self.assertEqual(
            response.status_code, 200
        )

        self.assertFalse(
            response.get_json()["cached"]
        )

        self.assertEqual(
            self.mock_get.call_count, 2
        )

        self.assertEqual(
            self.cache_count(), 1
        )

    def test_expired_not_found_cache_refreshed(self):

        self.login()

        self.mock_provider(status=404)

        self.assertEqual(
            self.lookup().status_code,
            404
        )

        self.expire_cache()

        self.mock_provider(status=200)

        response = self.lookup()

        self.assertEqual(
            response.status_code, 200
        )

        with self.app.app_context():

            entry = db.session.get(
                DictionaryCache,
                "hello"
            )

            self.assertEqual(
                entry.status, "found"
            )

    def test_timeout_without_cache(self):

        self.login()

        self.mock_get.side_effect = (
            requests.Timeout()
        )

        response = self.lookup()

        self.assertEqual(
            response.status_code, 503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_timeout_with_stale_success(self):

        self.login()

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        self.expire_cache()

        self.mock_get.side_effect = (
            requests.Timeout()
        )

        response = self.lookup()

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertTrue(result["cached"])
        self.assertTrue(result["stale"])

        self.assertEqual(
            self.cache_count(), 1
        )

    def test_provider_429_without_cache(self):

        self.login()

        self.mock_provider(status=429)

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_provider_500_without_cache(self):

        self.login()

        self.mock_provider(status=500)

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_provider_429_and_500_stale_fallback(self):

        self.login()

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        self.expire_cache()

        for status in (429, 500):

            with self.subTest(status=status):

                self.mock_provider(status=status)

                response = self.lookup()

                self.assertEqual(
                    response.status_code,
                    200
                )

                self.assertTrue(
                    response.get_json()["stale"]
                )

    def test_negative_cache_not_used_as_stale_success(self):

        self.login()

        self.mock_provider(status=404)

        self.assertEqual(
            self.lookup().status_code,
            404
        )

        self.expire_cache()

        self.mock_get.side_effect = (
            requests.Timeout()
        )

        self.assertEqual(
            self.lookup().status_code,
            503
        )

    def test_malformed_json(self):

        self.login()

        response = self.mock_provider()

        response.json.side_effect = ValueError(
            "Invalid JSON"
        )

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_invalid_provider_payload(self):

        self.login()

        self.mock_provider(
            payload={"unexpected": True}
        )

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_invalid_word_rejected(self):

        self.login()

        for word in (
            "hello123",
            "hello-world",
            "a" * 65,
            "hello%20world"
        ):

            with self.subTest(word=word):

                response = self.lookup(word)

                self.assertEqual(
                    response.status_code,
                    400
                )

        self.mock_get.assert_not_called()

    def test_word_length_boundaries(self):

        self.assertEqual(
            normalize_word("A"),
            "a"
        )

        self.assertEqual(
            normalize_word("A" * 64),
            "a" * 64
        )

        for value in ("", "a" * 65, 123):

            with self.subTest(value=value):

                with self.assertRaises(ApiError):

                    normalize_word(value)

    def test_unauthenticated_lookup(self):

        response = self.lookup()

        self.assertEqual(
            response.status_code,
            401
        )

        self.mock_get.assert_not_called()

    def test_instructor_lookup(self):

        self.login("instructor")

        response = self.lookup()

        self.assertEqual(
            response.status_code,
            200
        )

    def test_account_rate_limit(self):

        self.app.config[
            "DICTIONARY_ACCOUNT_LIMIT"
        ] = 2

        self.login()

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        response = self.lookup()

        self.assertEqual(
            response.status_code, 429
        )

        self.assertEqual(
            response.get_json()["code"],
            "rate_limit_exceeded"
        )

        self.assertEqual(
            self.mock_get.call_count, 1
        )

    def test_ip_rate_limit(self):

        self.app.config[
            "DICTIONARY_IP_LIMIT"
        ] = 1

        self.login("student")

        self.assertEqual(
            self.lookup().status_code,
            200
        )

        self.login("instructor")

        self.assertEqual(
            self.lookup().status_code,
            429
        )

    def test_redirect_not_followed(self):

        self.login()

        self.mock_provider(status=302)

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.assertEqual(
            self.cache_count(), 0
        )

    def test_provider_diagnostics_are_sanitized(self):
        sensitive = "private-body https://user:password@example.com secret-token"
        cases = [
            ("timeout", None, requests.Timeout(sensitive)),
            ("connection_failure", None, requests.ConnectionError(sensitive)),
            ("request_failure", None, requests.RequestException(sensitive)),
            ("http_403", 403, None),
            ("rate_limited", 429, None),
            ("upstream_server_error", 503, None),
            ("http_error", 400, None),
            ("unexpected_status", 302, None),
            ("invalid_json", 200, None),
            ("normalization_failure", 200, None),
        ]
        with self.app.app_context():
            for reason, status, error in cases:
                with self.subTest(reason=reason):
                    response = self.mock_provider(status=status or 200)
                    if error is not None:
                        self.mock_get.side_effect = error
                    elif reason == "invalid_json":
                        response.json.side_effect = ValueError(sensitive)
                    elif reason == "normalization_failure":
                        response.json.return_value = {"unexpected": sensitive}
                    elif status in (400, 403):
                        response.raise_for_status.side_effect = requests.HTTPError(sensitive)
                    with self.assertLogs(self.app.logger, level="WARNING") as logs:
                        with self.assertRaises(DictionaryServiceError) as caught:
                            fetch_provider("hello")
                    self.assertEqual(caught.exception.allow_stale,
                                     reason in {"timeout", "connection_failure", "request_failure",
                                                "rate_limited", "upstream_server_error"})
                    output = " ".join(logs.output)
                    self.assertIn("reason=" + reason, output)
                    self.assertIn("elapsed_ms=", output)
                    self.assertNotIn(sensitive, output)
                    self.assertNotIn("hello", output)

    def test_invalid_configuration_is_controlled_and_sanitized(self):
        with self.app.app_context():
            for value in (None, 123, "", "https://user:secret@example.com"):
                with self.subTest(value=value):
                    self.app.config["DICTIONARY_API_BASE_URL"] = value
                    with self.assertLogs(self.app.logger, level="WARNING") as logs:
                        with self.assertRaises(DictionaryServiceError) as caught:
                            fetch_provider("hello")
                    self.assertFalse(caught.exception.allow_stale)
                    self.assertIn("reason=configuration_mismatch", " ".join(logs.output))
                    self.assertNotIn("secret", " ".join(logs.output))
        self.mock_get.assert_not_called()

    def test_untrusted_provider_url_rejected(self):

        self.login()

        self.app.config[
            "DICTIONARY_API_BASE_URL"
        ] = "https://example.com"

        self.assertEqual(
            self.lookup().status_code,
            503
        )

        self.mock_get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
