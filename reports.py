"""
reports.py — Module hiển thị báo cáo
Chứa các hàm:
- render_report_1: Hiển thị Báo cáo 1
- render_report_2: Hiển thị Báo cáo 2
- render_report_3: Hiển thị Báo cáo 3

Re-export các hàm từ report_calculations để tương thích ngược với app.py:
- add_indicator_columns
- compute_report_1
- compute_report_2
"""

import streamlit as st
import pandas as pd
import altair as alt
from st_aggrid.grid_options_builder import GridOptionsBuilder

# Import các phần từ các module con
from report_utils import (
    configure_report1_grid_columns,
    configure_report1_ctd_grid_columns,
    configure_report2_grid_columns,
    configure_report3_grid_columns,
    REPORT_3_GRID_CUSTOM_CSS,
    configure_report4_grid_columns,
    configure_report5_grid_columns,
    configure_report6_grid_columns,
    render_report_color_legend,
)
from report_components import (
    manual_input_expander,
    render_dot_manual_inputs,
    render_dot_nguon_manual_inputs,
    render_dot_nguon_matrix_inputs,
    render_dot_metric_matrix_inputs,
    render_aggrid_report,
    render_excel_download,
    render_excel_download_multi_sheets,
    render_report_3_excel_download,
    render_report_5_excel_download,
    render_report_6_excel_download,
    assign_dot_manual_to_first_row,
    render_report_actions_bar,
)
from report_calculations import (
    add_indicator_columns, 
    compute_report_1, 
    compute_report_2, 
    compute_report_3,
    compute_report_4,
    compute_report_5,
    compute_report_6,
    prepare_excel_report_1,
    prepare_excel_report_1_ctd,
    aggregate_report_1_rows,
    aggregate_report_1_ctd_rows,
    prepare_excel_report_2,
    prepare_excel_report_3,
    prepare_excel_report_4,
    prepare_excel_report_5,
    aggregate_report_2_rows,
    aggregate_report_3_rows,
    aggregate_report_4_rows,
    aggregate_report_5_rows,
    aggregate_report_6_rows,
    apply_report_5_costs,
    calculate_report_2_average_metrics,
    REPORT_2_ADVISOR_COLUMN,
    REPORT_2_AVERAGE_COLUMN,
)
from report_5_schema import (
    REPORT_5_CHANNEL_FACEBOOK,
    REPORT_5_CHANNEL_GOOGLE,
    REPORT_5_CHANNEL_TOTAL,
    REPORT_5_CHANNEL_DATA_KHONG_GOI,
    REPORT_5_TC_ROWS,
    REPORT_5_AGE_GROUPS,
    FIELD_TIME,
    age_data_field,
    age_bill_field,
)

REPORT_1_HEADER_NOTES = {
    'Tổng data đã chia': 'L1 đến L17',
    'Tổng data đã chia (trừ sai số, sai đối tượng)': 'Tổng data đã chia - L14 - L15',
    'Chưa gọi CVHT': 'Không còn data tồn ở L1',
    'Đang trao đổi': 'L4 đến L10',
    'Tiềm năng trước học thử': 'L5 đến L10',
    'Tiềm năng sau học thử': 'L7 đến L10',
    'Đã cọc chốt': 'L8 đến L10',
    'Data sai số, sai đối tượng, SEC từ chối, TĐKTC': 'L13 đến L16',
}
REPORT_1_CTD_HEADER_NOTES = {
    'L2 - CTĐ1': 'id: 39 (L2 - CTĐ1)',
    'L3 - CTĐ2': 'id: 58 (L3 - CTĐ2)',
}
REPORT_1_NOTE_ROW_MARKER = '_r1_header_note_row'

from report_6_schema import (
    REPORT_6_CHANNEL_FACEBOOK,
    REPORT_6_CHANNEL_GOOGLE,
    REPORT_6_CHANNEL_TOTAL,
    FIELD_TIME as REPORT_6_FIELD_TIME,
)
from report_1_schema import (
    TRIAL_DEPOSIT_FIELD,
    TRIAL_DEPOSIT_RATIO_FIELD,
    OTHER_DEPOSIT_FIELD,
    TRIAL_STUDENT_RATIO_FIELD,
    ADDITIONAL_BILL_FIELD,
    DATA_ORDER_FIELD,
    ACTUAL_ORDER_RATIO_FIELD,
)
from manual_input_schema import (
    REPORT_1_CODE,
    REPORT_2_CODE,
    REPORT_5_CODE,
    REPORT_1_COL_TO_CODE,
    REPORT_2_COL_TO_CODE,
    get_r2_duplicate_code,
    get_r5_cost_code,
    get_all_r5_cost_codes,
    aggregate_report_5_costs,
)
from manual_input_state import (
    get_session_entry,
    set_loaded_baseline,
    mark_load_error,
    get_all_drafts_for_report,
)
from manual_input_repository import get_repository


# Re-export để app.py import trực tiếp không bị lỗi
__all__ = [
    'add_indicator_columns',
    'compute_report_1',
    'compute_report_2',
    'compute_report_3',
    'render_report_1',
    'render_report_2',
    'render_report_3'
]


