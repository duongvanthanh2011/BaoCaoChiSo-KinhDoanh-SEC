"""Check integrated CTD columns in the Report 1 grids and downloaded workbook."""
import io
import unittest
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook

import reports
from manual_input_repository import ManualInputRepository
from report_calculations import compute_report_1, compute_report_1_tvts1
from report_1_schema import CTD1_FIELD, CTD2_FIELD, KPI_HEADERS, count_field


def records(ids, dot, department, advisor, manager=100):
    return pd.DataFrame({
        'relation_id': ids, 'ĐỢT HỌC THỬ': dot, 'Phòng ban': department,
        'Người phụ trách': advisor, 'account_manager': manager,
    })


class TestReport1CtdExcel(unittest.TestCase):
    def setUp(self):
        self.raw = pd.concat([
            records([39, 39, 58, 23, 22], 'D1', 'P1', 'A'),
            records([58] * 6, 'D1', 'P1', 'B'),
            records([22, 41], 'D1', 'P2', 'C'),
            records([39, 23], 'D2', 'P2', 'D', manager=200),
        ], ignore_index=True)
        self.repository = ManualInputRepository(url='', key='', table_name='report_manual_inputs')

    def download(self, detail, with_tvts1=False):
        tvts1 = compute_report_1_tvts1(self.raw, (100,), True) if with_tvts1 else None
        # Keep the real export path; intercept only browser/UI output and use no remote repository.
        with patch.object(reports, 'render_aggrid_report') as grid, \
             patch.object(reports.st, 'download_button') as download:
            reports.render_report_1(
                detail, repository=self.repository, tvts1_result=tvts1,
                tvts1_filter_active=with_tvts1, tvts1_department_ids=(18,),
            )
        self.assertEqual(download.call_count, 1)
        self.assertEqual(grid.call_count, 2 if with_tvts1 else 1)
        for call in grid.call_args_list:
            columns = call.args[1].build()['columnDefs']
            fields = [column['field'] for column in columns]
            start = fields.index('Chưa gọi CVHT')
            self.assertEqual(fields[start:start + 4], ['Chưa gọi CVHT', CTD1_FIELD, CTD2_FIELD, 'Đang trao đổi'])
            self.assertEqual(columns[start]['cellStyle'].js_code, columns[start + 1]['cellStyle'].js_code)
            self.assertNotIn('cellStyle', columns[start + 2])
        if not detail.empty:
            total, note = grid.call_args_list[0].args[2]
            self.assertEqual(total[count_field(CTD1_FIELD)], 3)
            self.assertEqual(total[count_field(CTD2_FIELD)], 7)
            self.assertIn(CTD1_FIELD, note)
            self.assertIn(CTD2_FIELD, note)
        return load_workbook(io.BytesIO(download.call_args.kwargs['data']))

    def test_download_includes_ctd_counts_weighted_subtotals_and_optional_tvts1(self):
        detail = compute_report_1(self.raw)
        before = detail.copy(deep=True)
        for with_tvts1 in (False, True):
            with self.subTest(with_tvts1=with_tvts1):
                wb = self.download(detail, with_tvts1)
                sheets = ['BC_Dot_Nguoi_Phu_Trach']
                if with_tvts1:
                    sheets.append('BC1_TVTS1')
                self.assertEqual(wb.sheetnames, sheets)
                ws = wb[sheets[0]]
                headers = [cell.value for cell in ws[1]]
                start = headers.index(KPI_HEADERS['Chưa gọi CVHT'])
                self.assertEqual(headers[start:start + 4], [
                    KPI_HEADERS[field] for field in ('Chưa gọi CVHT', CTD1_FIELD, CTD2_FIELD, 'Đang trao đổi')
                ])
                l2, l3 = start + 1, start + 2
                self.assertEqual(ws.max_row, 11)  # Four advisors, three departments, two sessions, total.
                self.assertEqual(ws.freeze_panes, 'E2')
                rows = {(r[1].value, r[2].value, r[3].value): r for r in list(ws.rows)[1:]}
                a = rows[('D1', 'P1', 'A')]
                self.assertEqual(a[l2].value, 0.5)
                self.assertEqual(a[l2].number_format, '"2 ("0.00%")"')
                self.assertEqual(a[l2].fill.fgColor.rgb[-6:], 'ffcccc')
                self.assertEqual(a[l3].value, 0.25)
                self.assertIsNone(a[l3].fill.patternType)
                b = rows[('D1', 'P1', 'B')]
                self.assertEqual(b[l2].fill.fgColor.rgb[-6:], 'ccffcc')
                for key in [('D1', 'P1', 'TỔNG PHÒNG BAN'), ('TỔNG D1', None, None)]:
                    row = rows[key]
                    self.assertAlmostEqual(row[l2].value, 0.2)
                    self.assertAlmostEqual(row[l3].value, 0.7)
                    self.assertEqual(row[l3].number_format, '"7 ("0.00%")"')
                zero = rows[('D1', 'P2', 'C')]
                self.assertEqual(zero[l2].value, 0)
                self.assertEqual(zero[l2].number_format, '"0 ("0.00%")"')
                self.assertEqual(zero[l2].fill.fgColor.rgb[-6:], 'ccffcc')
                self.assertEqual(zero[l3].number_format, '0" (—)"')
                total = rows[('TỔNG CỘNG', None, None)]
                self.assertAlmostEqual(total[l2].value, 0.25)
                self.assertAlmostEqual(total[l3].value, 7 / 12)
                self.assertEqual(total[l2].number_format, '"3 ("0.00%")"')
                if with_tvts1:
                    tvts = wb['BC1_TVTS1']
                    self.assertEqual([cell.value for cell in tvts[1]], headers)
                    self.assertAlmostEqual(tvts.cell(2, l2 + 1).value, 0.2)
                    self.assertAlmostEqual(tvts.cell(2, l3 + 1).value, 0.7)
                    self.assertEqual(tvts.cell(2, l2 + 1).fill.fgColor.rgb[-6:], 'ffcccc')
        pd.testing.assert_frame_equal(detail, before)

    def test_empty_report_preserves_integrated_headers(self):
        wb = self.download(compute_report_1(pd.DataFrame()))
        self.assertEqual(wb.sheetnames, ['BC_Dot_Nguoi_Phu_Trach'])
        headers = [cell.value for cell in wb.active[1]]
        self.assertIn(KPI_HEADERS[CTD1_FIELD], headers)
        self.assertIn(KPI_HEADERS[CTD2_FIELD], headers)


if __name__ == '__main__':
    unittest.main()
