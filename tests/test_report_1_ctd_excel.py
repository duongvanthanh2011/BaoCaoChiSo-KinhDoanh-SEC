"""Check the workbook downloaded from Report 1, including its CTD summary."""
import io
import unittest
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook

import reports
from manual_input_repository import ManualInputRepository
from report_calculations import compute_report_1, compute_report_1_ctd, compute_report_1_tvts1


def records(ids, dot, department, advisor):
    return pd.DataFrame({
        'relation_id': ids, 'ĐỢT HỌC THỬ': dot, 'Phòng ban': department,
        'Người phụ trách': advisor, 'account_manager': 100,
    })


class TestReport1CtdExcel(unittest.TestCase):
    def setUp(self):
        self.raw = pd.concat([
            records([39, 39, 58, 23, 22], 'D1', 'P1', 'A'),
            records([58] * 6, 'D1', 'P1', 'B'),
            records([22, 41], 'D1', 'P2', 'C'),
            records([39, 23], 'D2', 'P2', 'D'),
        ], ignore_index=True)
        self.repository = ManualInputRepository(url='', key='', table_name='report_manual_inputs')

    def download(self, ctd, with_tvts1=False):
        tvts1 = compute_report_1_tvts1(self.raw, (100,), True) if with_tvts1 else None
        # Keep the real export path; intercept only browser/UI output and use no remote repository.
        with patch.object(reports, 'render_aggrid_report'), \
             patch.object(reports.st, 'download_button') as download:
            reports.render_report_1(
                compute_report_1(self.raw), repository=self.repository,
                ctd_result=ctd, tvts1_result=tvts1,
                tvts1_filter_active=with_tvts1, tvts1_department_ids=(18,),
            )
        self.assertEqual(download.call_count, 1)
        return load_workbook(io.BytesIO(download.call_args.kwargs['data']))

    def test_download_includes_ctd_counts_weighted_subtotals_and_optional_tvts1(self):
        ctd = compute_report_1_ctd(self.raw)
        before = ctd.copy(deep=True)
        for with_tvts1 in (False, True):
            with self.subTest(with_tvts1=with_tvts1):
                wb = self.download(ctd, with_tvts1)
                sheets = ['BC_Dot_Nguoi_Phu_Trach']
                if with_tvts1:
                    sheets.append('BC1_TVTS1')
                self.assertEqual(wb.sheetnames, sheets + ['BC1_L2_CTD1_L3_CTD2'])
                ws = wb['BC1_L2_CTD1_L3_CTD2']
                self.assertEqual([cell.value for cell in ws[1]], [
                    'Thời gian xuất data', 'ĐỢT HỌC THỬ', 'Phòng ban', 'Người phụ trách',
                    'L2 - CTĐ1/ Tổng data chia trừ sai số, sai đối tượng',
                    'L3 - CTĐ2/ Tổng data chia trừ sai số, sai đối tượng',
                ])
                self.assertEqual(ws.max_row, 11)  # Four advisors, three departments, two sessions, total.
                self.assertEqual(ws.freeze_panes, 'E2')
                rows = {(r[1].value, r[2].value, r[3].value): r for r in list(ws.rows)[1:]}
                a = rows[('D1', 'P1', 'A')]
                self.assertEqual(a[4].value, 0.5)
                self.assertEqual(a[4].number_format, '"2 ("0.00%")"')
                self.assertEqual(a[5].value, 0.25)
                for key in [('D1', 'P1', 'TỔNG PHÒNG BAN'), ('TỔNG D1', None, None)]:
                    row = rows[key]
                    self.assertAlmostEqual(row[4].value, 0.2)
                    self.assertAlmostEqual(row[5].value, 0.7)
                    self.assertEqual(row[5].number_format, '"7 ("0.00%")"')
                zero = rows[('D1', 'P2', 'C')][4]
                self.assertEqual(zero.value, 0)
                self.assertEqual(zero.number_format, '0" (—)"')
                total = rows[('TỔNG CỘNG', None, None)]
                self.assertAlmostEqual(total[4].value, 0.25)
                self.assertAlmostEqual(total[5].value, 7 / 12)
                self.assertEqual(total[4].number_format, '"3 ("0.00%")"')
        pd.testing.assert_frame_equal(ctd, before)

    def test_absent_or_empty_ctd_keeps_existing_download_sheets(self):
        for ctd in (None, compute_report_1_ctd(pd.DataFrame())):
            for with_tvts1 in (False, True):
                with self.subTest(ctd=type(ctd).__name__, with_tvts1=with_tvts1):
                    wb = self.download(ctd, with_tvts1)
                    expected = ['BC_Dot_Nguoi_Phu_Trach']
                    if with_tvts1:
                        expected.append('BC1_TVTS1')
                    self.assertEqual(wb.sheetnames, expected)


if __name__ == '__main__':
    unittest.main()