def render_report_1(
    result,
    repository=None,
    tvts1_result=None,
    tvts1_filter_active=False,
    tvts1_department_ids=(),
    ctd_result=None,
):
    """Hiển thị các chỉ tiêu CRM theo đợt, phòng ban và cố vấn."""
    if repository is None:
        repository = get_repository()

    st.subheader("Bản xem trước: Báo cáo theo Đợt học thử & Người phụ trách")
    st.caption(
        "Tổng data đã chia gồm L1–L17 và L1.1, không gồm L0. "
        "KPI sai số/TĐKTC và thái độ k tích cực dùng Tổng data đã chia; "
        "các KPI còn lại dùng tổng sau khi trừ L14, L15. "
        "Mỗi KPI hiển thị Số lượng (Tỷ lệ%). Mẫu số bằng 0: tỷ lệ hiển thị —; "
        "Chưa gọi CVHT vẫn đạt nếu không còn L1. "
        "Tổng cọc học thử = Tổng cọc khác + số lượng Đã cọc chốt; "
        "bill thu thêm = Đã cọc chốt - (Tổng cọc - Tổng cọc khác); "
        "Tỉ lệ Data net/Data order = Tổng data đã chia (trừ sai số, sai đối tượng) / Data order."
    )
    df_to_show = result.copy()
    unique_dots = sorted(df_to_show['ĐỢT HỌC THỬ'].unique().tolist()) if not df_to_show.empty else []
    unique_dots_str = [str(d) for d in unique_dots]
    dot_manual_key = "report_1_dot_manual"

    # ====== TỰ ĐỘNG TẢI DỮ LIỆU TỪ SUPABASE NẾU CHƯA CÓ TRONG PHIÊN ======
    unloaded_dots = [d for d in unique_dots_str if get_session_entry(REPORT_1_CODE, d)["load_status"] == "unloaded"]
    if unloaded_dots and repository and repository.is_configured():
        try:
            latest_map = repository.load_latest_batch(REPORT_1_CODE, unloaded_dots)
            for d in unloaded_dots:
                rec = latest_map.get(d, {})
                set_loaded_baseline(REPORT_1_CODE, d, rec.get("version_no", 0), rec.get("metric_value", {}))
        except Exception as e:
            for d in unloaded_dots:
                mark_load_error(REPORT_1_CODE, d, str(e))
            st.warning(f"⚠️ Không thể tải dữ liệu đã lưu từ máy chủ: {e}. Đang sử dụng dữ liệu phiên.")

    # ====== THANH TÁC VỤ (LƯU DỮ LIỆU & TẢI LẠI) ======
    displayed_codes_by_dot = {
        d: ["r1_trial_deposit_total", "r1_other_deposit", "r1_ordered_data"]
        for d in unique_dots_str
    }
    render_report_actions_bar(REPORT_1_CODE, unique_dots, displayed_codes_by_dot, repository=repository)

    # ====== BẢNG NHẬP LIỆU THEO ĐỢT ======
    with manual_input_expander("✏️ Bảng nhập số liệu thực tế (Tổng cọc, Data order)"):
        st.caption("Tổng cọc, Tổng cọc khác và Data order được lưu theo từng đợt học thử và dùng chung khi thay đổi bộ lọc.")
        dot_manual_cols = [TRIAL_DEPOSIT_FIELD, OTHER_DEPOSIT_FIELD, DATA_ORDER_FIELD]
        dot_manual_df, manual_hash = render_dot_manual_inputs(
            "Số liệu theo đợt",
            dot_manual_key,
            unique_dots,
            dot_manual_cols,
            REPORT_1_COL_TO_CODE,
            display_labels={field: field for field in dot_manual_cols},
            report_code=REPORT_1_CODE,
        )

    # Phân bổ giá trị nhập tay vào dòng đầu tiên mỗi đợt (để aggFunc sum hoạt động đúng ở group footer)
    df_to_show = assign_dot_manual_to_first_row(
        df_to_show, dot_manual_df,
        dot_manual_cols,
    )

    gb = GridOptionsBuilder.from_dataframe(df_to_show)
    gb.configure_column("ĐỢT HỌC THỬ", rowGroup=True, hide=True)
    gb.configure_column("Phòng ban", rowGroup=True, hide=True)
    gb.configure_column("Thời gian xuất data", width=140, pinned="left")
    gb.configure_column("Người phụ trách", width=160, pinned="left")
    configure_report1_grid_columns(gb)

    pinned_total_row = None
    if not df_to_show.empty:
        pinned_total_row = aggregate_report_1_rows(
            df_to_show, df_to_show['Thời gian xuất data'].iloc[0],
            advisor_label='📊 TỔNG DATA XUẤT RA',
            show_trial_deposit=True,
        )
    note_row = {
        REPORT_1_NOTE_ROW_MARKER: True,
        'Thời gian xuất data': 'Ghi chú',
        **REPORT_1_HEADER_NOTES,
    }
    render_report_color_legend(1)
    pinned_rows = [note_row]
    if pinned_total_row is not None:
        pinned_rows.insert(0, pinned_total_row)
    render_aggrid_report(df_to_show, gb, pinned_rows, f"grid_report_1_v10_{manual_hash}")

    # TVTS 1 là bảng riêng để không bị cộng vào group footer/tổng của Báo cáo 1 chính.
    has_tvts1_data = isinstance(tvts1_result, pd.DataFrame) and not tvts1_result.empty
    if tvts1_filter_active:
        st.markdown("#### Tổng hợp TVTS 1")
        if not tvts1_department_ids:
            st.info("Không có phòng ban TVTS 1 trong bộ lọc phòng ban đã chọn.")
        elif not has_tvts1_data:
            st.info("Không có dữ liệu TVTS 1 trong phạm vi phòng ban và đợt học thử đang chọn.")
        else:
            st.caption(
                "Tổng hợp các phòng ban TVTS 1 trong bộ lọc đang chọn."
            )
            tvts1_to_show = tvts1_result.copy()
            gb_tvts1 = GridOptionsBuilder.from_dataframe(tvts1_to_show)
            gb_tvts1.configure_column("Thời gian xuất data", width=140, pinned="left")
            gb_tvts1.configure_column("ĐỢT HỌC THỬ", width=190, pinned="left")
            gb_tvts1.configure_column("Phòng ban", width=105, pinned="left")
            gb_tvts1.configure_column("Người phụ trách", width=260, pinned="left")
            configure_report1_grid_columns(gb_tvts1)
            for field in (
                TRIAL_DEPOSIT_RATIO_FIELD, TRIAL_STUDENT_RATIO_FIELD, ADDITIONAL_BILL_FIELD,
                ACTUAL_ORDER_RATIO_FIELD,
            ):
                gb_tvts1.configure_column(field, hide=True)
            render_aggrid_report(
                tvts1_to_show, gb_tvts1, [note_row],
                f"grid_report_1_tvts1_v10_{manual_hash}",
            )

    if isinstance(ctd_result, pd.DataFrame):
        st.markdown("#### Tổng hợp L2 - CTĐ1 & L3 - CTĐ2")
        st.caption(
            "Tổng hợp số lượng và tỷ lệ trạng thái L2 - CTĐ1 (id: 39) và L3 - CTĐ2 (id: 58) "
            "trên Tổng data đã chia (trừ sai số, sai đối tượng)."
        )
        if ctd_result.empty:
            st.info("Không có dữ liệu L2 - CTĐ1 & L3 - CTĐ2 trong phạm vi đang chọn.")
        else:
            ctd_to_show = ctd_result.copy()
            gb_ctd = GridOptionsBuilder.from_dataframe(ctd_to_show)
            gb_ctd.configure_column("ĐỢT HỌC THỬ", rowGroup=True, hide=True)
            gb_ctd.configure_column("Phòng ban", rowGroup=True, hide=True)
            gb_ctd.configure_column("Thời gian xuất data", width=140, pinned="left")
            gb_ctd.configure_column("Người phụ trách", width=160, pinned="left")
            configure_report1_ctd_grid_columns(gb_ctd)

            ctd_pinned_rows = [{
                REPORT_1_NOTE_ROW_MARKER: True,
                'Thời gian xuất data': 'Ghi chú',
                **REPORT_1_CTD_HEADER_NOTES,
            }]
            ctd_pinned_total_row = aggregate_report_1_ctd_rows(
                ctd_to_show,
                ctd_to_show['Thời gian xuất data'].iloc[0],
                advisor_label='📊 TỔNG DATA XUẤT RA',
            )
            ctd_pinned_rows.insert(0, ctd_pinned_total_row)
            render_aggrid_report(ctd_to_show, gb_ctd, ctd_pinned_rows, "grid_report_1_ctd_v2")

    df_excel = prepare_excel_report_1(df_to_show)
    excel_sheets = [('BC_Dot_Nguoi_Phu_Trach', df_excel)]
    if has_tvts1_data:
        # Giữ đủ schema để bộ xuất Excel loại các cột kỹ thuật đúng cách.
        # Tỷ lệ Tổng cọc của TVTS 1 để trống vì số nhập thuộc toàn bộ đợt.
        excel_sheets.append(('BC1_TVTS1', tvts1_result.copy()))
    if isinstance(ctd_result, pd.DataFrame) and not ctd_result.empty:
        excel_sheets.append(('BC1_L2_CTD1_L3_CTD2', prepare_excel_report_1_ctd(ctd_result)))
    if len(excel_sheets) > 1:
        render_excel_download_multi_sheets(
            excel_sheets,
            file_name='Bao_cao_Dot_Nguoi_Phu_Trach.xlsx',
            button_label='📥 Tải xuống Báo cáo 1 (Excel)',
        )
    else:
        render_excel_download(
            df_excel,
            sheet_name='BC_Dot_Nguoi_Phu_Trach',
            file_name='Bao_cao_Dot_Nguoi_Phu_Trach.xlsx',
            button_label='📥 Tải xuống Báo cáo 1 (Excel)'
        )


