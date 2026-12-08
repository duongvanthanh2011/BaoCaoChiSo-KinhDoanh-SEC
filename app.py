"""
app.py — File chính (Streamlit Entry Point)
Điều phối luồng: cấu hình → tải danh mục → form bộ lọc → gọi API → xử lý dữ liệu → hiển thị báo cáo.

Chạy: streamlit run app.py
"""

import streamlit as st
import hashlib
import json

# Import các module nội bộ
from config import get_api_key, get_url_base, get_headers
from api_client import get_account_types, get_account_sources, get_users, fetch_accounts_with_progress
from data_processing import expand_source_ids, build_filtering_conditions, transform_dataframe, build_department_options, build_user_ids_by_departments
from reports import render_report_1, render_report_2, render_report_3, render_report_4, render_report_5, render_report_6
from time_utils import get_vn_now, format_fetch_time
from manual_input_repository import get_repository
from report_calculations import get_cached_base_reports, REPORT_1_TVTS1_DEPARTMENT_IDS

# ==========================================
# KHỞI TẠO CẤU HÌNH
# ==========================================
API_KEY = get_api_key()
URL_BASE = get_url_base()
HEADERS = get_headers(API_KEY)

# Tải trước dữ liệu danh mục để đưa vào bộ lọc (có cache 10 phút)
account_types_list = get_account_types(API_KEY, URL_BASE)
account_sources_list = get_account_sources(API_KEY, URL_BASE)
users_list = get_users(API_KEY, URL_BASE)

# Cấu hình giao diện rộng rãi
st.set_page_config(page_title="Tổng hợp Báo cáo Học viên", layout="wide")
st.title("📊 Tổng hợp & Phân tích Dữ liệu Học viên - CVHT")

# ==========================================
# KHỞI TẠO SESSION STATE
# ==========================================
if "raw_df" not in st.session_state:
    st.session_state["raw_df"] = None
if "filtered_src_ids" not in st.session_state:
    st.session_state["filtered_src_ids"] = []
if "filtered_type_ids" not in st.session_state:
    st.session_state["filtered_type_ids"] = []
if "fetch_time" not in st.session_state:
    st.session_state["fetch_time"] = ""
# Khóa trạng thái loading — ngăn người dùng nhấn nút nhiều lần
if "is_loading" not in st.session_state:
    st.session_state["is_loading"] = False
# Fetch key — hash của bộ lọc đã dùng, tránh tải lại cùng bộ lọc
if "last_fetch_key" not in st.session_state:
    st.session_state["last_fetch_key"] = ""
if "loaded_department_filter_active" not in st.session_state:
    st.session_state["loaded_department_filter_active"] = False
if "loaded_tvts1_department_ids" not in st.session_state:
    st.session_state["loaded_tvts1_department_ids"] = ()
if "loaded_tvts1_manager_ids" not in st.session_state:
    st.session_state["loaded_tvts1_manager_ids"] = ()

if not API_KEY:
    st.warning("⚠️ Chưa cấu hình `GETFLY_API_KEY` trong file `.env`. Hãy cấu hình để sử dụng đầy đủ chức năng.")

# ==========================================
# HÀM TIỆN ÍCH: TÍNH HASH BỘ LỌC
# ==========================================

def compute_fetch_key(selected_departments, selected_sources, selected_types, date_range, trial_date):
    """
    Tính hash key từ bộ lọc để xác định liệu dữ liệu đã tải có trùng với yêu cầu mới.
    Nếu key giống → skip API fetch, dùng dữ liệu đã có.
    """
    try:
        dept_ids = sorted([str(x.get("dept_id", "")) for x in selected_departments])
        src_ids = sorted([str(x.get("id", "")) for x in selected_sources])
        type_ids = sorted([str(x.get("id", "")) for x in selected_types])
        filters = {"dept": dept_ids, "src": src_ids, "type": type_ids}
        if trial_date is None:
            filters["date"] = str(date_range)
        else:
            filters["trial_date"] = trial_date.isoformat()
        composite = json.dumps(filters, sort_keys=True)
        return hashlib.md5(composite.encode()).hexdigest()
    except Exception:
        return ""


# ==========================================
# 1. GIAO DIỆN CHỌN BỘ LỌC (Lọc từ API)
# ==========================================
st.markdown("---")
st.subheader("🔍 Thiết lập tham số tải dữ liệu")
st.info("Chọn các điều kiện bên dưới để tối ưu lượng dữ liệu tải từ hệ thống. NẾU KHÔNG CHỌN BỘ LỌC THÆ DỮ LIỆU TRẢ VỀ RẤT LÂU")

