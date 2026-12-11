# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Private in-memory student performance charts

from io import BytesIO
from threading import Lock

import matplotlib

matplotlib.use("Agg")

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from exceptions import ApiError
from extensions import db
from models import TypingAttempt
from services.analytics_service import student_attempt_conditions
from services.attempt_service import utc_string


MAX_CHART_POINTS = 1000
RENDER_LOCK = Lock()
CHARTS = {
    "wpm": (TypingAttempt.wpm, "Typing speed", "Speed (words per minute)"),
    "accuracy": (TypingAttempt.accuracy, "Typing accuracy", "Accuracy (%)"),
    "errors": (TypingAttempt.incorrect_chars, "Typing errors",
               "Incorrect keystrokes (count)")
}


def get_chart_series(user, kind, **filters):
    """Return at most the latest 1000 matching attempts, chronologically."""

    conditions = student_attempt_conditions(user, **filters)
    if kind not in CHARTS:
        raise ApiError("Chart not found.", "chart_not_found", 404)

    column = CHARTS[kind][0]
    records = db.session.execute(
        db.select(TypingAttempt.completed_at, column)
        .where(*conditions)
        .order_by(TypingAttempt.completed_at.desc(), TypingAttempt.id.desc())
        .limit(MAX_CHART_POINTS)
    ).all()

    return [
        (utc_string(row.completed_at), float(row[1]))
        for row in reversed(records)
    ]


def render_chart(kind, series):
    """Render an isolated Agg figure; serialize Matplotlib's shared internals."""

    if kind not in CHARTS:
        raise ApiError("Chart not found.", "chart_not_found", 404)

    _, title, ylabel = CHARTS[kind]
    with RENDER_LOCK:
        figure = Figure(figsize=(8, 4), dpi=100, layout="constrained")
        try:
            canvas = FigureCanvasAgg(figure)
            axis = figure.subplots()
            axis.set_title(f"{title} - latest {MAX_CHART_POINTS} matching attempts")
            axis.set_xlabel("Completion time (UTC), chronological attempts")
            axis.set_ylabel(ylabel)
            axis.grid(True, alpha=0.25)
            if series:
                axis.plot(range(len(series)), [v for _, v in series],
                          marker="." if len(series) <= 100 else None)
                ticks = sorted({
                    round(i * (len(series) - 1) / 4) for i in range(5)
                })
                axis.set_xticks(ticks, [
                    series[i][0][:19].replace("T", "\n") for i in ticks
                ], fontsize=8)
            else:
                axis.text(0.5, 0.5, "No completed attempts match these filters.",
                          ha="center", va="center", transform=axis.transAxes)
                axis.set_xticks([])
            if kind == "accuracy":
                axis.set_ylim(0, 100)
            else:
                axis.set_ylim(bottom=0)
            with BytesIO() as output:
                canvas.print_png(output, metadata={"Software": "TypeTrack"})
                return output.getvalue()
        finally:
            figure.clear()


def get_student_chart(user, kind, **filters):
    return render_chart(kind, get_chart_series(user, kind, **filters))