def render_report_2(result_2, repository=None):
    """Hiển thị Báo cáo 2: Theo Đợt học thử & Nguồn khách hàng."""
    if repository is None:
        repository = get_repository()

    st.subheader("Bản xem trước: Báo cáo theo Đợt học thử & Nguồn khách hàng")

    state_key = "report_2_edited_df"
    dot_manual_key = "report_2_dot_manual"
    dot_nguon_manual_key = "report_2_dot_nguon_manual"

    df_to_show = result_2.copy()
    unique_dots = sorted(df_to_show['ĐỢT HỌC THỬ'].unique().tolist())
    unique_dots_str = [str(d) for d in unique_dots]
    present_nguons = df_to_show['Nguồn'].unique().tolist()
    preferred_order = ["Trường Chinh", "Cầu Giấy", "Khác"]
    unique_nguons = [ng for ng in preferred_order if ng in present_nguons] + [ng for ng in present_nguons if ng not in preferred_order]
    if not unique_nguons:
        unique_nguons = preferred_order

    # ====== TỰ ĐỘNG TẢI DỮ LIỆU TỪ SUPABASE NẾU CHƯA CÓ TRONG PHIÊN ======
    unloaded_dots = [d for d in unique_dots_str if get_session_entry(REPORT_2_CODE, d)["load_status"] == "unloaded"]
    if unloaded_dots and repository and repository.is_configured():
        try:
            latest_map = repository.load_latest_batch(REPORT_2_CODE, unloaded_dots)
            for d in unloaded_dots:
                rec = latest_map.get(d, {})
                set_loaded_baseline(REPORT_2_CODE, d, rec.get("version_no", 0), rec.get("metric_value", {}))
        except Exception as e:
            for d in unloaded_dots:
                mark_load_error(REPORT_2_CODE, d, str(e))
            st.warning(f"⚠️ Không thể tải dữ liệu đã lưu từ máy chủ: {e}. Đang sử dụng dữ liệu phiên.")

    # ====== THANH TÁC VỤ (LƯU DỮ LIỆU & TẢI LẠI) ======
    displayed_codes_by_dot = {}
    for d in unique_dots_str:
        displayed_codes_by_dot[d] = (
            [get_r2_duplicate_code(ng) for ng in unique_nguons]
            + ['r2_zalo_group_data', 'r2_ordered_data', 'r2_active_advisor_count']
        )
    render_report_actions_bar(REPORT_2_CODE, unique_dots, displayed_codes_by_dot, repository=repository)

    # ====== GIAO DIỆN NHẬP LIỆU GỌN GÀNG: EXPANDER + 2 CỘT SONG SONG ======
    with manual_input_expander(
        "✏️ Bảng nhập số liệu thực tế (Data trùng, Zalo, Order, Số CVHT)",
        column_spec=2,
    ) as input_columns:
        col_input_1, col_input_2 = input_columns

        with col_input_1:
            dot_nguon_manual_df, hash_nguon = render_dot_nguon_matrix_inputs(
                "Data trùng theo nguồn",
                dot_nguon_manual_key,
                unique_dots,
                unique_nguons,
                key_prefix="r2_trung",
                report_code=REPORT_2_CODE,
            )

        with col_input_2:
            dot_manual_cols = ['Data vào nhóm Zalo', 'Data order', REPORT_2_ADVISOR_COLUMN]
            dot_manual_df, hash_dot = render_dot_manual_inputs(
                "Số liệu chung theo đợt",
                dot_manual_key,
                unique_dots,
                dot_manual_cols,
                REPORT_2_COL_TO_CODE,
                display_labels={
                    'Data vào nhóm Zalo': 'Vào nhóm Zalo',
                    'Data order': 'Data order',
                    REPORT_2_ADVISOR_COLUMN: REPORT_2_ADVISOR_COLUMN,
                },
                report_code=REPORT_2_CODE,
            )

    manual_hash = f"{hash_nguon}_{hash_dot}"


    # Cập nhật Data trùng cho từng (Đợt, Nguồn)
    df_to_show['Data trùng'] = 0
    if not dot_nguon_manual_df.empty:
        dot_nguon_map = dot_nguon_manual_df.set_index(['ĐỢT HỌC THỬ', 'Nguồn'])['Data trùng']
        pair_index = pd.MultiIndex.from_frame(df_to_show[['ĐỢT HỌC THỬ', 'Nguồn']].astype(str))
        df_to_show['Data trùng'] = dot_nguon_map.reindex(pair_index, fill_value=0).to_numpy(dtype=int)

    # Cập nhật các số liệu nhập tay cần tính tổng vào dòng đầu tiên của mỗi đợt.
    df_to_show = assign_dot_manual_to_first_row(
        df_to_show, dot_manual_df,
        ['Data vào nhóm Zalo', 'Data order'],
    )

    # Chỉ số theo đợt = tổng data của mọi nguồn / số CVHT đi làm.
    averages_by_dot, grand_average = calculate_report_2_average_metrics(df_to_show, dot_manual_df)
    average_manual_df = pd.DataFrame(
        [
            {'ĐỢT HỌC THỬ': dot_name, REPORT_2_AVERAGE_COLUMN: average_value}
            for dot_name, average_value in averages_by_dot.items()
        ],
        columns=['ĐỢT HỌC THỬ', REPORT_2_AVERAGE_COLUMN],
    )
    df_to_show = assign_dot_manual_to_first_row(
        df_to_show,
        average_manual_df,
        [REPORT_2_AVERAGE_COLUMN],
        type_map={REPORT_2_AVERAGE_COLUMN: float},
    )

    df_to_show['Tổng data cần liên hệ'] = df_to_show['Tổng data chạy được'] + df_to_show['Data trùng']
    df_to_show['Tỷ lệ data thực tế/data order'] = 0.0

    # Đảm bảo thứ tự cột chuẩn xác: Thời gian xuất data -> ĐỢT HỌC THỬ -> Nguồn -> ...
    cols_order = [
        'Thời gian xuất data', 'ĐỢT HỌC THỬ', 'Nguồn',
        'Tổng data chạy được', 'Data trùng', 'Tổng data cần liên hệ',
        'Data vào nhóm Zalo', 'Data order', REPORT_2_AVERAGE_COLUMN,
        'Tỷ lệ data thực tế/data order'
    ]
    df_to_show = df_to_show[cols_order]
    st.session_state[state_key] = df_to_show

    # Xây dựng GridOptions cho AgGrid
    gb = GridOptionsBuilder.from_dataframe(df_to_show)

    # Thiết lập nhóm phân cấp: ĐỢT HỌC THỬ ẩn, Thời gian xuất data và Nguồn hiển thị pinned
    gb.configure_column("ĐỢT HỌC THỬ", rowGroup=True, hide=True)
    gb.configure_column("Thời gian xuất data", width=140, pinned="left")
    gb.configure_column("Nguồn", width=200, pinned="left")

    # Cấu hình các cột cho báo cáo 2
    configure_report2_grid_columns(gb)

    # Dòng tổng cố định ở đầu bảng (pinned top row)
    pinned_row = None
    if not df_to_show.empty:
        time_val = df_to_show['Thời gian xuất data'].iloc[0] if len(df_to_show) > 0 else ''
        total_zalo = int(dot_manual_df['Data vào nhóm Zalo'].sum()) if not dot_manual_df.empty else 0
        total_order = int(dot_manual_df['Data order'].sum()) if not dot_manual_df.empty else 0
        pinned_row = aggregate_report_2_rows(
            df_to_show,
            time_val,
            '',
            '📊 TỔNG CỘNG',
            dot_manual_values={
                'Data vào nhóm Zalo': total_zalo,
                'Data order': total_order,
            },
            data_average_value=grand_average,
        )

    # Chú giải các ngưỡng màu KPI trước khi hiển thị bảng.
    render_report_color_legend(2)

    # Hiển thị AgGrid
    render_aggrid_report(df_to_show, gb, pinned_row, f"grid_report_2_v3_{manual_hash}")

    # Chuẩn bị dữ liệu Excel hoàn chỉnh và nút download
    df_excel = prepare_excel_report_2(st.session_state[state_key], dot_manual_df)
    render_excel_download(
        df_excel,
        sheet_name='BC_Nguon_Khach_Hang',
        file_name='Bao_cao_Nguon_Khach_Hang.xlsx',
        button_label='📥 Tải xuống Báo cáo 2 (Excel)'
    )



