"""Trạng thái, công thức và ngưỡng KPI dùng riêng cho Báo cáo 1."""

REPORT_1_SCHEMA_VERSION = 11
GROUP_COLUMNS = ['ĐỢT HỌC THỬ', 'Phòng ban', 'Người phụ trách']
IDENTITY_COLUMNS = ['Thời gian xuất data', *GROUP_COLUMNS]
TOTAL_FIELD = 'Tổng data đã chia'
BASE_FIELD = 'Tổng data đã chia (trừ sai số, sai đối tượng)'

# Tổng gồm L1..L17 và L1.1 (57), không gồm L0 (1).
ASSIGNED_IDS = (16, 57, 39, 58, 23, 21, 59, 60, 15, 51, 6, 52, 32, 45, 22, 41, 44, 13)
INVALID_IDS = (22, 41)
BILL_RELATION_IDS = (15, 51, 6)  # L8 + L9 + L10 (Đã cọc chốt / Bills dùng chung toàn bộ báo cáo)
ERROR_RELATION_IDS = (45, 22, 41, 44)  # L13 + L14 + L15 + L16
ERROR_FIELD = 'Data sai số, sai đối tượng, SEC từ chối, TĐKTC'
NEGATIVE_ATTITUDE_FIELD = 'Data thái độ k tích cực'
NEGATIVE_ATTITUDE_RELATION_IDS = (45,)  # L13

# field, numerator IDs, target, yellow lower/upper bounds, direction
KPI_SPECS = (
    ('Chưa gọi CVHT', (16,), '0%', 0, 0, 'zero'),
    ('Đang trao đổi', (23, 21, 59, 60, 15, 51, 6), '60% (±5%)', 55, 60, 'higher'),
    ('Tiềm năng trước học thử', (21, 59, 60, 15, 51, 6), '30% (±5%)', 25, 30, 'higher'),
    ('Tiềm năng sau học thử', (60, 15, 51, 6), '15% (±3%)', 12, 15, 'higher'),
    ('Đã cọc chốt', BILL_RELATION_IDS, '12% (±2%)', 10, 12, 'higher'),
    (ERROR_FIELD, ERROR_RELATION_IDS, '6%–8%', 6, 8, 'lower'),
)
RATIO_SPECS = (*KPI_SPECS, (NEGATIVE_ATTITUDE_FIELD, NEGATIVE_ATTITUDE_RELATION_IDS, None, None, None, None))
KPI_HEADERS = {
    field: f'{field}/ Tổng data chia trừ sai số, sai đối tượng'
    for field, *_ in RATIO_SPECS
}
KPI_HEADERS[ERROR_FIELD] = f'{ERROR_FIELD}/ Tổng data đã chia'
KPI_HEADERS[NEGATIVE_ATTITUDE_FIELD] = f'{NEGATIVE_ATTITUDE_FIELD} / {TOTAL_FIELD}'

# Bảng tổng hợp riêng cho 2 trạng thái chưa trao đổi (L2 - CTĐ1, L3 - CTĐ2).
CTD1_FIELD = 'L2 - CTĐ1'
CTD2_FIELD = 'L3 - CTĐ2'
CTD_SPECS = (
    (CTD1_FIELD, (39,), None, None, None, None),
    (CTD2_FIELD, (58,), None, None, None, None),
)
CTD_HEADERS = {
    field: f'{field}/ Tổng data chia trừ sai số, sai đối tượng'
    for field, *_ in CTD_SPECS
}

# Cột nhập tay và cột tỷ lệ tổng cọc theo đợt học thử
TRIAL_DEPOSIT_FIELD = 'Tổng cọc'
TRIAL_DEPOSIT_RATIO_FIELD = 'Tổng cọc buổi học thử/Tổng data đã chia (trừ sai số, sai đối tượng)'
OTHER_DEPOSIT_FIELD = 'Tổng cọc khác'
TRIAL_STUDENT_RATIO_FIELD = 'Tổng cọc học thử/Tổng data đã chia (trừ sai số, sai đối tượng)'
ADDITIONAL_BILL_FIELD = 'Số lượng bill thu thêm'
DATA_ORDER_FIELD = 'Data order'
ACTUAL_ORDER_RATIO_FIELD = 'Tỷ lệ data thực tế/data order'
TRIAL_DEPOSIT_VISIBLE_FIELD = '_r1_show_trial_deposit'
TRIAL_DEPOSIT_COLOR_SPEC = ('>18%', 16, 18, 'higher')
KPI_HEADERS[TRIAL_DEPOSIT_RATIO_FIELD] = TRIAL_DEPOSIT_RATIO_FIELD
KPI_HEADERS[TRIAL_STUDENT_RATIO_FIELD] = TRIAL_STUDENT_RATIO_FIELD

