"""Tab 2: Phân loại phản ánh. Phụ trách: Phương Linh."""

import re
from pathlib import Path

import pandas as pd
import streamlit as st

from tabs._khung import dau_tab

# 7 khía cạnh theo sổ tay gán nhãn. Linh điền tên đầy đủ cho đúng sổ tay.
KHIA_CANH = {
    "KN1": "Khả năng tiếp cận",
    "KN2": "Tính dễ sử dụng",
    "KN3": "Độ tin cậy kỹ thuật",
    "KN4": "Thời gian xử lý",
    "KN5": "Minh bạch thông tin",
    "KN6": "Hỗ trợ và tương tác",
    "KN7": "Thanh toán, phí lệ phí",
}

# Các file kết quả của Linh nằm trong thư mục ket_qua/ ở gốc kho.
# File tab nằm trong tabs/ nên thư mục gốc kho là parents[1].
THU_MUC_KET_QUA = Path(__file__).resolve().parents[1] / "ket_qua"
CSV_DOI_CHUNG = THU_MUC_KET_QUA / "bang_doi_chung_v5_3.csv"
CSV_MA_TRAN = THU_MUC_KET_QUA / "ma_tran_nham_lan_v5_3.csv"

KHIA_CANH_BANG = ["KN3", "KN4", "KN5", "KN6", "KN7"]

# Tên hiển thị -> tên cột trong CSV. Không đưa cột LLM (Gemini) vào đây.
COT_MO_HINH = {
    "Đoán ngẫu nhiên": "Đoán ngẫu nhiên F1 (P/R)",
    "Luật từ khóa": "Từ khóa F1 (P/R)",
    "TF-IDF + LR": "LR F1 (P/R)",
    "TF-IDF + SVM": "SVM F1 (P/R)",
}

# Hai khía cạnh có ma trận nhầm lẫn của TF-IDF + LR
KHIA_CANH_MA_TRAN = ("KN3", "KN4")


def du_doan(van_ban: str) -> dict:
    """CHỖ GẮN MÔ HÌNH. Hiện trả về kết quả giả để khung chạy được.

    Khi có mô hình: nạp mô hình một lần bằng @st.cache_resource,
    rồi trả về {mã khía cạnh: xác suất}.
    """
    return {k: 0.0 for k in KHIA_CANH}


@st.cache_data
def doc_bang_doi_chung(duong_dan: str, mtime: float) -> pd.DataFrame:
    # mtime chỉ để cache tự làm mới khi file CSV được commit/ghi lại
    return pd.read_csv(duong_dan)


@st.cache_data
def doc_ma_tran(duong_dan: str, mtime: float) -> pd.DataFrame:
    d = pd.read_csv(duong_dan)
    d.columns = [str(c).strip() for c in d.columns]
    if "khia_canh" in d.columns:
        d["khia_canh"] = d["khia_canh"].astype(str).str.strip()
        d = d.set_index("khia_canh")
    return d


def f1_tu_o(o):
    """Lấy số đầu tiên trong ô (chính là F1) để so sánh; không có số thì trả None."""
    m = re.search(r"\d+(?:[.,]\d+)?", str(o))
    return float(m.group().replace(",", ".")) if m else None


def in_dam_cao_nhat(bang: pd.DataFrame) -> pd.DataFrame:
    """In đậm ô có F1 cao nhất trong mỗi cột (đồng hạng thì in đậm cả hai)."""
    out = bang.copy()
    for cot in out.columns:
        diem = out[cot].map(f1_tu_o)
        if diem.notna().any():
            cao = diem.max()
            for hang in out.index:
                if diem[hang] == cao:
                    out.loc[hang, cot] = f"**{out.loc[hang, cot]}**"
    return out


def bang_markdown(bang: pd.DataFrame) -> str:
    """Dựng bảng markdown (st.dataframe không in đậm được từng ô)."""
    tieu_de = [str(bang.index.name or "")] + [str(c) for c in bang.columns]
    dong = ["| " + " | ".join(tieu_de) + " |", "|" + "---|" * len(tieu_de)]
    for ten, hang in bang.iterrows():
        dong.append("| " + " | ".join([str(ten)] + [str(v) for v in hang]) + " |")
    return "\n".join(dong)


def ma_tran_df(m) -> pd.DataFrame:
    """Hàng = thực tế, cột = dự đoán: [[TP, FN], [FP, TN]]."""
    return pd.DataFrame(
        [[m["TP"], m["FN"]], [m["FP"], m["TN"]]],
        index=["Thật X", "Thật không X"],
        columns=["Dự đoán X", "Dự đoán không X"],
    )