def render_report_3(result_3):
    """Hiển thị Báo cáo 3: Ma trận Nguồn × Nhóm tuổi theo Đợt học thử bằng AgGrid."""
    st.subheader("Bản xem trước: Báo cáo theo Đợt học thử, Nguồn & Nhóm tuổi")
    
    if result_3.empty:
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return
    
    df_to_show = result_3.copy()

    # Xây dựng GridOptions cho AgGrid
    gb = GridOptionsBuilder.from_dataframe(df_to_show)

    # Thiết lập cây: mỗi đợt học thử là một nhánh, các Nguồn là dòng con.
    gb.configure_column("ĐỢT HỌC THỬ", rowGroup=True, hide=True)
    gb.configure_column("Thời gian xuất data", width=140, pinned="left")
    gb.configure_column("Nguồn", width=200, pinned="left")

    # Cấu hình các cột nhóm tuổi, tổng và nhóm gộp
    configure_report3_grid_columns(gb)

    # Dòng tổng cố định ở đầu bảng (pinned top row)
    pinned_row = None
    if not df_to_show.empty:
        time_val = df_to_show['Thời gian xuất data'].iloc[0] if len(df_to_show) > 0 else ''
        pinned_row = aggregate_report_3_rows(df_to_show, time_val, '', '📊 TỔNG CỘNG')

    # Ghi chú giải thích định dạng ô
    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, #E3F2FD 0%, #F3E5F5 100%);
            border-left: 4px solid #1565C0;
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 12px;
            font-size: 14px;
            line-height: 1.6;
        ">
            <b>📝 Ghi chú cách đọc các nhóm cột:</b><br>
            &bull; <b>Data (Data / Tổng Data)</b> — tổng trọng số data của nhóm tuổi và tỷ trọng trên <i>TỔNG data</i> của cùng dòng.<br>
            &bull; <b>Bills (Bills / Tổng Data)</b> — tổng L8 + L9 + L10 theo đúng tập trạng thái <b>Đã cọc chốt</b> của Báo cáo 1, cùng tỷ lệ trên <i>TỔNG data</i> của dòng.<br>
            &bull; <b>Tỷ lệ chốt (Bills / Data)</b>. Ví dụ: 3 Bills / 78 Data = 3,85%.<br>
            &bull; <b>Bills / Tổng Data</b> — tỷ lệ Bills của nhóm tuổi trên toàn bộ data của cùng dòng.<br>
            &bull; Các tỷ lệ ở dòng tổng theo đợt và <b>📊 TỔNG CỘNG</b> luôn tính lại từ tổng Bills và tổng Data, không cộng hoặc lấy trung bình các tỷ lệ.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Hiển thị AgGrid (đồng nhất giao diện & font chữ với Báo cáo 1 và 2)
    render_aggrid_report(
        df_to_show,
        gb,
        pinned_row,
        "grid_report_3_v8",
        custom_css=REPORT_3_GRID_CUSTOM_CSS,
    )

    # Chuẩn bị dữ liệu Excel hoàn chỉnh và nút download
    df_excel = prepare_excel_report_3(df_to_show)
    render_report_3_excel_download(
        df_excel,
        file_name='Bao_cao_Nguon_Tuoi.xlsx',
        button_label='📥 Tải xuống Báo cáo 3 (Excel)'
    )