KPI_COLOR_HEX = {
    'green': 'ccffcc',
    'yellow': 'fff2cc',
    'red': 'ffcccc',
}


def count_field(field):
    return f'_r1_count_{field}'


COUNT_FIELDS = [TOTAL_FIELD, BASE_FIELD, *(count_field(s[0]) for s in RATIO_SPECS)]
DISPLAY_COLUMNS = [
    *IDENTITY_COLUMNS, TOTAL_FIELD, BASE_FIELD, ERROR_FIELD, NEGATIVE_ATTITUDE_FIELD,
    *(s[0] for s in KPI_SPECS if s[0] != ERROR_FIELD),
    TRIAL_DEPOSIT_RATIO_FIELD,
    TRIAL_STUDENT_RATIO_FIELD,
    ADDITIONAL_BILL_FIELD,
    ACTUAL_ORDER_RATIO_FIELD,
]
ALL_COLUMNS = [
    *DISPLAY_COLUMNS,
    *(count_field(s[0]) for s in RATIO_SPECS),
    TRIAL_DEPOSIT_FIELD,
    OTHER_DEPOSIT_FIELD,
    DATA_ORDER_FIELD,
    TRIAL_DEPOSIT_VISIBLE_FIELD,
]
CTD_COUNT_FIELDS = [BASE_FIELD, *(count_field(s[0]) for s in CTD_SPECS)]
CTD_DISPLAY_COLUMNS = [*IDENTITY_COLUMNS, *(s[0] for s in CTD_SPECS)]
CTD_ALL_COLUMNS = [*CTD_DISPLAY_COLUMNS, BASE_FIELD, *(count_field(s[0]) for s in CTD_SPECS)]


def kpi_denominator(field):
    """KPI sai số và L13 dùng tổng đã chia; các KPI còn lại dùng tổng hợp lệ."""
    return TOTAL_FIELD if field in (ERROR_FIELD, NEGATIVE_ATTITUDE_FIELD) else BASE_FIELD


def kpi_color(value, low, high, direction):
    if direction == 'zero':
        return KPI_COLOR_HEX['red'] if value > 0 else KPI_COLOR_HEX['green']
    if direction == 'higher':
        return (
            KPI_COLOR_HEX['green'] if value > high
            else KPI_COLOR_HEX['yellow'] if value >= low
            else KPI_COLOR_HEX['red']
        )
    return (
        KPI_COLOR_HEX['green'] if value < low
        else KPI_COLOR_HEX['yellow'] if value <= high
        else KPI_COLOR_HEX['red']
    )


def kpi_color_labels(low, high, direction):
    """Nhãn Xanh/Vàng/Đỏ tương ứng với cùng quy tắc dùng để tô ô."""
    if direction == 'zero':
        return ('0%', '—', '> 0%')
    if direction == 'higher':
        return (f'> {high}%', f'{low}% – {high}%', f'< {low}%')
    return (f'< {low}%', f'{low}% – {high}%', f'> {high}%')


def kpi_color_tooltip(target, low, high, direction):
    green, yellow, red = kpi_color_labels(low, high, direction)
    return f'Mục tiêu: {target}; Xanh: {green}; Vàng: {yellow}; Đỏ: {red}'


def calculate_ratio_percentages(frame, ratio_specs):
    """Tỷ lệ 0..100 theo danh sách specs; không có mẫu số hợp lệ thì để trống."""
    for field, *_ in ratio_specs:
        denominator = frame[kpi_denominator(field)].where(frame[kpi_denominator(field)] > 0)
        frame[field] = frame[count_field(field)] / denominator * 100
    return frame


def calculate_percentages(frame):
    """Tỷ lệ 0..100; không có mẫu số hợp lệ thì để trống, không đánh giá KPI."""
    calculate_ratio_percentages(frame, RATIO_SPECS)
    # Không còn L1 là đạt, kể cả nhóm không có data hợp lệ.
    field = KPI_SPECS[0][0]
    frame.loc[frame[count_field(field)] == 0, field] = 0.0
    return frame
