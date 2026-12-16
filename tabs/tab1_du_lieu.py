"""Tab 1: Dữ liệu. Phụ trách: Đức Anh (dữ liệu), Nhung (biểu đồ)."""

import pandas as pd
import streamlit as st

from tabs._khung import dang_xay_dung, dau_tab


def render(df: pd.DataFrame):
    dau_tab(
        "Dữ liệu phản ánh dịch vụ công",
        "Nguồn, cách thu thập, các bước làm sạch và phân bố phản ánh theo lĩnh vực.",
        phu_trach="Đức Anh, Nhung",
    )

    c1, c2 = st.columns(2)
    c1.metric("Số phản ánh", len(df))
    if "linh_vuc" in df.columns:
        c2.metric("Số lĩnh vực", df["linh_vuc"].nunique())

       # st.markdown("**Phân bố theo lĩnh vực**")
       # phan_bo = df["linh_vuc"].value_counts().sort_values(ascending=True)
       # st.bar_chart(phan_bo, horizontal=True)

    st.markdown("**Xem nhanh dữ liệu**")
    cot_hien = [c for c in ["id", "linh_vuc", "noi_dung_an_danh"] if c in df.columns]
    st.table(df[cot_hien].head(10))
    
    st.info(
        "Giới hạn chọn mẫu: dữ liệu chỉ gồm phản ánh có trạng thái “Đã trả lời”, "
        "nên có thể chưa phản ánh đúng nhóm phản ánh bị bỏ qua."
    )
    st.markdown("**Quy trình chuẩn bị dữ liệu CSI-Public**")
    st.image("docs/Hinh2_quy_trinh_v5_3.png", caption="Sơ đồ quy trình chuẩn bị dữ liệu CSI-Public", use_container_width=True)
    