# Sắp xếp các lựa chọn để hiển thị đẹp mắt
account_types_options = sorted(account_types_list, key=lambda x: x.get("account_type_name") or "")
account_sources_options = sorted(account_sources_list, key=lambda x: x.get("lft") or 0)
users_options = sorted(users_list, key=lambda x: x.get("contact_name") or "")
department_options = build_department_options(users_list)

# Các bộ lọc cập nhật ngay trên giao diện. Chỉ tải dữ liệu khi bấm nút.
with st.container(border=True):
    col1, col2 = st.columns(2)

    with col1:
        selected_departments = st.multiselect(
            "Phòng ban",
            options=department_options,
            format_func=lambda x: x["dept_name"],
            help="Chọn một hoặc nhiều phòng ban. Để trống để tải tất cả."
        )
        trial_date = st.date_input(
            "Ngày đợt học thử",
            value=None,
            format="DD/MM/YYYY",
            key="trial_date",
            help="Khi chọn đợt học thử, hệ thống bỏ qua khoảng ngày tạo.",
        )
        today = get_vn_now().date()
        first_day_of_month = today.replace(day=1)
        date_range = st.date_input(
            "Khoảng ngày tạo (Created_at)",
            [first_day_of_month, today],
            key="created_date_range",
            disabled=trial_date is not None,
        )

    with col2:
        selected_sources = st.multiselect(
            "Nguồn khách hàng",
            options=account_sources_options,
            format_func=lambda x: ("— " * max(0, (x.get("lvl", 1) - 1))) + x.get("source_name", ""),
            help="Chọn nguồn cha sẽ tự động bao gồm tất cả nguồn con. Để trống để tải tất cả."
        )
        selected_types = st.multiselect(
            "Nhóm khách hàng",
            options=account_types_options,
            format_func=lambda x: x.get("account_type_name"),
            help="Chọn một hoặc nhiều nhóm khách hàng. Để trống để tải tất cả."
        )

    # Vô hiệu hóa nút submit khi đang loading — ngăn nhấn nhiều lần
    is_currently_loading = st.session_state.get("is_loading", False)
    submitted = st.button(
        "🚀 Tải dữ liệu & Tạo báo cáo",
        disabled=is_currently_loading
    )

# Hiển thị cảnh báo nếu đang loading
if is_currently_loading:
    st.warning("⏳ Đang tải dữ liệu... Vui lòng đợi hoàn thành trước khi nhấn lại.")

# ==========================================
# 2. XỬ LÝ GỌI API & CHUẨN BỊ DỮ LIỆU
# ==========================================
if submitted and not is_currently_loading:
    if not API_KEY:
        st.error("Chưa cấu hình GETFLY_API_KEY trong file .env")
        st.stop()

    # Tính hash key của bộ lọc hiện tại
    current_fetch_key = compute_fetch_key(
        selected_departments, selected_sources, selected_types, date_range, trial_date
    )
    last_fetch_key = st.session_state.get("last_fetch_key", "")
    tvts1_departments = [
        item for item in selected_departments
        if str(item.get("dept_id")) in {str(dept_id) for dept_id in REPORT_1_TVTS1_DEPARTMENT_IDS}
    ]
    tvts1_department_ids = tuple(sorted({int(item["dept_id"]) for item in tvts1_departments}))
    tvts1_manager_ids = tuple(build_user_ids_by_departments(tvts1_departments, users_list))
    department_filter_active = bool(selected_departments)

    # Nếu cùng bộ lọc → dữ liệu đã có, skip API fetch
    if current_fetch_key == last_fetch_key and st.session_state["raw_df"] is not None:
        st.info("✅ Dữ liệu với cùng bộ lọc đã được tải trước đó. Sử dụng dữ liệu hiện có.")
        st.session_state["loaded_department_filter_active"] = department_filter_active
        st.session_state["loaded_tvts1_department_ids"] = tvts1_department_ids
        st.session_state["loaded_tvts1_manager_ids"] = tvts1_manager_ids
    else:
        # Đánh dấu trạng thái loading — ngăn người dùng nhấn lại trong lúc đang xử lý
        st.session_state["is_loading"] = True

        try:
            # 2.1. Mở rộng nguồn con và xây dựng bộ lọc
            src_ids = expand_source_ids(selected_sources, account_sources_list)
            type_ids = [int(x["id"]) for x in selected_types if "id" in x]
            manager_ids = build_user_ids_by_departments(selected_departments, users_list)

            filtering_conditions = build_filtering_conditions(
                manager_ids, src_ids, type_ids, date_range, trial_date=trial_date
            )

            # 2.2. Gọi API lấy dữ liệu (với progress bar real-time & retry)
            all_records, error_msg = fetch_accounts_with_progress(HEADERS, URL_BASE, filtering_conditions)

            if error_msg:
                st.error(error_msg)
                # Không dùng st.stop() ở đây — dùng finally để reset is_loading
                st.session_state["is_loading"] = False
                st.stop()

            if not all_records:
                st.warning(f"Không tìm thấy dữ liệu nào phù hợp với bộ lọc.\n\nBộ lọc gửi đi: `{filtering_conditions}`")
                st.session_state["is_loading"] = False
                st.stop()

            # 2.3. Chuyển đổi và biến đổi dữ liệu
            import pandas as pd
            df = pd.DataFrame(all_records)
            df = transform_dataframe(df, src_ids, type_ids, account_types_list, users_list)

            st.session_state["raw_df"] = df
            st.session_state["raw_revision"] = st.session_state.get("raw_revision", 0) + 1
            st.session_state["fetch_time"] = format_fetch_time()
            st.session_state["filtered_src_ids"] = src_ids
            st.session_state["filtered_type_ids"] = type_ids
            st.session_state["last_fetch_key"] = current_fetch_key
            st.session_state["loaded_department_filter_active"] = department_filter_active
            st.session_state["loaded_tvts1_department_ids"] = tvts1_department_ids
            st.session_state["loaded_tvts1_manager_ids"] = tvts1_manager_ids
            st.success(f"Đã tải thành công {len(df)} bản ghi từ hệ thống.")

        except Exception as e:
            st.error(f"❌ Lỗi không mong muốn trong quá trình xử lý: {e}")
            st.session_state["is_loading"] = False
            st.stop()

        # Hoàn thành — bỏ khóa loading (dùng finally pattern)
        st.session_state["is_loading"] = False