def render_report_4(results_4):
    """
    Hiển thị Báo cáo 4: Thống kê Nguồn Onl / Off / Tổng theo Đợt học thử.
    Gồm 3 bảng: Nguồn Onl, Nguồn Off, Tổng nguồn (Onl + Off).
    """
    st.subheader("Bản xem trước: Báo cáo Nguồn Onl / Off / Tổng theo Đợt học thử")

    if not isinstance(results_4, dict):
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return

    tables_config = [
        ("#### I. Bảng nguồn Onl", results_4.get('onl'), "grid_report_4_onl_v2"),
        ("#### II. Bảng nguồn Off", results_4.get('off'), "grid_report_4_off_v2"),
        ("#### III. Bảng tổng nguồn (Onl + Off)", results_4.get('tong'), "grid_report_4_tong_v2"),
    ]

    all_empty = all(df is None or df.empty for _, df, _ in tables_config)
    if all_empty:
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return

    for title, df, key in tables_config:
        st.markdown(title)
        if df is None or df.empty:
            st.warning("⚠️ Không có dữ liệu trong bảng này.")
            continue

        df_to_show = df.copy()
        gb = GridOptionsBuilder.from_dataframe(df_to_show)
        gb.configure_column("Thời gian xuất data", width=140, pinned="left")
        gb.configure_column("Nguồn", width=200, pinned="left")
        configure_report4_grid_columns(gb)

        pinned_row = None
        if not df_to_show.empty:
            time_val = df_to_show['Thời gian xuất data'].iloc[0] if len(df_to_show) > 0 else ''
            pinned_row = aggregate_report_4_rows(df_to_show, time_val, '📊 TỔNG CỘNG')

        render_aggrid_report(df_to_show, gb, pinned_row, key)

    # Cuối hàm: 1 nút download Excel cho cả 3 sheet
    excel_sheets = []
    if results_4.get('onl') is not None and not results_4['onl'].empty:
        excel_sheets.append(('BC_Nguon_Onl', prepare_excel_report_4(results_4['onl'])))
    if results_4.get('off') is not None and not results_4['off'].empty:
        excel_sheets.append(('BC_Nguon_Off', prepare_excel_report_4(results_4['off'])))
    if results_4.get('tong') is not None and not results_4['tong'].empty:
        excel_sheets.append(('BC_Tong_Nguon', prepare_excel_report_4(results_4['tong'])))

    if excel_sheets:
        render_excel_download_multi_sheets(
            excel_sheets,
            file_name='Bao_cao_Nguon_Onl_Off_Tong.xlsx',
            button_label='📥 Tải xuống Báo cáo 4 (Excel)'
        )


