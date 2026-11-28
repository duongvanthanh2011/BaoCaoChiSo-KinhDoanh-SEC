import unittest
from contextlib import nullcontext
from unittest.mock import patch

import pandas as pd

from report_5_schema import (
    REPORT_5_AGE_GROUPS, FIELD_TIME, FIELD_SOURCE,
    FIELD_ERROR_COUNT, FIELD_COST_TOTAL, age_data_field, age_bill_field,
)
from report_calculations import finalize_report_5_metrics
from reports import build_report_5_chart_data, render_report_5_chart
from report_5_schema import REPORT_5_CHANNEL_FACEBOOK


class TestReport5Chart(unittest.TestCase):
    def test_aggregate_counts_before_calculating_close_rate(self):
        rows = []
        for source, data, bills in (("TC1", 10, 5), ("TC2", 90, 9)):
            row = {
                FIELD_TIME: "2026-11-19", FIELD_SOURCE: source,
                FIELD_ERROR_COUNT: 0, FIELD_COST_TOTAL: 0,
            }
            for group in REPORT_5_AGE_GROUPS:
                row[age_data_field(group)] = data if group == REPORT_5_AGE_GROUPS[0] else 0
                row[age_bill_field(group)] = bills if group == REPORT_5_AGE_GROUPS[0] else 0
            rows.append(row)

        chart = build_report_5_chart_data(finalize_report_5_metrics(pd.DataFrame(rows)))
        self.assertEqual(list(chart["Nhóm tuổi"]), list(REPORT_5_AGE_GROUPS))
        self.assertEqual(chart.loc[0, "Data hợp lệ"], 100)
        self.assertEqual(chart.loc[0, "Bills"], 14)
        self.assertEqual(chart.loc[0, "Tỉ lệ chốt (%)"], 14)
        self.assertEqual(chart.loc[1, "Tỉ lệ chốt (%)"], 0)

    def test_empty_table(self):
        self.assertTrue(build_report_5_chart_data(None).empty)
        self.assertTrue(build_report_5_chart_data(pd.DataFrame()).empty)

    def test_chart_renders_selected_channel(self):
        row = {FIELD_TIME: "2026-11-19", FIELD_SOURCE: "TC1",
               FIELD_ERROR_COUNT: 0, FIELD_COST_TOTAL: 0}
        for group in REPORT_5_AGE_GROUPS:
            row[age_data_field(group)] = 10
            row[age_bill_field(group)] = 2
        table = finalize_report_5_metrics(pd.DataFrame([row]))

        with patch("reports.st.selectbox", return_value="Facebook") as selectbox, \
             patch("reports.st.columns", return_value=[nullcontext(), nullcontext()]), \
             patch("reports.st.altair_chart") as altair_chart, \
             patch("reports.st.markdown"), patch("reports.st.caption"):
            render_report_5_chart({REPORT_5_CHANNEL_FACEBOOK: table})

        selectbox.assert_called_once()
        self.assertEqual(altair_chart.call_count, 2)
        count_spec, rate_spec = [call.args[0].to_dict() for call in altair_chart.call_args_list]
        for spec in (count_spec, rate_spec):
            self.assertLessEqual(spec["height"], 260)
            self.assertEqual([layer["mark"]["type"] for layer in spec["layer"]], ["bar", "text"])
            self.assertEqual(spec["layer"][1]["encoding"]["text"]["field"], "Giá trị nhãn")
        self.assertEqual(count_spec["encoding"]["color"]["field"], "Chỉ số")
        self.assertEqual(rate_spec["encoding"]["x"]["field"], "Tỉ lệ chốt (%)")


if __name__ == "__main__":
    unittest.main()
