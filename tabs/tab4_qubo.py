"""Tab 4: Tối ưu QUBO. Phụ trách: Minh Thư.

Bài toán: chọn tập can thiệp để tối đa lợi ích với ngân sách giới hạn.
Kết quả chính: vét cạn 512 trạng thái của QUBO 9 qubit.
Phần vét cạn 32 tổ hợp bên dưới dùng để kiểm tra chéo.
"""

from itertools import product
from pathlib import Path

import pandas as pd
import streamlit as st

from tabs._khung import dau_tab

THU_MUC_KET_QUA = Path(__file__).resolve().parents[1] / "ket_qua"


def vet_can(loi_ich, chi_phi, ngan_sach):
    """Cách giải: duyệt hết 2^n tổ hợp, dùng làm đáp án chuẩn."""
    tot_nhat, hop_le = None, 0
    for x in product([0, 1], repeat=len(loi_ich)):
        cp = sum(c * xi for c, xi in zip(chi_phi, x))
        if cp <= ngan_sach:
            hop_le += 1
            li = sum(b * xi for b, xi in zip(loi_ich, x))
            if tot_nhat is None or li > tot_nhat[0]:
                tot_nhat = (li, cp, x)
    return tot_nhat, hop_le


def render():
    dau_tab(
        "Chọn gói can thiệp bằng QUBO",
        "Giải bài toán QUBO 9 qubit bằng vét cạn 512 trạng thái; QAOA chạy trên mô phỏng lượng tử.",
        phu_trach="Minh Thư",
    )

    st.markdown("**Kết quả vét cạn QUBO 9 qubit**")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Số trạng thái duyệt", 512)
    c2.metric("Nghiệm chọn can thiệp", "2 và 4")
    c3.metric("Năng lượng", "−17")
    c4.metric("Trạng thái hợp lệ", 19)

    st.caption(
        "Nghiệm duy nhất là chuỗi x1…x5, y0…y3 = 010100000 (slack bằng 0). "
        "19 là số trạng thái 9 bit thỏa đúng phương trình chi phí + slack = 9. "
        "Nguồn: scripts/qaoa_qubo_9q.py và ket_qua/qaoa_9q.csv."
    )
    
    st.markdown("**QAOA**")
    cac_file = sorted(THU_MUC_KET_QUA.glob("qaoa*.csv")) if THU_MUC_KET_QUA.exists() else []
    if cac_file:
        st.caption(f"Đọc từ ket_qua/{cac_file[-1].name}")
        df_qaoa = pd.read_csv(cac_file[-1], encoding="utf-8-sig")
        
        cols_can_lay = ["p", "p_optimal", "p_valid"]
        
        if all(col in df_qaoa.columns for col in cols_can_lay):
            # Chỉ lấy các dòng thực (bỏ dòng random nếu có sẵn trong CSV để tránh lặp)
            df_that = df_qaoa[df_qaoa["p"].astype(str).str.lower() != "random"].copy()
            
            df_hien_thi = df_that[cols_can_lay].copy()
            
            # Đổi p_optimal và p_valid sang phần trăm (%) và định dạng 2 chữ số thập phân
            df_hien_thi["p_optimal"] = pd.to_numeric(df_hien_thi["p_optimal"], errors='coerce') * 100
            df_hien_thi["p_valid"] = pd.to_numeric(df_hien_thi["p_valid"], errors='coerce') * 100
            
            df_hien_thi["p_optimal"] = df_hien_thi["p_optimal"].apply(lambda x: f"{x:.2f}%" if pd.notnull(x) else "")
            df_hien_thi["p_valid"] = df_hien_thi["p_valid"].apply(lambda x: f"{x:.2f}%" if pd.notnull(x) else "")
            df_hien_thi["p"] = df_hien_thi["p"].astype(str)
            
            # Thêm duy nhất 1 dòng đoán ngẫu nhiên làm mốc chuẩn
            dong_ngau_nhien = pd.DataFrame([{
                "p": "random",
                "p_optimal": f"{((1 / 512) * 100):.2f}%",
                "p_valid": f"{((19 / 512) * 100):.2f}%"
            }])
            
            df_hien_thi = pd.concat([df_hien_thi, dong_ngau_nhien], ignore_index=True)
            
            st.dataframe(df_hien_thi, hide_index=True, width="stretch")
        else:
            st.dataframe(df_qaoa, hide_index=True, width="stretch")
    else:
        st.info("QAOA (mô phỏng)")
    st.markdown("**Kiểm tra: vét cạn 32 tổ hợp can thiệp (có thể sửa trực tiếp)**")
    st.caption(
        "Bài 5 can thiệp dùng trong mục 6 báo cáo; lợi ích và chi phí là số giả định để minh họa. "
        "Có thể sửa số để thử."
    )
    mac_dinh = pd.DataFrame({
        "Can thiệp": [f"Can thiệp {i}" for i in range(1, 6)],
        "Lợi ích": [6, 7, 3, 10, 4],
        "Chi phí": [3, 4, 2, 5, 3],
    })
    bang = st.data_editor(mac_dinh, hide_index=True, width="stretch", key="qubo_bang")
    ngan_sach = st.number_input("Ngân sách", min_value=0, value=9, step=1)

    if st.button("Giải bằng vét cạn", type="primary"):
        kq, hop_le = vet_can(bang["Lợi ích"].tolist(), bang["Chi phí"].tolist(), ngan_sach)
        if kq is None:
            st.error("Không có tổ hợp nào nằm trong ngân sách.")
        else:
            li, cp, x = kq
            chon = [bang["Can thiệp"][i] for i, xi in enumerate(x) if xi]
            st.success(f"Chọn: {', '.join(chon) or 'không chọn gì'} · Lợi ích {li} · Chi phí {cp}")
            st.caption(f"Số tổ hợp hợp lệ: {hop_le}")