def hien_bang_doi_chung():
    """Đọc bang_doi_chung_v5_1.csv, hiện bảng và chú thích. Trả về bảng đã lọc, hoặc None nếu lỗi."""
    st.markdown("**Bảng đối chứng hiệu suất mô hình**")

    if not CSV_DOI_CHUNG.exists():
        st.error(f"Không tìm thấy file {CSV_DOI_CHUNG.name} ở thư mục ket_qua.")
        return None

    raw = doc_bang_doi_chung(str(CSV_DOI_CHUNG), CSV_DOI_CHUNG.stat().st_mtime).copy()
    raw.columns = [str(c).strip() for c in raw.columns]

    # Kiểm tra tên cột trước, thiếu thì báo rõ thay vì lỗi KeyError
    cot_can = {"Khía cạnh", "Số ca X", *COT_MO_HINH.values()}
    thieu = cot_can - set(raw.columns)
    if thieu:
        st.error(
            f"File CSV thiếu cột: {', '.join(sorted(thieu))}. "
            f"Các cột hiện có: {', '.join(raw.columns)}"
        )
        return None

    # Chỉ giữ KN3 đến KN7 (KN1, KN2 không đủ dữ liệu huấn luyện)
    raw["Khía cạnh"] = raw["Khía cạnh"].astype(str).str.strip()
    raw = raw[raw["Khía cạnh"].isin(KHIA_CANH_BANG)]
    if raw.empty:
        st.warning("Không có dòng nào khớp KN3 đến KN7 ở cột 'Khía cạnh'.")
        return None
    raw = raw.set_index("Khía cạnh").reindex(KHIA_CANH_BANG)

    # Mô hình theo hàng, khía cạnh theo cột. Ô giữ nguyên chuỗi F1 (P/R) từ file.
    bang = raw[list(COT_MO_HINH.values())].T
    bang.index = list(COT_MO_HINH.keys())
    bang = bang.fillna("—").astype(str)
    bang.index.name = "Mô hình"
    bang.columns.name = None
    st.markdown(bang_markdown(in_dam_cao_nhat(bang)))

    so_ca = ", ".join(f"{k}: {v}" for k, v in raw["Số ca X"].items())
    st.caption(
        "Mỗi ô ghi F1 (Precision/Recall) cho lớp X. "
        "213 dòng nhãn vàng; kiểm định chéo 5 gập theo nhóm vụ việc; "
        f"số ca X từng khía cạnh ({so_ca}). "
        "KN1, KN2 không đủ dữ liệu để huấn luyện. "
        "Không đưa LLM zero-shot vào đối chứng; CSI chính chỉ dùng KN3, KN4."
    )
    return raw


def hien_ma_tran(raw: pd.DataFrame):
    """Đọc ma_tran_nham_lan_v5_1.csv và hiện ma trận của TF-IDF + LR."""
    st.markdown("**Ma trận nhầm lẫn của TF-IDF + LR**")

    if not CSV_MA_TRAN.exists():
        st.warning(f"Chưa có file {CSV_MA_TRAN.name} trong thư mục ket_qua.")
    else:
        mt = doc_ma_tran(str(CSV_MA_TRAN), CSV_MA_TRAN.stat().st_mtime)
        thieu = {"TP", "FP", "FN", "TN"} - set(mt.columns)
        if mt.index.name != "khia_canh":
            st.error("File ma trận thiếu cột: khia_canh")
        elif thieu:
            st.error(f"File ma trận thiếu cột: {', '.join(sorted(thieu))}")
        else:
            cot_trai, cot_phai = st.columns(2)
            for cot, kn in zip((cot_trai, cot_phai), KHIA_CANH_MA_TRAN):
                with cot:
                    st.caption(f"{kn}: {KHIA_CANH[kn]}")
                    if kn not in mt.index:
                        st.warning(f"File ma trận chưa có {kn}.")
                        continue
                    m = mt.loc[kn]
                    # Kiểm chéo với số ca X trong bảng đối chứng để bắt lỗi xuất nhầm cột
                    if int(m["TP"] + m["FN"]) != int(raw.loc[kn, "Số ca X"]):
                        st.warning(f"{kn}: TP + FN không bằng số ca X, kiểm lại file.")
                    st.dataframe(ma_tran_df(m), width="stretch")

    st.caption("Ma trận này dùng để hiệu chỉnh CSI ở tab 3.")


def render(df: pd.DataFrame):

    dau_tab(
        "Phân loại phản ánh theo 7 khía cạnh",
        "Mô hình nền (TF-IDF + hồi quy logistic) và SVM, so với mô hình đối chứng.",
        phu_trach="Phương Linh",
    )

    # st.markdown("**Thử phân loại một phản ánh**")
    # van_ban = st.text_area(
    #    "Dán nội dung phản ánh",
    #    placeholder="Ví dụ: Hồ sơ bị trả lại nhưng không ghi rõ lý do...",
    #    height=120,
    # )
    # if st.button("Phân loại", type="primary", disabled=not van_ban.strip()):
    #     ket_qua = du_doan(van_ban)
    #     bang = pd.DataFrame(
    #         {"Khía cạnh": [KHIA_CANH[k] for k in ket_qua], "Xác suất": list(ket_qua.values())}
    #     )
    #     st.dataframe(bang, hide_index=True, width="stretch")
    #     st.caption("Mô hình chưa được gắn, kết quả hiện chỉ là giá trị giả.")

    raw = hien_bang_doi_chung()
    if raw is None:
        return
    hien_ma_tran(raw)