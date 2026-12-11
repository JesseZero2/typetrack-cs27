# TypeTrack deployment and PostgreSQL handoff — Batch 6

Codex, for Jesse · December 12, 2026. These are reviewed recommendations,
**not actions performed on Render**. No production engine, branch, commit,
account, data or persistence has been verified. No resources were created.

## Recommended Render settings

| Setting | Recommended value / action |
|---|---|
| Service type | Existing Python web service; do not create paid resources |
| Repository | JesseZero2/typetrack-cs27 |
| Deployment branch | Confirm the actual connected branch privately; after review, deploy the approved integrated commit, not an assumed frontend branch |
| Build command | `python -m pip install -r requirements.txt` |
| Start command | `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 60 'app:create_app()'` |
| Health path | `/api/health` |
| Python | Verify provider support for local Python **3.13.15**, then pin that supported version using Render's `PYTHON_VERSION`; do not rely on its changing default |
| Pre-deploy migration | Separately authorized `python -m flask --app app:create_app db upgrade`; never automatic reseeding in build/start |

This repository exports `create_app()`, not a module-level `app` on import.
`python app.py` is for local development, not the production start command.
One threaded worker limits chart memory and keeps current process-local auth
throttling coherent; it is an initial configuration, not a measured load claim.
Matplotlib serializes rendering internally. Multiworker/proxy/rate-limit behavior
requires further review before increasing concurrency. No ProxyFix or forwarded
header trust is enabled blindly. HTTPS must remain in place for Secure cookies.

