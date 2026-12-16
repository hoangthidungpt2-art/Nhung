"""Đọc dữ liệu phản ánh cho toàn ứng dụng.

Nguồn dữ liệu duy nhất: data/CSI_Public_v5.3_cong_bo_chuan.xlsx (bản công bố v5.3
đã ẩn danh, sheet "du_lieu"). Tệp này nằm trong kho. Bản nội bộ và tệp nhãn
vàng đầy đủ không đưa lên kho.
Khi đổi tên bản chốt, chỉ cần sửa hằng số FILE_CHOT bên dưới.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

THU_MUC = Path(__file__).resolve().parent.parent / "data"
FILE_CHOT = THU_MUC / "CSI_Public_v5.3_cong_bo_chuan.xlsx"


# Tên cột thống nhất trong toàn ứng dụng. Nếu bản chốt dùng tên khác,
# khai báo ánh xạ ở đây thay vì sửa từng tab.
ANH_XA_COT = {
    "nhom_thu_tuc": "linh_vuc",
    "noi_dung_an_danh": "noi_dung",
}

COT_CAN_CO = ["id", "linh_vuc", "noi_dung"]


@st.cache_data(show_spinner="Đang đọc dữ liệu...")
def load_data() -> tuple[pd.DataFrame, str]:
    if FILE_CHOT.exists():
        df = pd.read_excel(FILE_CHOT, sheet_name="du_lieu")
        nguon = FILE_CHOT.name
        if "giu_lai" in df.columns:
            # Nhận cả chuỗi "Có", số 1 và giá trị True
            df = df[df["giu_lai"].isin([1, "1", "Có", True])]
    else:
        # Trả về bảng trống nếu không tìm thấy file chốt, không gọi đọc file mẫu nữa
        return pd.DataFrame(), "Chưa có dữ liệu"

    df = df.rename(columns=ANH_XA_COT)
    thieu = [c for c in COT_CAN_CO if c not in df.columns]
    if thieu:
        st.warning(f"Dữ liệu thiếu cột: {', '.join(thieu)}. Kiểm tra ANH_XA_COT.")
    return df.reset_index(drop=True), nguon