def build_report_5_chart_data(df):
    """Tổng hợp số lượng trước khi tính tỉ lệ để biểu đồ khớp dòng tổng của BC5."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["Nhóm tuổi", "Data hợp lệ", "Bills", "Tỉ lệ chốt (%)"])

    total = aggregate_report_5_rows(df, "", "TỔNG CỘNG")
    rows = []
    for group in REPORT_5_AGE_GROUPS:
        data = float(total[age_data_field(group)])
        bills = float(total[age_bill_field(group)])
        rows.append({
            "Nhóm tuổi": group,
            "Data hợp lệ": data,
            "Bills": bills,
            "Tỉ lệ chốt (%)": round(bills / data * 100, 2) if data > 0 else 0.0,
        })
    return pd.DataFrame(rows)


def render_report_5_chart(tables):
    """Hai biểu đồ tương tác theo tuổi dùng chung phạm vi dữ liệu BC5."""
    channels = {
        "Tổng Facebook + Google": REPORT_5_CHANNEL_TOTAL,
        "Facebook": REPORT_5_CHANNEL_FACEBOOK,
        "Google": REPORT_5_CHANNEL_GOOGLE,
        "Facebook – Data Không Gọi": REPORT_5_CHANNEL_DATA_KHONG_GOI,
    }
    available = {label: key for label, key in channels.items()
                 if tables.get(key) is not None and not tables[key].empty}
    if not available:
        return

    st.markdown("#### Tổng quan theo nhóm tuổi")
    selected = st.selectbox("Phạm vi", list(available), key="report_5_chart_channel")
    chart = build_report_5_chart_data(tables[available[selected]])
    if chart["Data hợp lệ"].sum() <= 0:
        st.info("Chưa có Data hợp lệ để vẽ biểu đồ cho phạm vi này.")
        return

    short_names = (
        "HS cấp 3", "Phụ huynh cấp 2–3", "Sinh viên",
        "Đi làm 22–35", "Đi làm 36–50", "Khác",
    )
    chart = chart.copy()
    chart["Nhóm ngắn"] = short_names
    count_data = chart.melt(
        id_vars=["Nhóm tuổi", "Nhóm ngắn"],
        value_vars=["Data hợp lệ", "Bills"],
        var_name="Chỉ số", value_name="Giá trị",
    )
    count_data["Giá trị nhãn"] = count_data["Giá trị"].map(
        lambda value: f"{value:,.2f}".rstrip("0").rstrip(".")
    )
    count_base = alt.Chart(count_data)
    count_chart = alt.layer(
        count_base.mark_bar(size=13, cornerRadiusEnd=3),
        count_base.mark_text(align="left", baseline="middle", dx=4, fontSize=9)
            .encode(text="Giá trị nhãn:N"),
    ).encode(
        x=alt.X("Giá trị:Q", title=None,
                scale=alt.Scale(domain=[0, max(1, float(count_data["Giá trị"].max()) * 1.3)]),
                axis=alt.Axis(grid=False, tickCount=4)),
        y=alt.Y("Nhóm ngắn:N", sort=list(short_names), title=None,
                axis=alt.Axis(labelLimit=125)),
        yOffset=alt.YOffset("Chỉ số:N", sort=["Data hợp lệ", "Bills"]),
        color=alt.Color("Chỉ số:N", sort=["Data hợp lệ", "Bills"],
                        scale=alt.Scale(domain=["Data hợp lệ", "Bills"],
                                        range=["#3182CE", "#E69F00"]),
                        legend=alt.Legend(orient="top", direction="horizontal", title=None)),
        tooltip=[alt.Tooltip("Nhóm tuổi:N"), alt.Tooltip("Chỉ số:N"),
                 alt.Tooltip("Giá trị:Q", format=",.2f")],
    ).properties(height=240, title="Data hợp lệ và Bills")

    chart["Giá trị nhãn"] = chart["Tỉ lệ chốt (%)"].map(lambda value: f"{value:g}%")
    rate_base = alt.Chart(chart)
    rate_chart = alt.layer(
        rate_base.mark_bar(size=23, cornerRadiusEnd=4, color="#2E8B57"),
        rate_base.mark_text(align="left", baseline="middle", dx=5, fontSize=10)
            .encode(text="Giá trị nhãn:N"),
    ).encode(
        x=alt.X("Tỉ lệ chốt (%):Q", title=None,
                scale=alt.Scale(domain=[0, max(1, float(chart["Tỉ lệ chốt (%)"].max()) * 1.25)]),
                axis=alt.Axis(grid=False, tickCount=4)),
        y=alt.Y("Nhóm ngắn:N", sort=list(short_names), title=None,
                axis=alt.Axis(labels=False, ticks=False)),
        tooltip=[
            alt.Tooltip("Nhóm tuổi:N"),
            alt.Tooltip("Data hợp lệ:Q", format=",.2f"),
            alt.Tooltip("Bills:Q", format=",.2f"),
            alt.Tooltip("Tỉ lệ chốt (%):Q", format=".2f"),
        ],
    ).properties(height=240, title="Tỉ lệ chốt")

    count_col, rate_col = st.columns([1.3, 1])
    with count_col:
        st.altair_chart(count_chart, width="stretch")
    with rate_col:
        st.altair_chart(rate_chart, width="stretch")
    st.caption("Rê chuột để xem đủ số liệu. Tỉ lệ chốt = Bills / Data hợp lệ; Data Không Gọi được xem riêng.")


def render_report_5(results_5, selected_sessions=None, repository=None):
    """
    Hiển thị Báo cáo 5: Truyền Thông (Facebook & Google × Độ Tuổi).
    Gồm Facebook, Google, Tổng Facebook + Google và bảng Facebook Data Không Gọi tách riêng.
    Tích hợp form nhập Tổng chi phí theo đợt × kênh × TC lưu vào Supabase.
    """
    if not isinstance(results_5, dict):
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return

    if repository is None:
        repository = get_repository()

    # 1. Xác định các đợt hiệu lực
    unique_dots = sorted(list(dict.fromkeys(str(d) for d in (selected_sessions or []) if d is not None)))
    if not unique_dots:
        unique_dots = ["Tất cả đợt"]

    # 2. Tự động tải dữ liệu chi phí đã lưu từ Supabase nếu chưa có trong phiên
    unloaded_dots = [d for d in unique_dots if get_session_entry(REPORT_5_CODE, d)["load_status"] == "unloaded"]
    if unloaded_dots and repository and repository.is_configured():
        try:
            latest_map = repository.load_latest_batch(REPORT_5_CODE, unloaded_dots)
            for d in unloaded_dots:
                rec = latest_map.get(d, {})
                set_loaded_baseline(REPORT_5_CODE, d, rec.get("version_no", 0), rec.get("metric_value", {}))
        except Exception as e:
            for d in unloaded_dots:
                mark_load_error(REPORT_5_CODE, d, str(e))
            st.warning(f"⚠️ Không thể tải dữ liệu chi phí đã lưu từ máy chủ: {e}. Đang sử dụng dữ liệu phiên.")

    # 3. Thanh tác vụ (Lưu dữ liệu & Tải lại)
    all_codes = get_all_r5_cost_codes()
    displayed_codes_by_dot = {d: all_codes for d in unique_dots}
    render_report_actions_bar(REPORT_5_CODE, unique_dots, displayed_codes_by_dot, repository=repository)

    # 4. Form ma trận nhập chi phí cho Facebook và Google theo TC
    with manual_input_expander("✏️ Bảng nhập chi phí truyền thông theo đợt (Facebook & Google)"):
        st.markdown(
            "<div style='font-size: 13px; color: #64748B; margin-bottom: 8px;'>"
            "Nhập chi phí thực tế cho từng kênh và TC theo từng đợt học thử (đơn vị: VNĐ). "
            "Chi phí Facebook áp dụng cho toàn bộ bảng Facebook (gồm Facebook thường, CV OFF và Sinh viên Offline); bảng Tổng Facebook + Google sẽ tự động cộng dồn chi phí tương ứng."
            "</div>",
            unsafe_allow_html=True
        )
        fb_manual_df, fb_hash = render_dot_metric_matrix_inputs(
            title="1. Chi phí Facebook (gồm Sinh viên Offline) theo TC (VNĐ)",
            state_key="report_5_fb_cost_manual",
            unique_dots=unique_dots,
            column_labels=REPORT_5_TC_ROWS,
            report_code=REPORT_5_CODE,
            input_code_factory=lambda tc: get_r5_cost_code("facebook", tc),
            value_column="Chi phí",
            key_prefix="r5_cost_fb",
            step=100000,
            number_format="%d",
        )
        gg_manual_df, gg_hash = render_dot_metric_matrix_inputs(
            title="2. Chi phí Google theo TC (VNĐ)",
            state_key="report_5_gg_cost_manual",
            unique_dots=unique_dots,
            column_labels=REPORT_5_TC_ROWS,
            report_code=REPORT_5_CODE,
            input_code_factory=lambda tc: get_r5_cost_code("google", tc),
            value_column="Chi phí",
            key_prefix="r5_cost_gg",
            step=100000,
            number_format="%d",
        )

    manual_hash = f"{fb_hash}_{gg_hash}"

    # 5. Tổng hợp chi phí các đợt đang chọn và ghép vào kết quả Báo cáo 5
    drafts_by_dot = get_all_drafts_for_report(REPORT_5_CODE, unique_dots)
    cost_totals = aggregate_report_5_costs(drafts_by_dot, unique_dots)
    enriched_tables = apply_report_5_costs(results_5, cost_totals)

    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, #E8F5E9 0%, #E3F2FD 100%);
            border-left: 4px solid #2E7D32;
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 12px;
            font-size: 14px;
            line-height: 1.6;
        ">
            <b>📊 Báo cáo Truyền Thông: Facebook & Google theo Nhóm tuổi</b><br>
            &bull; Bảng <b>Facebook</b> gồm nguồn Facebook thường, Facebook CV OFF và Facebook Sinh viên Offline; bảng <b>Tổng Facebook + Google</b> cũng bao gồm phần Sinh viên Offline này.<br>
            &bull; <b>Facebook – Data Không Gọi</b> tổng hợp cả nguồn cũ có hậu tố <b>KOG1–KOG6</b> và nguồn mới bắt đầu bằng <b>ADS</b>, kết thúc <b>DATA KHÔNG GỌI KOG FB1–FB6</b>; tách khỏi ba bảng Facebook, Google và Tổng Facebook + Google; vẫn giữ trọng số nguồn 1/N.<br>
            &bull; Bảng Data Không Gọi chỉ có số liệu CRM (Data, Bills, sai số, độ tuổi), <b>không phân bổ chi phí</b> do chi phí hiện chỉ được nhập chung theo Facebook/Google × TC.<br>
            &bull; <b>Quy tắc cảnh báo màu tỉ lệ độ tuổi:</b> Báo đỏ khi Học sinh cấp 3, Phụ huynh đăng ký cho con cấp 2 - 3 &gt; 10%; Báo xanh khi Sinh viên, Người đi làm 22–35 tuổi &gt; 15%; Người đi làm 36–50 tuổi &gt; 30%.<br>
            &bull; Bảng hỗ trợ cuộn ngang để theo dõi toàn bộ các chỉ số chi tiết.
        </div>
        """,
        unsafe_allow_html=True,
    )

    tables_config = [
        ("#### I. Báo cáo Facebook", enriched_tables.get(REPORT_5_CHANNEL_FACEBOOK), f"grid_report_5_facebook_v4_{manual_hash}", True),
        ("#### II. Báo cáo Google", enriched_tables.get(REPORT_5_CHANNEL_GOOGLE), f"grid_report_5_google_v4_{manual_hash}", True),
        ("#### III. Báo cáo Tổng Facebook + Google", enriched_tables.get(REPORT_5_CHANNEL_TOTAL), f"grid_report_5_tong_v4_{manual_hash}", True),
        ("#### IV. Facebook – Data Không Gọi", enriched_tables.get(REPORT_5_CHANNEL_DATA_KHONG_GOI), f"grid_report_5_data_khong_goi_v2_{manual_hash}", False),
    ]

    all_empty = all(df is None or df.empty for _, df, _, _ in tables_config)
    if all_empty:
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return

    render_report_5_chart(enriched_tables)

    for title, df, key, include_costs in tables_config:
        st.markdown(title)
        if df is None or df.empty:
            st.warning("⚠️ Không có dữ liệu trong bảng này.")
            continue

        df_to_show = df.copy()
        gb = GridOptionsBuilder.from_dataframe(df_to_show)
        configure_report5_grid_columns(gb, include_costs=include_costs)

        time_val = df_to_show[FIELD_TIME].iloc[0] if len(df_to_show) > 0 else ""
        pinned_row = aggregate_report_5_rows(df_to_show, time_val, "📊 TỔNG CỘNG")

        render_aggrid_report(df_to_show, gb, pinned_row, key, fit_columns=False)

    # 6. Một nút download Excel chuyên biệt 4 sheet
    excel_sheets = []
    if enriched_tables.get(REPORT_5_CHANNEL_FACEBOOK) is not None and not enriched_tables[REPORT_5_CHANNEL_FACEBOOK].empty:
        excel_sheets.append(('BC5_Facebook', enriched_tables[REPORT_5_CHANNEL_FACEBOOK]))
    if enriched_tables.get(REPORT_5_CHANNEL_GOOGLE) is not None and not enriched_tables[REPORT_5_CHANNEL_GOOGLE].empty:
        excel_sheets.append(('BC5_Google', enriched_tables[REPORT_5_CHANNEL_GOOGLE]))
    if enriched_tables.get(REPORT_5_CHANNEL_TOTAL) is not None and not enriched_tables[REPORT_5_CHANNEL_TOTAL].empty:
        excel_sheets.append(('BC5_Tong_FB_GG', enriched_tables[REPORT_5_CHANNEL_TOTAL]))
    if enriched_tables.get(REPORT_5_CHANNEL_DATA_KHONG_GOI) is not None and not enriched_tables[REPORT_5_CHANNEL_DATA_KHONG_GOI].empty:
        excel_sheets.append(('BC5_FB_Data_Khong_Goi', enriched_tables[REPORT_5_CHANNEL_DATA_KHONG_GOI], False))

    if excel_sheets:
        render_report_5_excel_download(
            excel_sheets,
            file_name='Bao_cao_Truyen_Thong_FB_GG_Theo_Do_Tuoi.xlsx',
            button_label='📥 Tải xuống Báo cáo 5 (Excel)'
        )