# ==========================================
# 3. HIỂN THỊ BÁO CÁO & BỘ LỌC SAU KHI TẢI DỮ LIỆU
# ==========================================
if st.session_state["raw_df"] is not None:
    df_raw = st.session_state["raw_df"]

    st.markdown("---")
    st.subheader("⚙️ Bộ lọc báo cáo (Sau khi tải dữ liệu)")

    # Lấy danh sách đợt học thử duy nhất từ dữ liệu đã tải
    unique_sessions = sorted([str(x) for x in df_raw["ĐỢT HỌC THỬ"].unique() if x is not None])

    selected_sessions = st.multiselect(
        "Lọc theo Đợt học thử",
        options=unique_sessions,
        default=unique_sessions,
        help="Chọn một hoặc nhiều đợt học thử để tính toán lại báo cáo bên dưới."
    )

    # Cache riêng từng phiên, làm mới khi tải CRM hoặc đổi đợt.
    with st.spinner("Đang tự động xử lý các luồng báo cáo..."):
        result, result_2, result_3, result_4, result_5, result_6, result_1_tvts1, result_1_ctd = get_cached_base_reports(
            df_raw,
            selected_sessions,
            st.session_state.get("raw_revision", 0),
            department_filter_active=st.session_state.get("loaded_department_filter_active", False),
            tvts1_manager_ids=st.session_state.get("loaded_tvts1_manager_ids", ()),
        )

    st.success("Tạo báo cáo thành công!")

    # Hiển thị báo cáo trong 6 tab
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Báo cáo 1: Theo Đợt học thử & Người phụ trách",
        "🌐 Báo cáo 2: Theo Nguồn khách hàng & Nhóm",
        "👥 Báo cáo 3: Thống kê theo Nguồn & Độ Tuổi",
        "📡 Báo cáo 4: Nguồn Onl/Off & Bill cọc",
        "📊 Báo cáo 5: Truyền Thông (Nguồn × Độ Tuổi)",
        "🌍 Báo cáo 6: MKT theo Vị trí địa lý",
    ])

    repo = get_repository()

    with tab1:
        render_report_1(
            result,
            repository=repo,
            tvts1_result=result_1_tvts1,
            tvts1_filter_active=st.session_state.get("loaded_department_filter_active", False),
            tvts1_department_ids=st.session_state.get("loaded_tvts1_department_ids", ()),
            ctd_result=result_1_ctd,
        )

    with tab2:
        render_report_2(result_2, repository=repo)

    with tab3:
        render_report_3(result_3)

    with tab4:
        render_report_4(result_4)

    with tab5:
        effective_sessions = selected_sessions if selected_sessions else unique_sessions
        render_report_5(result_5, effective_sessions, repository=repo)

    with tab6:
        render_report_6(result_6)
