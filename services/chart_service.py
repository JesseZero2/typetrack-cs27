# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Private in-memory student performance charts

from io import BytesIO
from threading import Lock
from datetime import datetime
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

from exceptions import ApiError
from extensions import db
from models import TypingAttempt
from services.analytics_service import student_attempt_conditions
from services.attempt_service import utc_string


MAX_CHART_POINTS = 1000
DISPLAY_TIME_ZONE = ZoneInfo("Asia/Manila")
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
        figure = Figure(figsize=(8, 4.5), dpi=140, layout="constrained",
                        facecolor="#11151c")
        try:
            canvas = FigureCanvasAgg(figure)
            axis = figure.subplots()
            axis.set_facecolor("#1b2230")
            text_color = "#eff3f8"
            axis.set_title(f"{title}\nLatest {MAX_CHART_POINTS} matching attempts",
                           color=text_color, fontsize=12, pad=14)
            axis.set_xlabel("Attempt order · completion time in PHT (UTC+08:00)",
                            color=text_color, fontsize=10, labelpad=10)
            axis.set_ylabel(ylabel, color=text_color, fontsize=10, labelpad=8)
            axis.tick_params(colors=text_color, labelsize=9)
            for spine in axis.spines.values():
                spine.set_color("#64748b")
            axis.grid(True, color="#64748b", alpha=0.35)
            axis.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=kind == "errors"))
            digits = 1 if kind == "wpm" else 2 if kind == "accuracy" else 0
            axis.yaxis.set_major_formatter(StrMethodFormatter("{x:,." + str(digits) + "f}"))
            if series:
                axis.plot(range(len(series)), [v for _, v in series],
                          marker="." if len(series) <= 100 else None,
                          color="#ff7885", linewidth=1.8, label=ylabel)
                ticks = sorted({
                    round(i * (len(series) - 1) / 4) for i in range(5)
                })
                labels = []
                for i in ticks:
                    instant = datetime.fromisoformat(series[i][0])
                    try:
                        local = instant.astimezone(DISPLAY_TIME_ZONE)
                        labels.append(local.strftime("%d %b %Y\n%H:%M"))
                    except OverflowError:
                        labels.append("Date boundary")
                axis.set_xticks(ticks, labels, fontsize=9)
                legend = axis.legend(loc="best", fontsize=9, facecolor="#1b2230",
                                     edgecolor="#64748b", labelcolor=text_color)
                legend.set_in_layout(True)
            else:
                axis.text(0.5, 0.5, "No completed attempts match these filters.",
                          ha="center", va="center", transform=axis.transAxes,
                          color=text_color, fontsize=10, wrap=True)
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
