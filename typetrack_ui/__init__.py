
"""TypeTrack - Frontend Flask Blueprint."""

from pathlib import Path
from flask import Blueprint, render_template, current_app, send_file
from services.comparison_service import get_comparison_evidence

# Absolute frontend directory
BASE_DIR = Path(__file__).resolve().parent

TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

ui = Blueprint(
    "typetrack_ui",
    __name__,
    template_folder=str(TEMPLATE_DIR),
    static_folder=str(STATIC_DIR),
    static_url_path="/typetrack-assets"
)

PAGES = [
    ("/", "home", "Home", "public"),
    ("/login", "login", "Sign in", "public"),
    ("/register", "register", "Register", "public"),
    ("/student/dashboard", "student", "Overview", "student"),
    ("/practice", "practice", "Training setup", "student"),
    ("/typing-test/<attempt_id>", "typing", "Training arena", "student"),
    ("/results/<attempt_id>", "results", "Mission results", "student"),
    ("/progress", "progress", "Performance", "student"),
    ("/leaderboard", "leaderboard", "Rankings", "student"),
    ("/instructor/dashboard", "instructor", "Command center", "instructor"),
    ("/instructor/classes", "classes", "Class management", "instructor"),
    ("/instructor/practice-texts", "passages", "Training library", "instructor"),
    ("/pipeline", "pipeline", "System diagnostics", "authenticated"),
    ("/architecture", "architecture", "Architecture", "public"),
    ("/compare", "compare", "AI comparison", "public"),
]


def register_ui(app, *, replace_root=False):
    """Register frontend pages in the existing Flask app."""

    if "typetrack_ui" in app.blueprints:
        raise RuntimeError("TypeTrack UI already registered")

    # Verify that frontend files exist
    home_template = TEMPLATE_DIR / "tt" / "home.html"

    if not home_template.is_file():
        raise FileNotFoundError(
            f"Missing frontend template: {home_template}"
        )

    existing = {
        (r.rule, m): r.endpoint
        for r in app.url_map.iter_rules()
        for m in r.methods
    }

    conflicts = [
        (path, existing[(path, "GET")])
        for path, _, _, _ in PAGES
        if (path, "GET") in existing
    ]

    for path, endpoint in conflicts:
        if path != "/" or not replace_root:
            raise RuntimeError(
                f"Existing GET {path} ({endpoint}); "
                "resolve route conflict before registering UI"
            )

    if conflicts:
        endpoint = conflicts[0][1]

        if any(
            r.endpoint == endpoint and r.rule != "/"
            for r in app.url_map.iter_rules()
        ):
            raise RuntimeError(
                "Root endpoint also serves other paths."
            )

        app.view_functions[endpoint] = lambda: render_template(
            "tt/home.html",
            page="home",
            title="Home",
            role="public",
            attempt_id="",
            preview=False
        )

    app.register_blueprint(ui)

    print(f"[TypeTrack UI] Templates: {TEMPLATE_DIR}")
    print(f"[TypeTrack UI] Static files: {STATIC_DIR}")
    print("[TypeTrack UI] Frontend registered successfully.")


def _view(page, title, role):

    def view(attempt_id=""):
        # Codex, for Jesse: one standalone source for live/repository architecture.
        if page == "architecture":
            return send_file(BASE_DIR.parent / "docs" / "architecture.html")
        return render_template(
            f"tt/{page}.html",
            page=page,
            title=title,
            role=role,
            attempt_id=attempt_id,
            comparison=get_comparison_evidence() if page == "compare" else None,
            preview=current_app.config.get(
                "TYPETRACK_UI_PREVIEW", False
            )
        )

    return view


for path, page, title, role in PAGES:
    ui.add_url_rule(
        path,
        endpoint=page,
        view_func=_view(page, title, role)
    )
