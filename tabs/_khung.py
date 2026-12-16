"""Thành phần dùng chung để các tab có cùng bố cục."""

import streamlit as st


def dau_tab(tieu_de: str, mo_ta: str, phu_trach: str):
    """Phần đầu mỗi tab: tiêu đề, mô tả ngắn, người phụ trách."""
    st.subheader(tieu_de)
    st.write(mo_ta)
    c1, c2 = st.columns(2)
    c1.caption(f"Phụ trách: {phu_trach}")
    st.divider()


def dang_xay_dung(viec_can_lam: list[str]):
    """Khối nhắc việc còn lại. Xóa khi tab hoàn thành."""
    with st.expander("Việc còn lại của tab này", expanded=False):
        for v in viec_can_lam:
            st.markdown(f"- [ ] {v}")
