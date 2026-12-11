# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Private chart API, filtering and rendering isolation tests

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from PIL import Image
from sqlalchemy import event

from extensions import db
from models import User, CharacterError
from services.chart_service import get_chart_series, render_chart
from tests.analytics_helpers import AnalyticsTestCase


class TestStudentCharts(AnalyticsTestCase):
    def chart_url(self, kind="wpm"):
        return f"/api/me/charts/{kind}.png"

    def assert_png(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertTrue(response.data.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(BytesIO(response.data)) as image:
            self.assertEqual(image.size, (1120, 630))
            image.verify()

    def test_anonymous_all_charts(self):
        for kind in ("wpm", "accuracy", "errors"):
            with self.subTest(kind=kind):
                self.assert_api_error(self.chart_url(kind), 401)

    def test_instructor_all_charts(self):
        self.login("instructor")
        for kind in ("wpm", "accuracy", "errors"):
            self.assert_api_error(self.chart_url(kind), 403)

    def test_inactive_session(self):
        self.login()
        with self.app.app_context():
            db.session.get(User, self.student_id).is_active = False
            db.session.commit()
        for kind in ("wpm", "accuracy", "errors"):
            self.assert_api_error(self.chart_url(kind), 401)

    def test_empty_charts_are_valid_png(self):
        self.login()
        for kind in ("wpm", "accuracy", "errors"):
            self.assert_png(self.client.get(self.chart_url(kind)))

    def test_nonempty_charts_and_labels(self):
        self.result()
        self.login()
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        original = FigureCanvasAgg.print_png
        labels = []

        def inspect(canvas, *args, **kwargs):
            axis = canvas.figure.axes[0]
            labels.append((axis.get_xlabel(), axis.get_ylabel()))
            return original(canvas, *args, **kwargs)

        with patch.object(FigureCanvasAgg, "print_png", inspect):
            for kind in ("wpm", "accuracy", "errors"):
                self.assert_png(self.client.get(self.chart_url(kind)))
        self.assertTrue(all("UTC" in x for x, _ in labels))
        self.assertEqual([y for _, y in labels], [
            "Speed (words per minute)", "Accuracy (%)",
            "Incorrect keystrokes (count)"
        ])

    def test_dark_presentation_keeps_unrounded_data_and_pht_ticks(self):
        from services.chart_service import DISPLAY_TIME_ZONE
        self.assertEqual(DISPLAY_TIME_ZONE.key, 'Asia/Manila')
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        original = FigureCanvasAgg.print_png
        observed = []

        def inspect(canvas, *args, **kwargs):
            axis = canvas.figure.axes[0]
            observed.append({
                "data": list(axis.lines[0].get_ydata()),
                "ticks": [tick.get_text() for tick in axis.get_xticklabels()],
                "background": canvas.figure.get_facecolor(),
                "formatted": axis.yaxis.get_major_formatter()(12.3456789),
                "legend": axis.get_legend() is not None
            })
            return original(canvas, *args, **kwargs)

        values = [12.3456789, 34.9876543]
        series = [("2026-12-11T16:30:00+00:00", values[0]),
                  ("2026-12-12T00:30:00+00:00", values[1])]
        with patch.object(FigureCanvasAgg, 'print_png', inspect):
            for kind in ('wpm', 'accuracy', 'errors'):
                self.assertTrue(render_chart(kind, series).startswith(b'\x89PNG'))
        self.assertTrue(all(row['data'] == values and row['legend'] for row in observed))
        self.assertEqual([row['formatted'] for row in observed], ['12.3', '12.35', '12'])
        self.assertIn('12 Dec 2026\n00:30', observed[0]['ticks'])
        self.assertEqual(observed[0]['background'][:3], (17 / 255, 21 / 255, 28 / 255))

    def test_chart_student_isolation_and_chronology(self):
        self.result(wpm="20")
        self.result(completed_at=self.day + timedelta(days=1), wpm="30")
        self.result(wpm="999", student_id=self.other_id)
        self.result(status="started")
        self.result(status="cancelled")
        self.result(status="expired")
        self.login()
        with patch("services.chart_service.render_chart", wraps=render_chart) as spy:
            self.assert_png(self.client.get(self.chart_url()))
        self.assertEqual([v for _, v in spy.call_args.args[1]], [20.0, 30.0])

    def test_combined_filters_match_progress(self):
        self.result(mode="ranked", difficulty="advanced", wpm="20")
        self.result(completed_at=self.day + timedelta(hours=1), mode="ranked",
                    difficulty="advanced", wpm="30")
        self.result(mode="practice", difficulty="advanced", wpm="999")
        self.result(mode="ranked", difficulty="beginner", wpm="999")
        self.result(completed_at=self.day + timedelta(days=1), mode="ranked",
                    difficulty="advanced", wpm="999")
        self.login()
        query = {"mode": "ranked", "difficulty": "advanced",
                 "from": "2026-12-05", "to": "2026-12-05"}
        progress = self.client.get("/api/me/progress", query_string=query).get_json()
        with patch("services.chart_service.render_chart", wraps=render_chart) as spy:
            self.assert_png(self.client.get(self.chart_url(), query_string=query))
        self.assertEqual([v for _, v in spy.call_args.args[1]],
                         [r["wpm"] for r in reversed(progress["history"])])

    def test_individual_filters_and_inclusive_dates(self):
        self.result(completed_at=self.day - timedelta(microseconds=1), wpm="10")
        self.result(wpm="20")
        self.result(completed_at=self.day + timedelta(days=1)
                    - timedelta(microseconds=1), wpm="30", mode="ranked")
        self.result(completed_at=self.day + timedelta(days=1), wpm="40",
                    difficulty="advanced")
        self.login()
        for query, values in (
            ({"from": "2026-12-05", "to": "2026-12-05"}, [20, 30]),
            ({"mode": "ranked"}, [30]),
            ({"difficulty": "advanced"}, [40])
        ):
            with self.subTest(query=query):
                with patch("services.chart_service.render_chart",
                           wraps=render_chart) as spy:
                    self.assert_png(self.client.get(self.chart_url(),
                                                   query_string=query))
                self.assertEqual([v for _, v in spy.call_args.args[1]], values)

    def test_errors_count_keystrokes_not_grouped_rows(self):
        identifier = self.result(incorrect_chars=23)
        with self.app.app_context():
            db.session.add_all([
                CharacterError(attempt_id=identifier, expected_char="a",
                               actual_char="x", error_count=20),
                CharacterError(attempt_id=identifier, expected_char="b",
                               actual_char="y", error_count=3)
            ])
            db.session.commit()
            student = db.session.get(User, self.student_id)
            self.assertEqual(get_chart_series(student, "errors")[0][1], 23)
        self.login()
        with patch("services.chart_service.render_chart", wraps=render_chart) as spy:
            self.assert_png(self.client.get(self.chart_url("errors")))
        self.assertEqual(spy.call_args.args[1][0][1], 23)

    def test_unknown_pagination_and_injection_rejected(self):
        self.login()
        for kind in ("wpm", "accuracy", "errors"):
            for key in ("page", "per_page", "student_id", "class_id", "unknown"):
                self.assert_api_error(self.chart_url(kind), 400, {key: "1"},
                                      "invalid_query")

    def test_duplicate_and_invalid_filters(self):
        self.login()
        for key, value in (("mode", "practice"), ("difficulty", "beginner"),
                           ("from", "2026-12-05"), ("to", "2026-12-05")):
            self.assert_api_error(self.chart_url(), 400,
                                  [(key, value), (key, value)], "invalid_query")
        for query in ({"mode": "all"}, {"difficulty": "expert"},
                      {"from": "2026-02-29"},
                      {"from": "2026-12-06", "to": "2026-12-05"}):
            self.assert_api_error(self.chart_url(), 400, query)

    def test_extreme_dates_render_safely(self):
        self.result()
        self.login()
        self.assert_png(self.client.get(self.chart_url(), query_string={
            "from": "0001-01-01", "to": "9999-12-31"
        }))

    def test_series_is_bounded_to_latest_attempts(self):
        for i in range(5):
            self.result(completed_at=self.day + timedelta(seconds=i), wpm=str(i))
        with self.app.app_context(), patch(
            "services.chart_service.MAX_CHART_POINTS", 3
        ):
            student = db.session.get(User, self.student_id)
            self.assertEqual([v for _, v in get_chart_series(student, "wpm")],
                             [2, 3, 4])

    def test_concurrent_figures_do_not_share_data(self):
        from matplotlib._pylab_helpers import Gcf
        before = Gcf.get_num_fig_managers()
        series = [("2026-12-05T00:00:00+00:00", 20)]
        expected = render_chart("wpm", series)
        with ThreadPoolExecutor(max_workers=3) as executor:
            results = list(executor.map(
                lambda kind: render_chart(kind, series),
                ["wpm", "accuracy", "wpm", "errors", "wpm"]
            ))
        self.assertEqual(results[0], expected)
        self.assertEqual(results[2], expected)
        self.assertEqual(results[4], expected)
        self.assertNotEqual(results[0], results[1])
        self.assertEqual(Gcf.get_num_fig_managers(), before)

    def test_charts_are_read_only(self):
        self.result()
        self.result(status="started")
        self.login()
        with self.app.app_context():
            before = self.snapshot()
            statements = []

            def record(conn, cursor, statement, params, context, many):
                statements.append(statement.lstrip().upper())

            event.listen(db.engine, "before_cursor_execute", record)
            try:
                with patch.object(db.session, "commit",
                                  side_effect=AssertionError("Unexpected commit")):
                    for kind in ("wpm", "accuracy", "errors"):
                        self.assert_png(self.client.get(self.chart_url(kind)))
            finally:
                event.remove(db.engine, "before_cursor_execute", record)
            self.assertTrue(all(s.startswith("SELECT") for s in statements))
            self.assertEqual(self.snapshot(), before)