Render's [Flask guide](https://render.com/docs/deploy-flask) documents requirements
installation and Gunicorn; [web services](https://render.com/docs/web-services)
require binding `0.0.0.0` on the supplied port. These settings adapt those guides
to this repository's actual application factory.

### Private environment (matches .env.example)

| Application key | Production requirement |
|---|---|
| `APP_ENV` | `production` |
| `SECRET_KEY` | Private, stable random session-signing secret; never print/commit |
| `DATABASE_URL` | Privately supplied URL for the explicitly identified PostgreSQL DB; never paste into evidence |
| `DEMO_PASSWORD` | Private 12–128 character sample-account password, used only for authorized new accounts |
| `DICTIONARY_API_BASE_URL` | `https://api.dictionaryapi.dev/api/v2/entries/en` |

`PORT` and `PYTHON_VERSION` are platform settings, not extra application keys.
Production fails closed without PostgreSQL; it never silently falls back to
SQLite. `postgres://`, `postgresql://` and `postgresql+psycopg://` normalize to
the installed psycopg 3 dialect, retaining query options and encoded passwords.
Missing host/database, invalid ports, unsupported drivers and SQLite production
URLs are rejected without reflecting URL values in configuration errors.
Production cookies are Secure, HttpOnly and SameSite=Lax. CSRF is still enabled.

### Filesystem, dependencies and readiness limits

Render's [deployment guide](https://render.com/docs/deploys) explains its default
ephemeral filesystem. SQLite on that filesystem can lose changes on redeploy or
restart. No persistent disk or separate DB service has been confirmed here.
Jake reported only SECRET_KEY and DEMO_PASSWORD; missing APP_ENV/DATABASE_URL
would select development/SQLite. This is a risk to verify, not an observed fact
about the running service. Do not transfer local records automatically.

All declared versions remain pinned. Gunicorn 27.0.1 and psycopg[binary] 3.3.10
are installed locally. MiniRacer 0.14.1 is Python test infrastructure, not a web
feature: a `py3-none-manylinux_2_27_x86_64` wheel was downloaded successfully to a
temporary directory and discarded. It was not installed or executed on Linux.
An older manylinux_2_17-only probe did not match; this was a tag mismatch, not
proof that Linux wheels are absent. A clean Linux installation, native library
loading, Gunicorn runtime and memory limits still require actual verification.
Do not change versions blindly or regenerate requirements from pip freeze.

The official [Python-version guide](https://render.com/docs/python-version) and
[free-service limits](https://render.com/docs/free) should be checked before
deployment. Sleeping, restart behavior and account-specific limits were not
measured in this project. No production-ready claim is made.

## PostgreSQL verification: explicitly disposable DB only

Local findings: no psql/pg_ctl/postgres executables or PostgreSQL service were
found; Docker CLI exists but its service is stopped and daemon pipe unavailable.
No server was started, system tool installed or cloud resource created.

`tests/postgres_runtime.py` is deliberately outside `test*.py` discovery. It
requires a **separate** TYPETRACK_TEST_POSTGRES_URL, purpose acknowledgement and
matching `typetrack_test_` database name. It refuses nonempty user schemas before
any migration. It never drops/deletes/resets a database. This suite is prepared,
not PostgreSQL-runtime-verified in Batch 6. Only its configuration guards were
executed in the ordinary regression.

After an owner has explicitly designated a NEW empty database on an existing
authorized PostgreSQL server, use a separate PowerShell process:

```powershell
$env:PYTHON_DOTENV_DISABLED='1'
$testUrlSecure = Read-Host 'Private URL of the designated empty test database' -AsSecureString
$env:TYPETRACK_TEST_POSTGRES_URL = [System.Net.NetworkCredential]::new('', $testUrlSecure).Password
$env:TYPETRACK_TEST_POSTGRES_DISPOSABLE='YES'
$env:TYPETRACK_TEST_DATABASE_NAME='typetrack_test_batch6'
.\.venv\Scripts\python.exe -B -m unittest tests.postgres_runtime -v
Remove-Item Env:TYPETRACK_TEST_POSTGRES_URL
```

The supplied URL's DB name must equal the acknowledgement. Never substitute a
production URL. The test DB must be empty at first run and will retain fixture
records afterward; a second run refuses it. Its owner handles disposal separately.
The suite covers migrations, repeated fictional foundation/historical fixtures,
registration/login/CSRF, classrooms/membership, passage CRUD, a real ranked
pipeline submission, Numeric/UTC behavior, duplicate submission, progress/charts,
statistics/history/leaderboard/CSV, PostgreSQL dictionary upsert and uniqueness
rollback. Provider requests are mocked. Capture/sanitize results separately from
SQLite evidence; do not claim all scenarios passed until they actually run.

## Authorized production setup and sample-data procedure

1. Jesse/Jake privately identify DB owner, engine, service, connected branch and
   deployed commit. Record only sanitized engine/version/commit/count evidence.
   Back up any existing data. Obtain separate authorization before migrations
   or seeding. Do not run these steps against an uncertain or existing populated DB.
2. First establish PostgreSQL compatibility with the disposable suite above and
   test a clean Linux dependency installation. Verify the approved commit locally.
3. For the explicitly authorized NEW/empty production schema, configure private
   production variables, then run once in a controlled maintenance process:

   ```text
   python -m flask --app app:create_app db upgrade
   python -m scripts.seed
   python -m scripts.verify_seed
   ```

   Foundation seeding creates 20 fictional users per role, 20 classes, 60
   memberships and 30 passages (including three protected benchmarks). It uses
   hashes and the configured private DEMO_PASSWORD; it does not replace existing
   account passwords. Conflicting identities stop rather than overwrite data.
4. `scripts.seed_history` and the pipeline CLI deliberately remain development/
   local-SQLite-only. **Do not bypass their protections on production.** Foundation
   seed alone does not create attempts/errors/pipeline logs. After authorization,
   create at least 20 demo completions through the actual student workflow/API,
   including at least one incorrect keystroke per completion so error analysis has
   at least 20 grouped rows. Include comparable ranked and practice examples. Each
   successful completion produces a real run and six stage logs. Verify counts
   and eligibility from actual stored results, not invented inserts. Reusing the
   full 120 historical fixture set on production would need a separately reviewed
   PostgreSQL provisioning command; none was added or executed here.
5. Verify 20 accounts per role and 20 rows per main domain table in the **live**
   DB. Users, classes, memberships, texts, attempts and character errors are core
   domain tables; pipeline tables are operational evidence. Dictionary cache is
   supporting, expiring external-service state, not a domain/configuration record
   to duplicate artificially. The three benchmark passages are a protected subset
   of practice_texts, not 20 required copies of each benchmark. Confirm this
   classification with the instructor; production counts remain unverified.
6. Review/update the selected branch and commands only after approval. A push to
   the connected branch may auto-deploy; do not push merely to test integration.
   After the separately approved deployment, execute the consolidated manual
   checklist in batch6-verification.md, check HTTPS/CSRF/roles and restart
   persistence, and verify the live URL/About/sign-up-sheet entries. A 200 health
   response proves SELECT 1 connectivity, not migrations, sample counts or the
   complete workflow. Keep baseline code out of deployed static/template paths.
