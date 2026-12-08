import unittest
from datetime import date
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from manual_input_repository import ManualInputRepository
from report_5_schema import FIELD_SOURCE, REPORT_5_AGE_GROUPS, REPORT_5_CHANNEL_FACEBOOK, age_data_field


class TestTrialLoadFilter(unittest.TestCase):
    def test_trial_date_filters_the_shared_getfly_load_and_can_be_cleared(self):
        trial_key = "custom_field.dot_hoc_thu:eq"
        records = [
            {
                "id": account_id,
                "created_at": 1796662800,
                "relation_id": 21,
                "relation_name": "Tiềm năng",
                "mgr_display_name": "Tư vấn",
                "account_code": f"KH{account_id}",
                "account_source_details": [{"id": 10, "label": "ADS TRƯỜNG CHINH - CHIẾN DỊCH ADS FB1"}],
                "detail_custom_fields": {"dot_hoc_thu": trial_timestamp},
            }
            for account_id, trial_timestamp in [(1, 1796662800), (2, 1796666400), (3, 1796749200)]
        ]

        def getfly_response(url, headers, json_body, timeout, progress_cb=None):
            if not url.endswith("/accounts"):
                return {"data": []}, None
            trial = json_body.get("filtering", {}).get(trial_key)
            return {"data": [
                row for row in records
                if trial is None or str(row["detail_custom_fields"]["dot_hoc_thu"]) == trial
            ]}, None

        def report_5_data(result):
            facebook = result[REPORT_5_CHANNEL_FACEBOOK]
            tc1 = facebook.loc[facebook[FIELD_SOURCE] == "TC1"].iloc[0]
            return sum(tc1[age_data_field(group)] for group in REPORT_5_AGE_GROUPS)

        def created_date_input(app):
            return next(widget for widget in app.date_input if widget.label.startswith("Khoảng ngày tạo"))

        repository = ManualInputRepository(url="", key="", table_name="report_manual_inputs")
        with patch("config.get_api_key", return_value="test"), \
             patch("config.get_url_base", return_value="https://getfly.invalid"), \
             patch("api_client._request_with_retry", side_effect=getfly_response) as request, \
             patch("manual_input_repository.get_repository", return_value=repository), \
             patch("reports.render_report_5") as render_5:
            app = AppTest.from_file("app.py", default_timeout=20).run()
            self.assertIn("trial_date", [widget.key for widget in app.date_input])
            created_date_input(app).set_value((date(2026, 12, 1), date(2026, 12, 31)))
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(report_5_data(render_5.call_args.args[0]), 3)
            base_filters = request.call_args.args[2]["filtering"]
            self.assertNotIn(trial_key, base_filters)

            call_count = request.call_count
            app.date_input(key="trial_date").set_value(date(2026, 12, 8)).run()
            self.assertTrue(created_date_input(app).proto.disabled)
            self.assertEqual(request.call_count, call_count)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(request.call_args.args[2]["filtering"], {trial_key: "1796662800"})
            self.assertEqual(app.session_state["raw_df"]["id"].tolist(), [1])
            self.assertEqual(report_5_data(render_5.call_args.args[0]), 1)
            self.assertEqual(render_5.call_args.args[1], ["08/12/2026"])

            call_count = request.call_count
            app.button[0].click().run()
            self.assertEqual(request.call_count, call_count)

            app.date_input(key="trial_date").set_value(None).run()
            self.assertFalse(created_date_input(app).proto.disabled)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(request.call_count, call_count + 1)
            self.assertEqual(request.call_args.args[2]["filtering"], base_filters)
            self.assertEqual(app.session_state["raw_df"]["id"].tolist(), [1, 2, 3])
            self.assertEqual(report_5_data(render_5.call_args.args[0]), 3)
