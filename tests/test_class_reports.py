# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Scoped attempt history and secure complete CSV exports

import csv

from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from extensions import db
from models import User
from services.report_service import REPORT_COLUMNS, spreadsheet_safe
from tests.analytics_helpers import AnalyticsTestCase


class TestClassReports(AnalyticsTestCase):
    def csv_rows(self, query=None):
        response = self.client.get(self.url("report.csv"), query_string=query,
                                   buffered=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertIn(f'class-{self.class_id}-report.csv',
                      response.headers["Content-Disposition"])
        self.assertIn("attachment", response.headers["Content-Disposition"])
        records = list(csv.DictReader(StringIO(response.get_data(as_text=True),
                                               newline="")))
        response.close()
        return records

    def test_empty_history_and_csv(self):
        self.login("instructor")
        result = self.get_json("attempts")
        self.assertEqual(result["attempts"], [])
        self.assertEqual(result["pagination"], {
            "page": 1, "per_page": 20, "total": 0, "total_pages": 0,
            "has_next": False, "has_prev": False
        })
        self.assertEqual(self.csv_rows(), [])
        response = self.client.get(self.url("report.csv"), buffered=True)
        self.assertEqual(next(csv.reader(StringIO(response.get_data(as_text=True)))),
                         list(REPORT_COLUMNS))
        response.close()

    def test_history_public_response_contract(self):
        identifier = self.result(mode="ranked", rank_eligible=True, is_demo=True)
        self.login("instructor")
        row = self.get_json("attempts")["attempts"][0]
        self.assertEqual(set(row), set(REPORT_COLUMNS))
        self.assertEqual(row["id"], identifier)
        self.assertEqual(row["student_id"], self.student_id)
        self.assertEqual(row["full_name"], "Student")
        self.assertEqual(row["completed_at"], "2026-12-05T00:00:00+00:00")
        self.assertEqual(row["difficulty"], "beginner")
        self.assertIsInstance(row["wpm"], (int, float))
        self.assertIsInstance(row["accuracy"], (int, float))
        self.assertIs(row["rank_eligible"], True)
        self.assertIs(row["is_demo"], True)
        self.assertEqual(row["benchmark_revision"], 1)
        self.assertEqual(row["scoring_version"], "v1")

    def test_history_and_csv_exclude_other_classes_and_unfinished(self):
        identifier = self.result(student_id=self.other_id)
        self.result(student_id=self.other_id, class_id=self.other_class_id)
        self.result(student_id=self.other_id, class_id=None)
        for status in ("started", "cancelled", "expired"):
            self.result(student_id=self.other_id, status=status)
        self.login("instructor")
        query = {"student_id": str(self.other_id)}
        rows = self.get_json("attempts", query)["attempts"]
        self.assertEqual([r["id"] for r in rows], [identifier])
        self.assertEqual([int(r["id"]) for r in self.csv_rows(query)], [identifier])

    def test_combined_student_and_difficulty_filters_match_csv(self):
        included = self.result(student_id=self.other_id, difficulty="advanced")
        self.result(student_id=self.other_id, difficulty="beginner")
        self.result(difficulty="advanced")
        self.login("instructor")
        query = {"student_id": str(self.other_id), "difficulty": "advanced"}
        self.assertEqual([r["id"] for r in
                          self.get_json("attempts", query)["attempts"]], [included])
        self.assertEqual([int(r["id"]) for r in self.csv_rows(query)], [included])

    def test_student_without_class_results_is_empty(self):
        self.result(student_id=self.other_id, class_id=self.other_class_id)
        self.login("instructor")
        query = {"student_id": str(self.other_id)}
        self.assertEqual(self.get_json("attempts", query)["attempts"], [])
        self.assertEqual(self.csv_rows(query), [])

    def test_history_ordering_and_pagination(self):
        first = self.result(wpm="20")
        later = self.result(completed_at=self.day + timedelta(days=1))
        last = self.result(completed_at=self.day + timedelta(days=1))
        self.login("instructor")
        result = self.get_json("attempts", {"per_page": "2"})
        self.assertEqual([r["id"] for r in result["attempts"]], [last, later])
        self.assertTrue(result["pagination"]["has_next"])
        result = self.get_json("attempts", {"per_page": "2", "page": "2"})
        self.assertEqual([r["id"] for r in result["attempts"]], [first])
        self.assertEqual(result["pagination"], {
            "page": 2, "per_page": 2, "total": 3, "total_pages": 2,
            "has_next": False, "has_prev": True
        })

    def test_out_of_range_page_keeps_total(self):
        self.result()
        self.login("instructor")
        result = self.get_json("attempts", {"page": "1000000", "per_page": "100"})
        self.assertEqual(result["attempts"], [])
        self.assertEqual(result["pagination"]["total"], 1)
        self.assertFalse(result["pagination"]["has_next"])

    def test_default_and_maximum_page_sizes(self):
        for i in range(101):
            self.result(completed_at=self.day + timedelta(seconds=i))
        self.login("instructor")
        self.assertEqual(len(self.get_json("attempts")["attempts"]), 20)
        result = self.get_json("attempts", {"per_page": "100"})
        self.assertEqual(len(result["attempts"]), 100)
        self.assertEqual(result["pagination"]["total"], 101)

    def test_invalid_pagination(self):
        self.login("instructor")
        for key in ("page", "per_page"):
            for value in ("0", "-1", "+1", "01", "1.0", "1e2", "", "\u0661",
                          "9" * 5000):
                self.assert_api_error(self.url("attempts"), 400, {key: value},
                                      "invalid_pagination")
        self.assert_api_error(self.url("attempts"), 400, {"page": "1000001"})
        self.assert_api_error(self.url("attempts"), 400, {"per_page": "101"})

    def test_invalid_and_boundary_student_ids(self):
        self.login("instructor")
        for resource in ("attempts", "report.csv"):
            for value in ("0", "-1", "01", "1.0", "2147483648", "", "9" * 5000,
                          "1 OR 1=1", "\u0661"):
                self.assert_api_error(self.url(resource), 400,
                                      {"student_id": value}, "invalid_id")
        query = {"student_id": "2147483647"}
        self.assertEqual(self.get_json("attempts", query)["attempts"], [])
        self.assertEqual(self.csv_rows(query), [])

    def test_duplicate_report_filters_and_pagination(self):
        self.login("instructor")
        for resource in ("attempts", "report.csv"):
            self.assert_api_error(self.url(resource), 400,
                                  [("student_id", "1")] * 2, "invalid_query")
        for key in ("page", "per_page"):
            self.assert_api_error(self.url("attempts"), 400,
                                  [(key, "1")] * 2, "invalid_query")

    def test_csv_exports_all_rows_and_preserves_order(self):
        identifiers = [self.result(completed_at=self.day + timedelta(seconds=i))
                       for i in range(25)]
        self.login("instructor")
        self.assertEqual(len(self.get_json("attempts")["attempts"]), 20)
        self.assertEqual([int(r["id"]) for r in self.csv_rows()],
                         list(reversed(identifiers)))

    def test_csv_quoting_newlines_and_unicode(self):
        name = 'María, "Tester"\nSecond line'
        with self.app.app_context():
            db.session.get(User, self.student_id).full_name = name
            db.session.commit()
        self.result()
        self.login("instructor")
        self.assertEqual(self.csv_rows()[0]["full_name"], name)

    def test_csv_formula_protection(self):
        self.result()
        self.login("instructor")
        for name in ("=1+1", "+SUM(1,2)", "-1+1", "@SUM(1,2)",
                     "  =1+1", "\t=1+1", "\r=1+1", "\n=1+1", "\ufeff=1+1"):
            with self.subTest(name=name):
                with self.app.app_context():
                    db.session.get(User, self.student_id).full_name = name
                    db.session.commit()
                self.assertEqual(self.csv_rows()[0]["full_name"], "'" + name)
        self.assertEqual(spreadsheet_safe("José"), "José")
        self.assertEqual(spreadsheet_safe(42.5), 42.5)

    def test_csv_safe_fields_and_benchmark_metadata(self):
        self.result(mode="ranked", rank_eligible=True, is_demo=True)
        self.login("instructor")
        row = self.csv_rows()[0]
        self.assertEqual(set(row), set(REPORT_COLUMNS))
        self.assertEqual(row["rank_eligible"], "true")
        self.assertEqual(row["is_demo"], "true")
        self.assertEqual(row["benchmark_key"], "cs27-beginner")
        self.assertEqual(row["benchmark_revision"], "1")
        self.assertEqual(row["scoring_version"], "v1")
        self.assertTrue({"password", "password_hash", "email", "event_json",
                         "typed_text", "target_text_snapshot"}.isdisjoint(row))

    def test_csv_cursor_closed_on_early_disconnect(self):
        from services.class_analytics_service import get_report_rows
        self.result()
        self.result()
        self.login("instructor")
        captured = []

        def capture(*args, **kwargs):
            records = get_report_rows(*args, **kwargs)
            captured.append(records)
            return records

        with patch("routes.class_analytics.get_report_rows", side_effect=capture):
            response = self.client.get(self.url("report.csv"), buffered=False)
            self.assertEqual(response.status_code, 200)
            response.close()
        self.assertTrue(captured[0].closed)
