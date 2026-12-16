"""CSI-Public: Ứng dụng Vòng Chung kết — Giao diện Điều hành & Trình diễn (Hạng mục A1 + B3).

Đội Bunny Squad (AQ2026-163) · AI-Quantum Challenge 2026
Chạy cục bộ (ngoại tuyến): streamlit run app.py
"""
from __future__ import annotations

from collections import Counter
import html
import io
import re
from itertools import product
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core.phan_loai_va_csi import (
    du_doan_bang,
    giai_thich_mot_phan_anh,
    huan_luyen_mo_hinh_va_nap_cm,
    tinh_csi_cho_bang,
)
from core.xu_ly_du_lieu import (
    DANH_SACH_19_NHAN,
    _kiem_tra_nghi_con_ten,
    lam_sach_va_an_danh,
    nap_tep_phan_anh,
)
from core.xuat_bao_cao import tao_bao_cao_html

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
KET_QUA_DIR = ROOT / "ket_qua"

st.set_page_config(
    page_title="CSI-Public | Bunny Squad (Vòng Chung kết)",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# CSS ĐỒNG BỘ NHẬN DIỆN ĐIỀU HÀNH & TỐI ƯU MÁY CHIẾU (PHÓNG 150%)
# ==============================================================================
st.markdown(
    """
    <style>
    [data-testid="stElementToolbar"] { display: none !important; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    html, body, [class*="css"] { font-size: 16px; color: #0F172A; }

    /* Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, #1B365D 0%, #2B4C7E 100%);
        color: #FFFFFF;
        padding: 20px 26px;
        border-radius: 10px;
        margin-bottom: 18px;
        box-shadow: 0 4px 12px rgba(27, 54, 93, 0.14);
    }
    .hero-banner h1 {
        margin: 0 0 6px 0;
        font-size: 1.65rem;
        font-weight: 700;
        color: #FFFFFF;
        letter-spacing: 0.2px;
    }
    .hero-banner p {
        margin: 0;
        font-size: 0.96rem;
        color: #E2E8F0;
    }
    .status-pill {
        display: inline-block;
        margin-top: 10px;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        background: rgba(255, 255, 255, 0.16);
        color: #FFFFFF;
        border: 1px solid rgba(255, 255, 255, 0.3);
    }

    /* Styled KPI Cards */
    .kpi-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 5px solid var(--accent, #1B365D);
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.86rem;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }
    .kpi-value {
        font-size: 1.9rem;
        font-weight: 700;
        color: var(--accent, #1B365D);
        margin-top: 4px;
        line-height: 1.15;
    }
    .kpi-sub {
        font-size: 0.82rem;
        color: #64748B;
        margin-top: 4px;
    }

    /* Highlighted PII & Keyword Badges */
    .pii-tag {
        background: #FEF3C7;
        color: #92400E;
        padding: 1px 6px;
        border-radius: 4px;
        font-weight: 700;
        font-family: Consolas, monospace;
        font-size: 0.9em;
        border: 1px solid #FDE68A;
    }
    .kw-pos {
        background: #FEE2E2;
        color: #991B1B;
        padding: 1px 6px;
        border-radius: 4px;
        font-weight: 700;
        border-bottom: 2px solid #DC2626;
    }
    .kw-neg {
        background: #DBEAFE;
        color: #1E40AF;
        padding: 1px 6px;
        border-radius: 4px;
        font-weight: 600;
    }
    .sample-box {
        background: #FFFFFF;
        color: #0F172A;
        border: 1px solid #CBD5E1;
        border-left: 4px solid #1B365D;
        border-radius: 6px;
        padding: 12px 16px;
        margin-bottom: 10px;
        line-height: 1.55;
    }
    .qubo-card {
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        border-left: 5px solid #1B365D;
        border-radius: 8px;
        padding: 16px 20px;
        margin-top: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 1.02rem !important;
        font-weight: 600 !important;
        padding: 10px 16px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# CÁC HÀM TIỆN ÍCH HIỂN THỊ
# ==============================================================================
TEN_LY_DO_LOAI = {
    "trung_tuyet_doi": "Trùng lặp tuyệt đối",
    "trung_gan": "Trùng gần (Jaccard ≥ 0,85; ≤ 3 ngày — chỉ ghi nhận rà soát)",
    "rong": "Dòng rỗng / thiếu nội dung",
    "thu_nghiem": "Dòng thử nghiệm hệ thống",
    "ngoai_pham_vi_R14": "Ngoài phạm vi DVC / không đủ nội dung (R14)",
}

TEN_NHAN_PII = {
    "DIA_DANH": "Địa danh dưới cấp tỉnh [DIA_DANH]",
    "MA_HO_SO": "Mã hồ sơ / số biên nhận [MA_HO_SO]",
    "TEN": "Tên cá nhân / cán bộ [TEN]",
    "HO_TEN": "Họ tên người gửi [HO_TEN]",
    "DIA_CHI": "Địa chỉ chi tiết [DIA_CHI]",
    "SDT": "Số điện thoại [SDT]",
    "SO_DINH_DANH": "Số CCCD / định danh [SO_DINH_DANH]",
    "SO_THUA": "Số thửa đất [SO_THUA]",
    "SO_TO": "Số tờ bản đồ [SO_TO]",
    "MA_SO": "Mã BHXH / MST / STK [MA_SO]",
    "NGAY_SINH": "Ngày sinh [NGAY_SINH]",
    "SO_NHA": "Số nhà [SO_NHA]",
    "TRUONG": "Tên trường học [TRUONG]",
    "TEN_TRUONG": "Tên trường học [TEN_TRUONG]",
    "TEN_CONG_TY": "Tên công ty / HKD [TEN_CONG_TY]",
    "EMAIL": "Địa chỉ email [EMAIL]",
    "LOP": "Lớp học [LOP]",
    "BIEN_SO": "Biển số xe [BIEN_SO]",
    "DUONG_DAN_NGOAI": "Liên kết ngoài [DUONG_DAN_NGOAI]",
}

MAU_PHAN_ANH_B3 = {
    "Lỗi kỹ thuật Cổng / VssID": (
        "Tôi đăng nhập Cổng Dịch vụ công và ứng dụng VssID nhiều lần nhưng hệ thống liên tục báo lỗi xác thực OTP, "
        "không thể nộp hồ sơ bảo hiểm xã hội trực tuyến và không tra cứu được quá trình đóng."
    ),
    "Chậm giải quyết hồ sơ đất đai": (
        "Tôi đã nộp hồ sơ đăng ký biến động đất đai từ hơn 45 ngày trước nhưng đến nay đã quá hạn trả kết quả "
        "vẫn thấy trạng thái đang xử lý, không có thông báo lý do chậm trễ."
    ),
    "Kết hợp cả lỗi kỹ thuật & chậm trễ": (
        "Tôi nộp hồ sơ cấp đổi giấy tờ trên Cổng dịch vụ công bị lỗi hệ thống không tải được tệp đính kèm, "
        "sau khi nộp lại thì chờ hơn 20 ngày vẫn quá hạn chưa thấy trả kết quả."
    ),
}


def kpi_card_html(label: str, value: str, sub: str, accent: str = "#1B365D") -> str:
    return (
        f'<div class="kpi-card" style="--accent:{accent};">'
        f'  <div class="kpi-label">{html.escape(label)}</div>'
        f'  <div class="kpi-value">{html.escape(value)}</div>'
        f'  <div class="kpi-sub">{html.escape(sub)}</div>'
        f'</div>'
    )


def highlight_pii_tags(text: str) -> str:
    """Tô màu nổi bật các nhãn giữ chỗ [MA_HO_SO], [DIA_DANH], [SDT]... trong văn bản."""
    escaped = html.escape(str(text))
    return re.sub(
        r"(\[[A-Z_]{3,20}\])",
        r'<span class="pii-tag">\1</span>',
        escaped,
    )


def highlight_keywords_html(text: str, tu_tang_x: list[tuple[str, float]], tu_giam_x: list[tuple[str, float]]) -> str:
    """Tô sáng từ khóa đóng góp trực tiếp trên đoạn văn bản phản ánh."""
    escaped = html.escape(str(text))
    pos_words = sorted({w for w, _ in tu_tang_x if len(w) >= 2}, key=len, reverse=True)
    neg_words = sorted({w for w, _ in tu_giam_x if len(w) >= 2 and w not in pos_words}, key=len, reverse=True)

    replacements: list[tuple[str, str]] = []
    idx = 0

    for w in pos_words:
        pat = re.compile(rf"(?i)\b{re.escape(html.escape(w))}\b")
        def _sub_pos(m):
            nonlocal idx
            token = f"__KW_MARK_{idx}__"
            idx += 1
            replacements.append((token, f'<span class="kw-pos">{m.group(0)}</span>'))
            return token
        escaped = pat.sub(_sub_pos, escaped)

    for w in neg_words:
        pat = re.compile(rf"(?i)\b{re.escape(html.escape(w))}\b")
        def _sub_neg(m):
            nonlocal idx
            token = f"__KW_MARK_{idx}__"
            idx += 1
            replacements.append((token, f'<span class="kw-neg">{m.group(0)}</span>'))
            return token
        escaped = pat.sub(_sub_neg, escaped)

    for token, span_html in replacements:
        escaped = escaped.replace(token, span_html)
    return escaped


def phan_loai_muc_do(csi: float) -> str:
    if csi < 50:
        return "Báo động đỏ (<50)"
    if csi < 65:
        return "Cần ưu tiên (50–65)"
    return "Tương đối ổn định (≥65)"


def dich_luu_y_tin_cay(n_dong: int, raw_note: str) -> str:
    notes = []
    if n_dong < 30:
        notes.append(f"Ít phản ánh ({n_dong} lượt), điểm tham khảo")
    if "chạm biên" in str(raw_note).lower():
        notes.append("Lỗi tập trung lệch rõ về một phía")
    return "; ".join(notes) if notes else "Dữ liệu đủ độ tin cậy"


@st.cache_resource(show_spinner="Đang nạp mô hình phân loại KN3, KN4...")
def load_models_and_cm():
    return huan_luyen_mo_hinh_va_nap_cm(ROOT)


@st.cache_data(show_spinner="Đang đọc dữ liệu chuẩn v5.3...")
def load_default_v53():
    f_v53 = DATA_DIR / "CSI_Public_v5.3_cong_bo_chuan.xlsx"
    f_csi = KET_QUA_DIR / "csi_theo_linh_vuc_v5_3.csv"
    df_all = pd.read_excel(f_v53, sheet_name="du_lieu")
    df_kept = df_all[
        df_all["giu_lai"].astype(str).str.strip().str.upper().isin(["CÓ", "CO", "1", "TRUE"])
    ].copy()
    df_kept = df_kept.rename(
        columns={"tieu_de_an_danh": "tieu_de", "noi_dung_an_danh": "noi_dung", "ngay_phan_anh": "ngay_gui"}
    )
    df_kept["text_nfc"] = (
        df_kept["tieu_de"].fillna("").astype(str) + " - " + df_kept["noi_dung"].fillna("").astype(str)
    )

    tk_loai = {
        "tong_dau_vao": len(df_all),
        "tong_giu_lai": len(df_kept),
        "tong_loai": len(df_all) - len(df_kept),
        "chi_tiet": {
            "trung_tuyet_doi": 10,
            "trung_gan": 8,
            "rong": 4,
            "thu_nghiem": 1,
            "ngoai_pham_vi_R14": 15,
        },
    }
    pii_counter: Counter = Counter()
    for col in ("tieu_de_an_danh", "noi_dung_an_danh"):
        if col in df_all.columns:
            for val in df_all[col].fillna("").astype(str):
                for tag in DANH_SACH_19_NHAN:
                    c_tag = len(re.findall(rf"\[{tag}\]", val))
                    if c_tag:
                        pii_counter[tag] += c_tag

    danh_sach_nghi_sot = []
    for i, r in df_kept.reset_index(drop=True).iterrows():
        cum_nghi = _kiem_tra_nghi_con_ten(f"{r.get('tieu_de', '')} {r.get('noi_dung', '')}")
        if cum_nghi:
            danh_sach_nghi_sot.append({
                "dong": int(i + 1),
                "id": str(r["id"]) if "id" in df_kept.columns else f"Dòng {i + 1}",
                "cum_nghi_ten": cum_nghi,
                "trich_doan": str(r.get("noi_dung", ""))[:160] + ("..." if len(str(r.get("noi_dung", ""))) > 160 else ""),
            })

    theo_loai = {k: int(v) for k, v in pii_counter.most_common() if v > 0}
    tk_ad = {
        "tong_luot_thay": int(sum(theo_loai.values())),
        "theo_loai": theo_loai,
        "so_dong_nghi_con_ten": len(danh_sach_nghi_sot),
        "danh_sach_nghi_con_ten": danh_sach_nghi_sot,
    }
    df_csi = pd.read_csv(f_csi, encoding="utf-8-sig") if f_csi.exists() else pd.DataFrame()
    if not df_csi.empty and "ghi_chu" in df_csi.columns:
        df_csi["ghi_chu"] = df_csi["ghi_chu"].fillna("")
    return df_kept.reset_index(drop=True), tk_loai, tk_ad, df_csi


def vet_can_qubo(loi_ich: list[int], chi_phi: list[int], ngan_sach: int):
    tot_nhat, hop_le = None, 0
    for x in product([0, 1], repeat=len(loi_ich)):
        cp = sum(c * xi for c, xi in zip(chi_phi, x))
        if cp <= ngan_sach:
            hop_le += 1
            li = sum(b * xi for b, xi in zip(loi_ich, x))
            if tot_nhat is None or li > tot_nhat[0]:
                tot_nhat = (li, cp, x)
    return tot_nhat, hop_le


# ==============================================================================
# NẠP MÔ HÌNH & THANH BÊN (SIDEBAR)
# ==============================================================================
try:
    models, cm_info = load_models_and_cm()
except ValueError as e:
    st.error(str(e))
    st.stop()

with st.sidebar:
    st.markdown("### CSI-Public")
    st.caption("Đội Bunny Squad · AQ2026-163\nAI-Quantum Challenge 2026 · Vòng Chung kết")
    st.divider()

    che_do = st.radio(
        "Nguồn dữ liệu phân tích:",
        ["Tải tệp phản ánh mới (.xlsx / .csv)", "Dữ liệu chuẩn công bố v5.3 (962 dòng)"],
        index=0,
    )

    uploaded_file = None
    if che_do.startswith("Tải tệp"):
        uploaded_file = st.file_uploader(
            "Nạp tệp phản ánh (chỉ dùng dữ liệu đã ẩn danh hoặc dữ liệu giả lập khi thử nghiệm)",
            type=["xlsx", "csv"],
            help="Yêu cầu 3 cột bắt buộc: tieu_de (Tiêu đề), noi_dung (Nội dung), ngay_phan_anh (Ngày phản ánh). Không nạp tệp chứa PII thật lên bản công khai.",
        )
        tep_mau_csv = (
            "tieu_de,noi_dung,ngay_phan_anh\n"
            "Lỗi đăng nhập Cổng Dịch vụ công,Tôi đăng nhập Cổng Dịch vụ công nhưng hệ thống liên tục báo lỗi xác thực OTP không thể nộp hồ sơ trực tuyến.,01/12/2026\n"
            "Chậm giải quyết hồ sơ đất đai,Tôi nộp hồ sơ đăng ký biến động đất đai từ hơn 40 ngày trước đến nay đã quá hạn trả kết quả vẫn đang xử lý.,02/12/2026\n"
        ).encode("utf-8-sig")
        st.download_button(
            label="Tải tệp mẫu (.csv)",
            data=tep_mau_csv,
            file_name="tep_mau_phan_anh_CSI_Public.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ==============================================================================
# XỬ LÝ DỮ LIỆU CHUNG (BƯỚC 1 -> 2 -> 3 -> 4)
# ==============================================================================
ten_nguon = "CSI_Public_v5.3_cong_bo_chuan.xlsx (bản chuẩn)"
da_nap_moi = False

thoi_gian_buoc: dict[str, float] = {}
if che_do.startswith("Tải tệp") and uploaded_file is not None:
    try:
        import time as _time
        with st.spinner("Đang chạy trọn luồng Bước 1–4: Nạp tệp → Ẩn danh → Phân loại AI → Tính CSI..."):
            _t0 = _time.perf_counter()
            df_tho = nap_tep_phan_anh(uploaded_file)
            _t1 = _time.perf_counter()
            df_sach, tk_loai, tk_ad = lam_sach_va_an_danh(df_tho)
            _t2 = _time.perf_counter()
            df_pred = du_doan_bang(df_sach, models, root_dir=ROOT)
            _t3 = _time.perf_counter()
            df_csi = tinh_csi_cho_bang(df_pred, cm_info, so_lan_bootstrap=2000, seed=42)
            _t4 = _time.perf_counter()
            thoi_gian_buoc = {
                "B1_nap_tep": round(_t1 - _t0, 3),
                "B2_lam_sach_an_danh": round(_t2 - _t1, 3),
                "B3_phan_loai_AI": round(_t3 - _t2, 3),
                "B4_tinh_CSI_bootstrap": round(_t4 - _t3, 3),
                "tong": round(_t4 - _t0, 3),
            }
            ten_nguon = uploaded_file.name
            da_nap_moi = True
    except ValueError as e:
        st.error(str(e))
        st.stop()
else:
    df_sach, tk_loai, tk_ad, df_csi_v53 = load_default_v53()
    df_pred = du_doan_bang(df_sach, models, root_dir=ROOT)
    df_csi = df_csi_v53 if not df_csi_v53.empty else tinh_csi_cho_bang(df_pred, cm_info)

with st.sidebar:
    st.divider()
    st.metric("Phản ánh hợp lệ", f"{tk_loai['tong_giu_lai']:,}".replace(",", "."))
    st.metric("Mục PII đã ẩn danh", f"{tk_ad['tong_luot_thay']:,}".replace(",", "."))
    st.caption(f"Dữ liệu: {ten_nguon}")
    st.caption(f"Mô hình: {cm_info.get('_nguon_mo_hinh', 'v5.3')}")

# ==============================================================================
# 1. HERO BANNER ĐẦU TRANG
# ==============================================================================
badge_text = (
    f"Đang phân tích tệp mới: {ten_nguon} ({tk_loai['tong_giu_lai']} dòng hợp lệ · Tổng thời gian: {str(thoi_gian_buoc.get('tong', 0)).replace('.', ',')} giây)"
    if da_nap_moi
    else f"Chế độ xem mẫu: Dữ liệu chuẩn v5.3 ({tk_loai['tong_giu_lai']} dòng hợp lệ)"
)
st.markdown(
    f"""
    <div class="hero-banner">
      <h1>CSI-Public · Hệ thống đo lường hài lòng dịch vụ công từ phản ánh người dân</h1>
      <p>Tự động ẩn danh dữ liệu cá nhân → Phân loại điểm nghẽn bằng AI → Tính chỉ số CSI có khoảng tin cậy → Tối ưu gói can thiệp QUBO → Xuất báo cáo lãnh đạo</p>
      <span class="status-pill">{html.escape(badge_text)}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# 5 TAB CHÍNH BÁM SÁT KỊCH BẢN DEMO 3 PHÚT
# ==============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Nạp tệp & Ẩn danh",
    "2. Chỉ số CSI & Cảnh báo",
    "3. Thử 1 phản ánh (B3)",
    "4. Tối ưu ngân sách (QUBO)",
    "5. Báo cáo Lãnh đạo",
])

