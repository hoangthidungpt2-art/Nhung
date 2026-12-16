"""Tab 3: Chỉ số CSI theo lĩnh vực. Phụ trách: Nhung."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from tabs._khung import dau_tab

# File kết quả do scripts/tinh_csi.py ghi ra, nằm trong ket_qua/ ở gốc kho.
CSV_CSI = Path(__file__).resolve().parents[1] / "ket_qua" / "csi_theo_linh_vuc_v5_3.csv"


@st.cache_data
def doc_csi(duong_dan: str, mtime: float) -> pd.DataFrame:
    # mtime chỉ để cache tự làm mới khi file CSV được ghi lại
    d = pd.read_csv(duong_dan, encoding="utf-8-sig")
    d["ghi_chu"] = d["ghi_chu"].fillna("")
    return d


def so_vn(x, so_le):
    return f"{x:.{so_le}f}".replace(".", ",")


def s_kn3_hien_thi(r) -> str:
    # Không có ca KN3 = X trong nhãn vàng và s bị cắt về 0: ghi là dưới ngưỡng phát hiện
    if r["KN3_so_X_nhan_vang"] == 0 and r["s_KN3"] == 0:
        return "dưới ngưỡng phát hiện"
    return so_vn(r["s_KN3"], 3)


def render(df: pd.DataFrame):
    dau_tab(
        "Chỉ số CSI theo lĩnh vực",
        "Tổng hợp kết quả phân loại thành chỉ số cho từng lĩnh vực dịch vụ công.",
        phu_trach="Nhung",
    )

    st.markdown("**1. Công thức tổng quát (chiều “cao là tốt”)**")
    st.latex(
        r"CSI_j = 100 \times \left(1 - \sum_{k=1}^{7} w_k \cdot s_{jk}\right), "
        r"\quad \text{với } w_k = \frac{1}{7}"
    )
    st.caption(
        "Trong đó, s_jk là tỷ lệ phản ánh của lĩnh vực j có vấn đề (mang nhãn tiêu cực X) "
        "ở khía cạnh k, tính trên tổng số phản ánh hợp lệ N_j của lĩnh vực j. "
        "K, T, L, X đều vào mẫu số; chỉ loại dòng R14."
    )
    st.latex(
        r"s_{jk} = \frac{\text{Số phản ánh thuộc lĩnh vực } j "
        r"\text{ có nhãn ở khía cạnh } k = X}{N_j}"
    )

    st.markdown("**2. Công thức thực nghiệm (KN3 và KN4)**")
    st.latex(r"CSI_j = 100 \times \left[1 - \frac{s_{j,KN3} + s_{j,KN4}}{2}\right]")
    st.caption(
        "s = (số ca X thật trong nhãn vàng + p × số dòng chưa nhãn) / N_j. "
        "p được hiệu chỉnh theo Forman (2008): p = (q − FPR) / (TPR − FPR), cắt về đoạn [0, 1]. "
        "KN5 đến KN7 chỉ báo cáo mô tả; KN1, KN2 không đủ dữ liệu."
    )

    if not CSV_CSI.exists():
        st.warning(f"Chưa có file {CSV_CSI.name} trong thư mục ket_qua/.")
        return

    d = doc_csi(str(CSV_CSI), CSV_CSI.stat().st_mtime)
    # Xếp theo số phản ánh, không xếp theo CSI (không xếp hạng cứng)
    d = d.sort_values("N_j", ascending=False).reset_index(drop=True)

    st.markdown("**3. CSI theo lĩnh vực và khoảng tin cậy 95%**")
    nen = alt.Chart(d).encode(
        y=alt.Y("linh_vuc:N", sort=list(d["linh_vuc"]), title=None,
                axis=alt.Axis(labelLimit=300))
    )
    cot = nen.mark_bar(color="#4C78A8").encode(
        x=alt.X("CSI:Q", scale=alt.Scale(domain=[0, 100]), title="CSI"),
        tooltip=["linh_vuc", "CSI", "can_duoi", "can_tren"],
    )
    khoang = nen.mark_rule(color="black", size=2).encode(x="can_duoi:Q", x2="can_tren:Q")
    st.altair_chart(cot + khoang, width="stretch")
    st.caption("Thanh đen là khoảng tin cậy 95% (bootstrap 2.000 lần, seed 42). Các lĩnh vực xếp theo số phản ánh.")

    st.markdown("**4. Bảng kết quả**")
    bang = pd.DataFrame({
        "Lĩnh vực": d["linh_vuc"],
        "N_j": d["N_j"],
        "Số nhãn vàng": d["so_nhan_vang"],
        "s_KN3": d.apply(s_kn3_hien_thi, axis=1),
        "s_KN4": d["s_KN4"].map(lambda x: so_vn(x, 3)),
        "CSI": d["CSI"].map(lambda x: so_vn(x, 2)),
        "Khoảng tin cậy 95%": [
            f"{so_vn(a, 2)} đến {so_vn(b, 2)}" for a, b in zip(d["can_duoi"], d["can_tren"])
        ],
        "Ghi chú": d["ghi_chu"],
    })
    st.dataframe(bang, hide_index=True, width="stretch")

    st.info(
        "Khoảng tin cậy của các lĩnh vực chồng lấn nhiều nên không xếp hạng cứng. "
        "Bảo hiểm xã hội, y tế, thất nghiệp có CSI thấp nhất và Kỹ thuật cổng, tài khoản "
        "thấp thứ hai, cả hai chủ yếu do KN3."
    )
    st.caption(
        "Đất đai: s_KN3 ghi là “dưới ngưỡng phát hiện”, không phải 0: 17 dòng nhãn vàng không có "
        "ca KN3 = X nào và p sau hiệu chỉnh bị âm nên cắt về 0. Nếu dùng tỷ lệ dự đoán chưa hiệu "
        "chỉnh (7,1%) thì CSI Đất đai khoảng 53,1 thay vì 56,7."
    )
