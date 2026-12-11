cd C:\typetrack-cs27

if (Test-Path AGENTS.md) {
    Write-Host "AGENTS.md already exists. Review it first."
} else {
@'
# AGENTS.md — TypeTrack CS-27

## Project overview

TypeTrack is a typing speed and accuracy trainer developed
for the ELEC 4 Python Case Study Project.

Instructor: Carl Gustaf Patrik B. Ferrer.

The application supports students and instructors,
typing practice, ranked assessments, classroom management,
performance analytics, and data processing pipelines.

## Primary academic reference

When available, consult the official instructor PDF:

C:\typetrack-reference\ELEC4 Python Case Study Project_ Requirements and Guides (SY 2026-2027).pdf

This local reference may not exist on other computers.
Report unavailable references. Never invent requirements.

## Technical stack

- Python and Flask
- SQLAlchemy and Alembic migrations
- SQLite for local development
- PostgreSQL for production
- Jinja2, HTML, CSS and JavaScript frontend
- Python unittest for automated testing
- Matplotlib for server-generated charts, when implemented
- Free Dictionary API
- Gunicorn and Render deployment

## Architecture

- models/: Database models and constraints
- routes/: Flask REST API endpoints
- services/: Business logic and authorization
- pipeline/: Six-stage processing pipeline
- scripts/: Seeding and maintenance commands
- tests/: Automated Python tests
- typetrack_ui/: Frontend templates and assets
- docs/: Technical documentation and evidence

Preserve separation of responsibilities.
Reuse existing services before creating new ones.

## Development rules

- Inspect relevant existing code before editing.
- Make focused, maintainable changes.
- Preserve working features and member contributions.
- Follow existing naming and formatting conventions.
- Use meaningful variable and function names.
- Write understandable Python code.
- Include accurate developer and activity headers.
- Never falsely attribute code to another contributor.
- Keep business logic and data processing in Python.
- Use JavaScript for browser interaction.
- Avoid unnecessary dependencies and schema changes.
- Do not use hardcoded or fabricated analytics results.

## Security

- Never expose or commit secrets.
- Never print private .env values.
- Preserve password hashing and CSRF protection.
- Reuse existing authorization helpers.
- Enforce student privacy and instructor ownership.
- Validate all request parameters.
- Preserve consistent ApiError responses.
- Prevent cross-user and cross-class data disclosure.
- Protect CSV exports against formula injection.
- Use no-store caching for private data.

## Typing and pipeline invariants

Preserve the six-stage processing pipeline:

Acquire -> Validate -> Clean -> Process -> Store -> Serve

- Official scores must be calculated by the backend.
- Never trust client-submitted scores.
- Preserve immutable attempt snapshots.
- Preserve existing scoring and rank eligibility rules.
- Do not combine incompatible benchmark revisions.
- Maintain meaningful stage logs and failure handling.

## Database safety

- Never reset or delete an existing database.
- Never run migrations or seeding without approval.
- Use isolated databases for automated testing.
- Preserve local and production sample records.
- Keep SQLite and PostgreSQL compatibility.
- Do not claim PostgreSQL verification without tests.
- Do not bypass offline maintenance protections.
- Never connect to production for ordinary development.

## Testing workflow

Use the existing virtual environment.

Focused tests:

    python -m unittest tests.test_module -v

Full regression suite:

    python -m unittest discover -s tests -v

Dependency verification:

    python -m pip check

Route inventory:

    python -m flask --app app:create_app routes

Git validation:

    git status --short
    git diff --check

Run focused tests after each implementation batch.
Run the full suite at major integration checkpoints.

Cover normal, invalid, boundary, authentication,
authorization, and data isolation scenarios.

Report actual results and unresolved failures.
Never fabricate test results or screenshots.

## Academic compliance

Verify the official instructor requirements, including:

- Required Python syllabus concepts
- Working REST API
- External API integration
- Six-stage processing pipeline
- Sample records and demo accounts
- Pipeline diagrams and visualization
- System architecture page
- docs/architecture.html
- Genuine AI Slop comparison evidence
- Responsive frontend
- Automated testing
- Complete README documentation
- GitHub contribution history
- Working deployed system

Do not mark requirements complete without evidence.
Never fabricate an AI Slop baseline or development history.

## Git and deployment

Check the current branch and working tree before editing.

- Preserve existing branches and commit history.
- Do not switch branches without approval.
- Do not commit, push, merge or deploy without approval.
- Never force-push.
- Never overwrite another member's work unnecessarily.
- Exclude secrets, virtual environments and local databases.
- Review diffs before proposing commits.
- Recommend meaningful commit messages.

Render configuration and production database details
must be verified before deployment changes.

## Completion report

After each implementation task, report:

1. Files created or modified.
2. Features implemented.
3. Important technical decisions.
4. Security and validation behavior.
5. Tests executed and actual results.
6. Git diff summary.
7. Remaining bugs, limitations and blockers.
8. Suggested Git commit message.

Do not repeat comprehensive repository audits unless needed.
Prioritize the user's current approved implementation scope.
'@ | Set-Content -Path AGENTS.md -Encoding utf8
}
