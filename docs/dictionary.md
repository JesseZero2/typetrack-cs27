
# TypeTrack CS-27 - Dictionary API

## Project Information

- Course: ELEC 4 - Python Programming
- Instructor: Carl Gustaf Patrik B. Ferrer
- Developer: John Nicole Adolfo
- Responsibility: Member 2
- Branch: feature/typing-pipeline
- Date: December 8, 2026
- Hotfix: Codex, December 12, 2026; exact-word Datamuse outage fallback.

## 1. Overview

TypeTrack integrates the Free Dictionary API to provide
English word definitions and phonetic information.

Dictionary lookup is independent of the six-stage typing
pipeline. External provider failures do not prevent typing
attempt initialization, scoring, or result retrieval.

## 2. External API

Provider: Free Dictionary API

Documentation:
https://dictionaryapi.dev/

Provider endpoint:

    https://api.dictionaryapi.dev/api/v2/entries/en/{word}

HTTP client: Python requests 2.34.2

Connection timeout: 5 seconds per provider

Read timeout: 10 seconds per provider

Primary provider remains Free Dictionary API. For upstream HTTP 401/403,
429, 5xx, connection failures or timeouts only, a single request is made to
the [Datamuse API](https://www.datamuse.com/api/):

    https://api.datamuse.com/words?sp={word}&md=d&max=1

No retries, proxies, access-control workarounds or redirects are used.
Primary 404, malformed JSON, invalid schemas and configuration errors do not
trigger fallback. A fallback failure retains the original controlled 503 and
stale-cache policy; no fallback failure is negative-cached.

Terms checked December 12, 2026: Datamuse permits up to 100,000 requests/day
without a key until February 1, 2027, may rate-limit excess traffic, and asks
public apps to acknowledge it in documentation. For customer-facing use or
higher traffic, its usage page asks the operator to contact Datamuse with an
application description and traffic estimate. This documentation acknowledges
Datamuse; no provider contact or approval is claimed. Operators must keep total
traffic across workers/instances within the provider allowance; local account/IP
limits are not a global provider quota.

From February 1, 2027 Datamuse states keys will be required (100,000 requests/day
per key). This hotfix uses the currently documented keyless endpoint. Obtain a
key and confirm the provider's authentication format before that date; key
integration is pending rather than guessing an undocumented parameter.

Live local verification returned HTTP 200 for `cat`, with a JSON list containing
`word` and `defs` strings formatted as `part-of-speech<TAB>definition`.
Only exact `word` matches are accepted. Entries referencing a different
`defHeadword`, unrelated suggestions, missing definitions and malformed records
are rejected. Definitions are adapted to the existing bounded recursive
normalizer, preserving order, deduplication, three-definition and length limits.
Phonetic is null when unavailable. No definitions are generated or invented.

## 3. Architecture

```mermaid
flowchart TD
    A[Authenticated user] --> B[Validate and normalize word]
    B --> C{Fresh cache available?}
    C -->|Yes| D[Return cached response]
    C -->|No| E[Free Dictionary API]
    E -->|200| F[Normalize and cache result]
    E -->|404| G[Cache not-found response]
    E -->|Access failure or outage| M[Datamuse exact-word lookup]
    M -->|Valid exact definition| F
    M -->|Failure| H{Original failure permits stale cache?}
    H -->|Yes| I[Return stale result]
    H -->|No| J[Return HTTP 503]
    F --> K[Return definitions]
    G --> L[Return HTTP 404]
```

## 4. Implementation Files

| File | Responsibility |
|---|---|
| services/dictionary_service.py | Provider integration and caching |
| routes/dictionary.py | Authentication, rate limiting and REST endpoint |
| models/dictionary_cache.py | Persistent cache model |
| tests/test_external_api.py | Automated dictionary tests |
| requirements.txt | HTTP client dependencies |
| app.py | Dictionary Blueprint registration |

The existing DictionaryCache model is reused.
No additional database migration is required.

## 5. REST API Contract

Endpoint:

    GET /api/dictionary/{word}

Example:

    GET /api/dictionary/hello

Authenticated students and instructors may access
this endpoint.

Input requirements:

- ASCII letters only.
- Minimum length of one character.
- Maximum length of 64 characters.
- Word keys are normalized to lowercase.

Successful responses contain:

| Field | Description |
|---|---|
| word | Normalized English word |
| phonetic | Pronunciation, when available |
| definitions | Up to three definitions |
| cached | Indicates a cached response |
| stale | Indicates an expired successful fallback |
| source | Provider attribution and available license information |

Each definition includes part_of_speech and definition.

## 6. Database Cache

Database table: dictionary_cache

| Column | Purpose |
|---|---|
| word | Normalized primary key |
| payload_json | Normalized provider response |
| status | found or not_found |
| fetched_at | UTC retrieval timestamp |
| expires_at | UTC expiration timestamp |

Cache policies:

- Successful responses: 24 hours.
- Not-found responses: 1 hour.
- Temporary provider failures are not cached.
- Malformed provider responses are not cached.
- Expired successful responses can be used as fallback
  during temporary provider failures.

Atomic database upserts prevent duplicate cache keys.

SQLite and PostgreSQL upsert implementations are supported
by the service. PostgreSQL behavior remains subject to
integration testing.

## 7. Error Handling

| HTTP status | Description |
|---|---|
| 200 | Successful lookup or successful cache fallback |
| 400 | Invalid word |
| 401 | Unauthenticated request |
| 403 | Unauthorized role |
| 404 | Word not found |
| 429 | Local lookup rate limit exceeded |
| 503 | Dictionary service unavailable |

Provider timeouts, HTTP 429 and HTTP 5xx responses
can use an existing stale successful cache entry.

An expired not-found entry cannot be used as a successful
fallback.

## 8. Security

- Authenticated access is required.
- User input is validated before provider requests.
- The external provider URL is fixed.
- HTTP redirects are not followed.
- Raw provider errors are not exposed to users.
- Browser caching of authenticated responses is disabled.
- Provider definitions must be rendered as text by the
  frontend, not inserted as executable HTML.

Local rate-limiting policy:

- 30 requests per account per minute.
- 120 requests per IP address per minute.

These numerical limits are implementation decisions.
The limiter is process-local rather than distributed.

## 9. Provider Attribution

Dictionary content is supplied through the Free Dictionary
API. Available source URLs and license information are
preserved in the normalized response.

On successful fallback, `source` identifies Datamuse API and its documented
definition sources, Wiktionary and WordNet, with source links. Datamuse does not
return a per-definition license in the inspected response; no specific license
or individual source is inferred. The existing frontend renders the actual
returned attribution as text, including on cache hits. The cache stores it with
the definition; no schema or UI design change is needed.

The frontend must display the returned source attribution.

The inspected provider response for "hello" identified
Wiktionary as its source and CC BY-SA 3.0 as its license.

## 10. Automated Testing

Dictionary-specific tests:

```powershell
python -m unittest tests.test_external_api -v
```

Verified result:

    Ran 21 tests in 15.289s
    OK

Targeted Member 2 regression suite:

```powershell
python -m unittest tests.test_process tests.test_clean tests.test_validate tests.test_attempt_api tests.test_store tests.test_serve tests.test_lifecycle tests.test_pipeline tests.test_pipeline_cli tests.test_pipeline_recovery tests.test_external_api -v
```

Verified result:

    Ran 131 tests in 82.031s
    OK

Automated provider requests are mocked to ensure
repeatable tests without requiring internet access.

Live provider verification is performed separately.

Hotfix verification uses only dictionary and recursion tests:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_external_api tests.test_batch5_dictionary -v
```

Actual Render connectivity remains pending until tested after deployment.
Local HTTP 200 verification and mocked tests do not establish Render access.

## 11. Screenshot Evidence

### Automated dictionary tests

![Dictionary API tests](screenshots/m2_12_dictionary_api_tests.png)

### Live dictionary lookup

![Live dictionary lookup](screenshots/m2_13_dictionary_live_lookup.png)

### Persistent database cache

![Dictionary cache verification](screenshots/m2_14_dictionary_cache_verification.png)

## 12. Frontend Integration

The frontend should request the authenticated dictionary
endpoint and display:

- Normalized word.
- Available phonetic information.
- Parts of speech and definitions.
- Provider attribution.
- Cache status, when useful.
- A warning when a stale definition is returned.
- Friendly messages for invalid input, unknown words,
  rate limits and temporary provider failures.

Dictionary lookup must remain independent from the
typing submission workflow.

## 13. Remaining Integration Tasks

- Live frontend integration.
- PostgreSQL cache verification.
- Hosted application verification.
- Provider terms and attribution review.
- Shared README synchronization.
- Full project acceptance testing.