# ------------------------------------------------------------------------------
# TAB 1: NẠP TỆP, ẨN DANH PII & PHÂN BỔ 8 LĨNH VỰC
# ------------------------------------------------------------------------------
with tab1:
    ty_le_giu = (tk_loai["tong_giu_lai"] / tk_loai["tong_dau_vao"] * 100) if tk_loai["tong_dau_vao"] else 0.0
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        kpi_card_html("Tổng tiếp nhận", f"{tk_loai['tong_dau_vao']:,}".replace(",", "."), "Dòng phản ánh đầu vào", "#1B365D"),
        unsafe_allow_html=True,
    )
    c2.markdown(
        kpi_card_html("Hợp lệ phân tích", f"{tk_loai['tong_giu_lai']:,}".replace(",", "."), f"Chiếm {ty_le_giu:.1f}% tổng nạp", "#15803D"),
        unsafe_allow_html=True,
    )
    c3.markdown(
        kpi_card_html("Đã lọc loại", f"{tk_loai['tong_loai']:,}".replace(",", "."), "Trùng lặp, rỗng, ngoài phạm vi", "#D97706"),
        unsafe_allow_html=True,
    )
    c4.markdown(
        kpi_card_html("Thông tin cá nhân đã ẩn", f"{tk_ad['tong_luot_thay']:,}".replace(",", "."), "19 loại nhãn (Luật 91/2025)", "#2563EB"),
        unsafe_allow_html=True,
    )

    if thoi_gian_buoc:
        st.caption(
            f"Thời gian thực thi từng bước: Bước 1 Nạp tệp = {str(thoi_gian_buoc['B1_nap_tep']).replace('.', ',')}s · "
            f"Bước 2 Làm sạch & ẩn danh = {str(thoi_gian_buoc['B2_lam_sach_an_danh']).replace('.', ',')}s · "
            f"Bước 3 Phân loại AI = {str(thoi_gian_buoc['B3_phan_loai_AI']).replace('.', ',')}s · "
            f"Bước 4 Tính CSI & Bootstrap = {str(thoi_gian_buoc['B4_tinh_CSI_bootstrap']).replace('.', ',')}s "
            f"(Tổng: {str(thoi_gian_buoc['tong']).replace('.', ',')} giây)."
        )
    st.write("")
    col_left, col_right = st.columns([1.15, 1.0], gap="large")

    with col_left:
        st.markdown("#### Phân bổ phản ánh theo 8 lĩnh vực thủ tục")
        if "nhom_thu_tuc" in df_sach.columns and not df_sach.empty:
            pb = df_sach["nhom_thu_tuc"].value_counts().reset_index()
            pb.columns = ["Lĩnh vực", "Số phản ánh"]
            chart_pb = (
                alt.Chart(pb)
                .mark_bar(color="#1B365D", cornerRadiusEnd=4)
                .encode(
                    x=alt.X("Số phản ánh:Q", title="Số lượng phản ánh hợp lệ"),
                    y=alt.Y("Lĩnh vực:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260, labelFontSize=12.5)),
                    tooltip=["Lĩnh vực", "Số phản ánh"],
                )
                .properties(height=310)
            )
            text_pb = chart_pb.mark_text(align="left", dx=5, color="#0F172A", fontWeight="bold").encode(
                text="Số phản ánh:Q"
            )
            st.altair_chart(chart_pb + text_pb, use_container_width=True)

    with col_right:
        st.markdown("#### Minh họa kết quả ẩn danh dữ liệu cá nhân")
        st.caption("Các thẻ màu vàng là thông tin định danh công dân đã được hệ thống tự động che trước khi đưa vào AI.")
        mau_co_tag = df_sach[df_sach["noi_dung"].astype(str).str.contains(r"\[[A-Z_]{3,20}\]", regex=True)].head(3)
        if mau_co_tag.empty:
            mau_co_tag = df_sach.head(2)
        for _, r in mau_co_tag.iterrows():
            td_hl = highlight_pii_tags(str(r.get("tieu_de", "")))
            nd_raw = str(r.get("noi_dung", ""))
            nd_short = nd_raw[:240] + ("..." if len(nd_raw) > 240 else "")
            nd_hl = highlight_pii_tags(nd_short)
            st.markdown(
                f'<div class="sample-box">'
                f'<b>{td_hl}</b><br/>'
                f'<span style="font-size:0.92rem; color:#334155;">{nd_hl}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

    with st.expander("Xem bảng chi tiết lý do loại dòng & thống kê nhãn ẩn danh", expanded=False):
        ca, cb = st.columns(2)
        with ca:
            st.markdown("**Chi tiết dòng bị lọc loại**")
            df_loai = pd.DataFrame(
                [{"Lý do lọc": TEN_LY_DO_LOAI.get(k, k), "Số dòng": v} for k, v in tk_loai["chi_tiet"].items()]
            )
            st.dataframe(df_loai, hide_index=True, use_container_width=True)
        with cb:
            st.markdown("**Thống kê theo loại nhãn ẩn danh**")
            df_pii = pd.DataFrame(
                [{"Loại thông tin đã che": TEN_NHAN_PII.get(k, k), "Số lượt": v} for k, v in tk_ad["theo_loai"].items()]
            )
            st.dataframe(df_pii, hide_index=True, use_container_width=True)

    ds_nghi = tk_ad.get("danh_sach_nghi_con_ten", [])
    with st.expander(f"Danh sách dòng nghi còn sót tên người cần rà soát ({len(ds_nghi)} dòng)", expanded=False):
        if ds_nghi:
            df_nghi = pd.DataFrame(ds_nghi)
            st.dataframe(df_nghi, hide_index=True, use_container_width=True)
            st.download_button(
                label=f"Tải danh sách nghi còn sót tên ({len(df_nghi)} dòng, .csv)",
                data=df_nghi.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
                file_name="danh_sach_nghi_sot_ten_CSI_Public.csv",
                mime="text/csv",
            )
        else:
            st.caption("Không phát hiện dòng nào nghi còn sót tên người sau bước ẩn danh.")

    ds_trung_gan = tk_loai.get("danh_sach_nghi_trung_gan", [])
    with st.expander(f"Danh sách cặp nghi trùng gần cần người rà soát — Jaccard ≥ 0,85, ≤ 3 ngày ({len(ds_trung_gan)} cặp)", expanded=False):
        if ds_trung_gan:
            st.caption("Theo quy tắc chốt ngày 22/10, máy không tự động loại các cặp trùng gần; người rà đối chiếu chi tiết vụ việc trước khi quyết định.")
            st.dataframe(pd.DataFrame(ds_trung_gan), hide_index=True, use_container_width=True)
        else:
            st.caption("Không phát hiện cặp phản ánh nào nghi trùng gần.")

    st.markdown(f"**Xuất toàn bộ bảng dữ liệu sạch sau ẩn danh ({len(df_sach)} dòng)**")
    cols_export = [
        c for c in ["id", "ngay_phan_anh", "ngay_gui", "nhom_thu_tuc", "tieu_de", "noi_dung", "nghi_con_ten"]
        if c in df_sach.columns
    ]
    df_export = df_sach[cols_export] if cols_export else df_sach
    buf_xlsx = io.BytesIO()
    with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
        df_export.to_excel(writer, index=False, sheet_name="du_lieu_sach")

    ce1, ce2 = st.columns(2)
    with ce1:
        st.download_button(
            label=f"Tải toàn bộ bảng sạch ({len(df_export)} dòng, .csv)",
            data=df_export.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
            file_name="du_lieu_sach_CSI_Public.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with ce2:
        st.download_button(
            label=f"Tải toàn bộ bảng sạch ({len(df_export)} dòng, .xlsx)",
            data=buf_xlsx.getvalue(),
            file_name="du_lieu_sach_CSI_Public.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with st.expander(f"Xem trước 15 / {len(df_sach)} dòng dữ liệu sạch đầu tiên", expanded=False):
        cols_view = [c for c in ["ngay_phan_anh", "ngay_gui", "nhom_thu_tuc", "tieu_de", "noi_dung"] if c in df_sach.columns]
        st.dataframe(df_sach[cols_view].head(15), hide_index=True, use_container_width=True)

# ------------------------------------------------------------------------------
# TAB 2: CHỈ SỐ CSI PHÂN MÀU CẢNH BÁO & SOI PHẢN ÁNH ĐIỂN HÌNH
# ------------------------------------------------------------------------------
with tab2:
    if df_csi.empty:
        st.warning("Không đủ dữ liệu để tính chỉ số CSI.")
    else:
        d_plot = df_csi.sort_values("CSI", ascending=True).reset_index(drop=True)
        d_plot["Mức độ"] = d_plot["CSI"].apply(phan_loai_muc_do)
        tong_n = int(d_plot["N_j"].sum())
        csi_tb = float((d_plot["CSI"] * d_plot["N_j"]).sum() / tong_n) if tong_n else float(d_plot["CSI"].mean())
        min_row = d_plot.iloc[0]

        tong_nv = int(d_plot["so_nhan_vang"].sum()) if "so_nhan_vang" in d_plot.columns else 0
        if tong_nv > 0:
            st.info(
                f"**Chế độ tính CSI — Trường hợp (a):** Có ghép **{tong_nv} dòng nhãn người gán** (nhãn vàng chốt), "
                "kết hợp mô hình phân loại và hiệu chỉnh sai số Forman (2008) cho phần dòng chưa nhãn."
            )
        else:
            st.info(
                "**Chế độ tính CSI — Trường hợp (b):** Tệp mới không có nhãn người gán ($n_{\\text{vàng}} = 0$), "
                "tính hoàn toàn từ mô hình phân loại kết hợp hiệu chỉnh sai số Forman (2008)."
            )
        st.error(
            f"**Cảnh báo trọng tâm:** Lĩnh vực có mức độ hài lòng thấp nhất là **{min_row['linh_vuc']}** "
            f"(đạt **{min_row['CSI']:.1f}/100 điểm**; biên độ 95%: {min_row['can_duoi']:.0f} – {min_row['can_tren']:.0f} điểm; "
            f"lỗi kỹ thuật {min_row['s_KN3']*100:.1f}%, chậm xử lý {min_row['s_KN4']*100:.1f}%)."
        )

        st.markdown("#### Biểu đồ điểm hài lòng CSI theo lĩnh vực (phân màu theo mức độ rủi ro)")
        color_scale = alt.Scale(
            domain=["Báo động đỏ (<50)", "Cần ưu tiên (50–65)", "Tương đối ổn định (≥65)"],
            range=["#DC2626", "#D97706", "#1B365D"],
        )
        nen = alt.Chart(d_plot).encode(
            y=alt.Y(
                "linh_vuc:N",
                sort=list(d_plot["linh_vuc"]),
                title=None,
                axis=alt.Axis(labelLimit=300, labelFontSize=13),
            )
        )
        cot = nen.mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("CSI:Q", scale=alt.Scale(domain=[0, 100]), title="Điểm hài lòng CSI (0 – 100, càng cao càng tốt)"),
            color=alt.Color("Mức độ:N", scale=color_scale, legend=alt.Legend(orient="top", title=None)),
            tooltip=[
                alt.Tooltip("linh_vuc:N", title="Lĩnh vực"),
                alt.Tooltip("N_j:Q", title="Số phản ánh"),
                alt.Tooltip("CSI:Q", title="Điểm CSI", format=".1f"),
                alt.Tooltip("can_duoi:Q", title="Cận dưới 95%", format=".1f"),
                alt.Tooltip("can_tren:Q", title="Cận trên 95%", format=".1f"),
            ],
        )
        khoang = nen.mark_rule(color="#0F172A", size=2.5).encode(x="can_duoi:Q", x2="can_tren:Q")
        diem_text = nen.mark_text(align="left", dx=6, color="#0F172A", fontWeight="bold").encode(
            x="can_tren:Q",
            text=alt.Text("CSI:Q", format=".1f"),
        )
        mean_df = pd.DataFrame({"csi_tb": [csi_tb], "label": [f"Bình quân toàn kỳ: {csi_tb:.1f}"]})
        duong_tb = alt.Chart(mean_df).mark_rule(color="#475569", strokeDash=[6, 4], size=2).encode(x="csi_tb:Q")
        st.altair_chart((cot + khoang + diem_text + duong_tb).properties(height=360), use_container_width=True)
        st.caption(
            f"Đường nét đứt là điểm bình quân toàn kỳ ({csi_tb:.1f}/100). Thanh đen là biên độ dao động 95% (Bootstrap 2.000 lần). "
            "Do biên độ giữa các lĩnh vực có thể chồng lấn, chỉ số dùng làm tín hiệu cảnh báo sớm, không dùng xếp hạng cứng."
        )

        st.markdown("#### Bảng tổng hợp điều hành theo lĩnh vực")
        bang_hien = pd.DataFrame({
            "Lĩnh vực thủ tục": d_plot["linh_vuc"],
            "Số phản ánh": d_plot["N_j"],
            "Lỗi kỹ thuật": d_plot["s_KN3"].map(lambda x: f"{x*100:.1f}%"),
            "Chậm xử lý": d_plot["s_KN4"].map(lambda x: f"{x*100:.1f}%"),
            "Điểm CSI": d_plot["CSI"].map(lambda x: f"{x:.1f}"),
            "Mức độ": d_plot["Mức độ"],
            "Biên độ 95%": [f"{a:.0f} – {b:.0f}" for a, b in zip(d_plot["can_duoi"], d_plot["can_tren"])],
            "Lưu ý độ tin cậy": [
                dich_luu_y_tin_cay(int(n), str(g)) for n, g in zip(d_plot["N_j"], d_plot["ghi_chu"])
            ],
        })
        st.dataframe(bang_hien, hide_index=True, use_container_width=True)

        st.divider()
        st.markdown("#### Soi nhanh 3 phản ánh điển hình & từ khóa khiến AI cảnh báo")
        ds_lv = list(d_plot["linh_vuc"])
        lv_chon = st.selectbox("Chọn lĩnh vực cần kiểm tra thực tế:", ds_lv, index=0)
        sub_lv = df_pred[df_pred["nhom_thu_tuc"] == lv_chon].copy()
        sub_x = sub_lv[(sub_lv["KN3_du_doan"] == 1) | (sub_lv["KN4_du_doan"] == 1)].head(3)
        if sub_x.empty:
            sub_x = sub_lv.head(3)

        for i, (_, r) in enumerate(sub_x.iterrows(), 1):
            gt = giai_thich_mot_phan_anh(r["text_nfc"], models, top_k=4)
            all_pos = gt["KN3"]["tu_tang_X"] + gt["KN4"]["tu_tang_X"]
            nd_short = str(r["noi_dung"])[:320] + ("..." if len(str(r["noi_dung"])) > 320 else "")
            nd_hl = highlight_keywords_html(nd_short, all_pos, [])
            st.markdown(
                f'<div class="sample-box">'
                f'<b>Phản ánh #{i}: {html.escape(str(r["tieu_de"]))}</b><br/>'
                f'<div style="margin:6px 0; color:#334155;">{nd_hl}</div>'
                f'<span style="font-size:0.86rem; color:#475569;">'
                f'• Lỗi kỹ thuật (KN3): <b>{gt["KN3"]["nhan"]}</b> ({gt["KN3"]["xac_suat_X"]}%) &nbsp;|&nbsp; '
                f'• Chậm xử lý (KN4): <b>{gt["KN4"]["nhan"]}</b> ({gt["KN4"]["xac_suat_X"]}%)'
                f'</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

# ------------------------------------------------------------------------------
# TAB 3: THỬ 1 PHẢN ÁNH (B3) — NÚT CHỌN NHANH, TÔ SÁNG TỪ KHÓA & BIỂU ĐỒ TRỌNG SỐ
# ------------------------------------------------------------------------------
with tab3:
    st.markdown("#### Kiểm thử & giải thích trực tiếp cho 1 phản ánh bất kỳ (Hạng mục B3)")
    st.caption("Bấm 1 trong 3 nút tình huống mẫu bên dưới để trình diễn nhanh, hoặc tự dán nội dung phản ánh mới:")

    if "b3_text" not in st.session_state:
        st.session_state["b3_text"] = MAU_PHAN_ANH_B3["Kết hợp cả lỗi kỹ thuật & chậm trễ"]

    b_cols = st.columns(3)
    for col_btn, (ten_mau, noi_dung_mau) in zip(b_cols, MAU_PHAN_ANH_B3.items()):
        if col_btn.button(f"Mẫu: {ten_mau}", use_container_width=True):
            st.session_state["b3_text"] = noi_dung_mau

    van_ban_thu = st.text_area(
        "Nội dung phản ánh cần kiểm tra:",
        key="b3_text",
        height=105,
    )

    if van_ban_thu.strip():
        kq_gt = giai_thich_mot_phan_anh(van_ban_thu, models, top_k=6)
        st.markdown("##### A. Hai khía cạnh chính tính chỉ số CSI (đầu ra trực tiếp từ mô hình)")
        c1, c2 = st.columns(2, gap="large")
        for col_ui, kn, label_vn in [
            (c1, "KN3", "KN3 · Lỗi kỹ thuật hệ thống"),
            (c2, "KN4", "KN4 · Chậm trễ thời gian xử lý"),
        ]:
            info = kq_gt[kn]
            is_x = info["trang_thai"] == "co_van_de"
            accent_c = "#DC2626" if is_x else "#15803D"
            with col_ui:
                st.markdown(
                    kpi_card_html(
                        label_vn,
                        "CÓ VẤN ĐỀ (Nhãn X)" if is_x else "BÌNH THƯỜNG (Không X)",
                        f"Xác suất lớp X: {str(info['xac_suat_X']).replace('.', ',')}%",
                        accent_c,
                    ),
                    unsafe_allow_html=True,
                )
                st.write("")
                st.markdown("**Văn bản tô sáng từ khóa ảnh hưởng:**")
                hl_html = highlight_keywords_html(van_ban_thu, info["tu_tang_X"], info["tu_giam_X"])
                st.markdown(f'<div class="sample-box">{hl_html}</div>', unsafe_allow_html=True)

                if info["tu_tang_X"]:
                    df_kw = pd.DataFrame(info["tu_tang_X"], columns=["Từ khóa", "Đóng góp"])
                    chart_h = max(130, len(df_kw) * 34)
                    chart_kw = (
                        alt.Chart(df_kw)
                        .mark_bar(color="#DC2626", cornerRadiusEnd=4)
                        .encode(
                            x=alt.X("Đóng góp:Q", title="Mức đóng góp đẩy về nhãn X"),
                            y=alt.Y(
                                "Từ khóa:N",
                                sort="-x",
                                title=None,
                                axis=alt.Axis(labelFontSize=12.5, labelOverlap=False, labelLimit=180),
                            ),
                            tooltip=["Từ khóa", "Đóng góp"],
                        )
                        .properties(height=chart_h)
                    )
                    st.altair_chart(chart_kw, use_container_width=True)
                else:
                    st.caption("Không phát hiện từ khóa mạnh đẩy về nhãn X.")

    st.divider()
    with st.expander("Bảng đối chứng độ tin cậy 4 phương pháp (213 dòng nhãn vàng, kiểm định chéo 5 gập)", expanded=False):
        f_dc = KET_QUA_DIR / "bang_doi_chung_v5_3.csv"
        if f_dc.exists():
            st.dataframe(pd.read_csv(f_dc, encoding="utf-8-sig"), hide_index=True, use_container_width=True)

# ------------------------------------------------------------------------------
# TAB 4: TỐI ƯU GÓI CAN THIỆP (QUBO) — THẺ KHUYẾN NGHỊ, THANH NGÂN SÁCH & BIỂU ĐỒ
# ------------------------------------------------------------------------------
with tab4:
    st.markdown("#### Phân bổ ngân sách cải thiện tối ưu (Mô hình QUBO)")
    st.caption("Kéo thanh ngân sách hoặc chỉnh sửa trực tiếp điểm Lợi ích / Chi phí để xem hệ thống tính lại phương án tối ưu ngay lập tức.")

    mac_dinh_goi = pd.DataFrame({
        "Gói can thiệp": [
            "Gói 1: Cải thiện hướng dẫn & tra cứu",
            "Gói 2: Nâng cấp ổn định kỹ thuật Cổng (KN3)",
            "Gói 3: Chuẩn hóa biểu mẫu điện tử",
            "Gói 4: Rút ngắn quy trình xử lý hồ sơ (KN4)",
            "Gói 5: Tập huấn hỗ trợ trực tuyến",
        ],
        "Lợi ích": [6, 7, 3, 10, 4],
        "Chi phí": [3, 4, 2, 5, 3],
    })

    col_q1, col_q2 = st.columns([1.15, 1.0], gap="large")
    with col_q1:
        bang_goi = st.data_editor(mac_dinh_goi, hide_index=True, use_container_width=True, key="qubo_editor")
        ngan_sach = st.slider("Hạn mức ngân sách tối đa (đơn vị):", min_value=0, max_value=17, value=9, step=1)

    kq_qubo, hop_le = vet_can_qubo(bang_goi["Lợi ích"].tolist(), bang_goi["Chi phí"].tolist(), ngan_sach)
    qubo_summary = None

    with col_q2:
        if kq_qubo is None:
            st.error("Không có tổ hợp gói can thiệp nào nằm trong hạn mức ngân sách.")
        else:
            li, cp, x = kq_qubo
            goi_chon = [bang_goi["Gói can thiệp"].iloc[i] for i, xi in enumerate(x) if xi]
            qubo_summary = {"ngan_sach": ngan_sach, "goi_chon": goi_chon, "loi_ich": li, "chi_phi": cp}

            chon_html = "<br/>".join(f"&#10004; <b>{html.escape(g)}</b>" for g in goi_chon) if goi_chon else "<i>Không chọn gói nào</i>"
            st.markdown(
                f"""
                <div class="qubo-card">
                  <div style="font-size:0.9rem; font-weight:700; color:#1B365D; text-transform:uppercase;">Phương án tối ưu khuyến nghị</div>
                  <div style="margin:8px 0 12px 0; font-size:1.02rem; color:#0F172A; line-height:1.6;">{chon_html}</div>
                  <div style="font-size:0.9rem; color:#334155;">
                    Tổng lợi ích: <b>{li} điểm</b> &nbsp;|&nbsp;
                    Chi phí sử dụng: <b>{cp}/{ngan_sach} đơn vị</b> &nbsp;|&nbsp;
                    Đã duyệt: <b>{hop_le}</b> tổ hợp hợp lệ
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            ty_le_ns = min(cp / ngan_sach, 1.0) if ngan_sach > 0 else 0.0
            st.progress(ty_le_ns, text=f"Tỷ lệ sử dụng ngân sách: {cp}/{ngan_sach} đơn vị ({ty_le_ns*100:.0f}%)")

    if kq_qubo is not None:
        _, _, x = kq_qubo
        df_viz = bang_goi.copy()
        df_viz["Trạng thái"] = ["Được chọn (Tối ưu)" if xi else "Chưa chọn" for xi in x]
        chart_q = (
            alt.Chart(df_viz)
            .mark_bar(cornerRadiusEnd=4)
            .encode(
                x=alt.X("Lợi ích:Q", title="Điểm lợi ích cải thiện kỳ vọng"),
                y=alt.Y("Gói can thiệp:N", sort="-x", title=None, axis=alt.Axis(labelLimit=300, labelFontSize=12.5)),
                color=alt.Color(
                    "Trạng thái:N",
                    scale=alt.Scale(domain=["Được chọn (Tối ưu)", "Chưa chọn"], range=["#15803D", "#CBD5E1"]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["Gói can thiệp", "Lợi ích", "Chi phí", "Trạng thái"],
            )
            .properties(height=230)
        )
        st.altair_chart(chart_q, use_container_width=True)

    with st.expander("Đối chiếu kết quả mô phỏng lượng tử QAOA 9 qubit theo độ sâu mạch (p = 1, 2)", expanded=False):
        f_qaoa = KET_QUA_DIR / "qaoa_9q.csv"
        if f_qaoa.exists():
            df_q = pd.read_csv(f_qaoa, encoding="utf-8-sig")
            p_rand = 1 / 512
            rows_q = []
            for _, r in df_q.iterrows():
                p_val = str(r["p"]).strip()
                nhan_p = "Đoán ngẫu nhiên (1/512)" if p_val == "random" else f"Mạch QAOA {p_val} lớp (p = {p_val})"
                p_opt = float(r["p_optimal"])
                p_val_pct = float(r["p_valid"]) * 100
                he_so = p_opt / p_rand
                rows_q.append({
                    "Cấu hình chạy": nhan_p,
                    "Năng lượng kỳ vọng ⟨H_C⟩": f"{float(r['expected_HC']):.2f}",
                    "Xác suất trúng nghiệm tối ưu": f"{p_opt * 100:.2f}%",
                    "Gấp lần đoán ngẫu nhiên": f"{he_so:.1f}×",
                    "Xác suất trạng thái hợp lệ": f"{p_val_pct:.2f}%",
                })
            df_q_show = pd.DataFrame(rows_q)
            st.dataframe(df_q_show, hide_index=True, use_container_width=True)
            st.caption(
                "Ghi chú: Cùng một bài toán QUBO 9 qubit (512 trạng thái, nghiệm tối ưu 010100000 có năng lượng −17), "
                "khi tăng số lớp mạch lượng tử từ p = 1 lên p = 2, năng lượng kỳ vọng ⟨H_C⟩ giảm từ 510,70 xuống 307,31 "
                "và xác suất đo trúng nghiệm tối ưu tăng từ 0,58% (gấp 3,0× đoán ngẫu nhiên) lên 0,68% (gấp 3,5× đoán ngẫu nhiên)."
            )
        else:
            st.info("Chưa có tệp ket_qua/qaoa_9q.csv trong thư mục dự án.")

# ------------------------------------------------------------------------------
# TAB 5: XEM TRƯỚC TRỰC TIẾP & XUẤT BÁO CÁO LÃNH ĐẠO
# ------------------------------------------------------------------------------
with tab5:
    st.markdown("#### Báo cáo Tham mưu Điều hành dành cho Lãnh đạo")
    bao_cao_bytes = tao_bao_cao_html(ten_nguon, tk_loai, tk_ad, df_csi, qubo_summary)
    csv_bytes = df_csi.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            label="Tải Báo cáo Tham mưu Lãnh đạo (.html — mở in PDF ngay)",
            data=bao_cao_bytes,
            file_name="Bao_cao_Tham_muu_CSI_Public.html",
            mime="text/html",
            type="primary",
            use_container_width=True,
        )
    with c2:
        st.download_button(
            label="Tải Bảng số liệu CSI (.csv)",
            data=csv_bytes,
            file_name="Ket_qua_CSI_Public.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.caption("Bản xem trước trực tiếp (Live Preview) — bấm nút trên để tải tệp về trình ký hoặc in PDF:")
    components.html(bao_cao_bytes.decode("utf-8"), height=840, scrolling=True)

    with st.expander("Thông tin đội thi & Nguyên tắc AI có trách nhiệm", expanded=False):
        st.markdown(
            "- **Đội Bunny Squad (AQ2026-163)** · Vòng Chung kết AI-Quantum Challenge 2026.\n"
            "- **Thành viên:** Nguyễn Hưng Thịnh (Đội trưởng), Nguyễn Đức Anh (Kỹ sư hệ thống & dữ liệu), "
            "Trịnh Phương Linh (Mô hình & báo cáo), Hoàng Thị Nhung (Sản phẩm & trình diễn), Hoàng Minh Thư (Tối ưu & lượng tử).\n"
            "- **Giảng viên hướng dẫn:** TS. Hà Thị Đoan Trang.\n"
            "- **Bảo vệ dữ liệu:** Tự động ẩn danh 19 loại thông tin cá nhân theo định hướng Luật 91/2025/QH15; "
            "chỉ số CSI chỉ dùng ở mức tổng hợp lĩnh vực làm tín hiệu cảnh báo sớm, không xếp hạng cứng và không ra quyết định về cá nhân."
        )
