"""Tab 5: Thử nghiệm QSVC. Phụ trách: Minh Thư (Linh hỗ trợ đặc trưng)."""

import streamlit as st

from tabs._khung import dang_xay_dung, dau_tab


def render():
    dau_tab(
        "Thử nghiệm phân loại lượng tử (QSVC)",
        "Thí nghiệm thu nhỏ trên khoảng 200 mẫu, so với SVM cổ điển cùng điều kiện. "
        "Mục đích là đánh giá trung thực, không khẳng định lượng tử vượt trội.",
        phu_trach="Minh Thư, Phương Linh",
    )

    st.markdown("**Thiết lập thí nghiệm**")
    c1, c2, c3 = st.columns(3)
    c1.metric("Số mẫu", "200")
    c2.metric("Số qubit", "—")
    c3.metric("Bản đồ đặc trưng", "—")

    st.markdown("**Kết quả so sánh**")
    st.caption("Bảng accuracy và F1 của QSVC và SVM cổ điển sẽ hiển thị ở đây.")

    dang_xay_dung([
        "Giảm chiều đặc trưng (PCA) xuống số qubit chạy được",
        "Chạy SVM cổ điển và QSVC trên cùng tập chia",
        "Đưa kết quả đã lưu sẵn vào ứng dụng, không chạy lượng tử trực tiếp khi trình diễn",
        "Ghi rõ giới hạn của thí nghiệm",
    ])