def render_report_6(results_6):
    """Hiển thị BC6 MKT theo vị trí địa lý, tách Facebook / Google / Tổng."""
    st.subheader("Bản xem trước: Báo cáo MKT theo Vị trí địa lý")
    if not isinstance(results_6, dict):
        st.warning("⚠️ Không có dữ liệu để hiển thị.")
        return

    st.markdown(
        """
        <div style="background:linear-gradient(135deg,#E8F5E9 0%,#E3F2FD 100%);border-left:4px solid #2E7D32;
        border-radius:8px;padding:12px 16px;margin-bottom:12px;font-size:14px;line-height:1.6">
        <b>🗺️ Cách đọc Báo cáo 6</b><br>
        &bull; Hàng <b>Tỉnh/Thành phố</b> lấy từ <code>billing_address_street</code>, được chuẩn hóa khoảng trắng và cách viết hoa/thường; giá trị trống hiển thị <b>-</b>.<br>
        &bull; <b>Tỉ lệ vị trí</b> = SL của vị trí / Tổng SL của cùng TC trong cùng bảng.<br>
        &bull; <b>Tỉ lệ chốt</b> = Bills / SL; <b>% Bills</b> = Bills của vị trí / Tổng Bills của cùng TC.<br>
        &bull; Facebook và Google tách riêng; bảng Tổng cộng số lượng rồi tính lại tỷ lệ. Không gồm Sinh viên Offline.
        </div>
        """,
        unsafe_allow_html=True,
    )

    tables = [
        ("#### I. MKT Vị trí – Facebook", results_6.get(REPORT_6_CHANNEL_FACEBOOK), "grid_report_6_facebook_v2"),
        ("#### II. MKT Vị trí – Google", results_6.get(REPORT_6_CHANNEL_GOOGLE), "grid_report_6_google_v2"),
        ("#### III. MKT Vị trí – Tổng Facebook + Google", results_6.get(REPORT_6_CHANNEL_TOTAL), "grid_report_6_tong_v2"),
    ]
    for title, df, key in tables:
        st.markdown(title)
        if df is None or df.empty:
            st.warning("⚠️ Không có dữ liệu phù hợp trong bảng này.")
            continue
        df_to_show = df.copy()
        gb = GridOptionsBuilder.from_dataframe(df_to_show)
        configure_report6_grid_columns(gb)
        time_val = df_to_show[REPORT_6_FIELD_TIME].iloc[0] if len(df_to_show) > 0 else ""
        pinned_row = aggregate_report_6_rows(df_to_show, time_val)
        render_aggrid_report(df_to_show, gb, pinned_row, key, fit_columns=False)

    excel_sheets = [
        ("BC6_Facebook", results_6.get(REPORT_6_CHANNEL_FACEBOOK)),
        ("BC6_Google", results_6.get(REPORT_6_CHANNEL_GOOGLE)),
        ("BC6_Tong_FB_GG", results_6.get(REPORT_6_CHANNEL_TOTAL)),
    ]
    excel_sheets = [(name, df) for name, df in excel_sheets if df is not None and not df.empty]
    if excel_sheets:
        render_report_6_excel_download(
            excel_sheets,
            file_name="Bao_cao_MKT_Vi_tri_dia_ly.xlsx",
            button_label="📥 Tải xuống Báo cáo 6 (Excel)",
        )
