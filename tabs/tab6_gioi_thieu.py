"""Tab 6: Phương pháp và nhóm. Phụ trách: Nhung (tổng hợp), Thịnh (duyệt nội dung)."""

import streamlit as st

from tabs._khung import dang_xay_dung, dau_tab


def render():
    dau_tab(
        "Phương pháp, giới hạn và thành viên",
        "Quy trình tổng thể, các giới hạn cần nói rõ và thông tin đội thi.",
        phu_trach="Nhung, Thịnh",
    )

    st.markdown("**Quy trình tổng thể**")
    st.markdown(
    "🔄 **Thu thập & Làm sạch** ➔ 🏷️ **Gán nhãn (Kappa)** ➔ 🤖 **Huấn luyện mô hình** ➔ 📊 **Tính chỉ số CSI** ➔ ⚡ **Tối ưu QUBO**"
)
    st.markdown("**Giới hạn**")
    st.markdown(
        "- Chỉ lấy phản ánh đã được trả lời, có sai lệch chọn mẫu\n"
        "- Trọng số chỉ số đặt bằng nhau\n"
        "- Thí nghiệm lượng tử quy mô nhỏ, chạy trên trình mô phỏng"
    )

    st.markdown("**Đội Bunny Squad**")
    st.markdown(
        "- Thịnh (đội trưởng): chính sách, công thức chỉ số\n"
        "- Đức Anh: dữ liệu\n"
        "- Phương Linh: NLP, gán nhãn\n"
        "- Minh Thư: tối ưu lượng tử\n"
        "- Nhung: ứng dụng, trình bày\n\n"
        "Giảng viên hướng dẫn: TS. Hà Thị Đoan Trang"
    )

    st.markdown("**Khai báo công cụ AI hỗ trợ (theo Khoản 2 Điều 5 và Điều 14 Thể lệ):**")
    st.markdown(
        "Trong quá trình chuẩn bị hồ sơ, nhóm có sử dụng các công cụ AI hỗ trợ: ChatGPT. "
        "Với phạm vi bao gồm: rà soát lỗi chính tả và ngữ pháp, gợi ý cấu trúc trình bày nội dung, "
        "và hỗ trợ tra cứu/dịch thuật các thuật ngữ chuyên ngành và sửa lỗi mã nguồn. "
        "Toàn bộ nội dung chuyên môn, số liệu, thiết kế giải pháp và kết luận do các thành viên tự thực hiện và chịu trách nhiệm."
    )
