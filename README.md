# CSI-Public

Ứng dụng minh họa của đội **Bunny Squad (AQ2026-163)**, AI-Quantum Challenge 2026, Vòng Bán kết.

CSI-Public phân loại phản ánh của người dân về dịch vụ công theo 7 khía cạnh, tổng hợp thành chỉ số hài lòng (CSI) cho từng lĩnh vực, rồi dùng tối ưu QUBO để chọn gói can thiệp ưu tiên trong giới hạn ngân sách.

## Cấu trúc thư mục

```

csi-public/
├── app.py                              # Khung ứng dụng: cấu hình trang, thanh bên, 5 tab
├── requirements.txt                    # Thư viện cần cài
├── moi_truong_tinh_csi.txt             # Danh sách phiên bản đầy đủ của máy đã tính kết quả
├── phan_loai_phan_anh_CSI_v5_3.ipynb   # Notebook phân loại và bảng đối chứng 4 mô hình
├── tabs/                               # Mỗi tab một tệp
│   ├── _khung.py                       # Thành phần dùng chung
│   ├── tab1_du_lieu.py                 # Tab 1: Dữ liệu
│   ├── tab2_phan_loai.py               # Tab 2: Phân loại phản ánh
│   ├── tab3_chi_so.py                  # Tab 3: Chỉ số CSI
│   ├── tab4_qubo.py                    # Tab 4: Tối ưu QUBO
│   ├── tab5_qsvc.py                    # Đã ẩn khỏi giao diện
│   └── tab6_gioi_thieu.py              # Tab 5 trên giao diện: Phương pháp và nhóm
├── utils/
│   └── data_loader.py                  # Hàm đọc dữ liệu dùng chung cho mọi tab
├── data/
│   ├── CSI_Public_v5.3_cong_bo_chuan.xlsx   # Bản công bố đã ẩn danh (Tab 1 đọc)
│   └── Nhan_vang_chot.xlsx                  # 213 dòng nhãn vàng, chỉ gồm mã dòng và nhãn KN1 đến KN7
├── ket_qua/                            # Kết quả tính sẵn mà Tab 2, 3, 4 đọc
│   ├── csi_theo_linh_vuc_v5_3.csv
│   ├── kiem_cheo_5_gap_v5_3.csv
│   ├── ma_tran_nham_lan_v5_3.csv
│   ├── bang_doi_chung_v5_3.csv
│   └── qaoa_9q.csv
├── scripts/
│   ├── tinh_csi.py                     # Tính lại chỉ số CSI
│   ├── chay_lai_classify.py            # Chạy lại quy tắc từ khóa gán lĩnh vực
│   ├── do_thoi_gian.py                 # Đo thời gian huấn luyện và dự đoán
│   └── qaoa_qubo_9q.py                 # Chạy QUBO và QAOA mô phỏng
├── docs/                               # Hình dùng trong ứng dụng và báo cáo
├── nhat_ky/
│   └── nhat_ky_cong_bo.csv             # Nhật ký từng bước xử lý dữ liệu (không ghi giá trị gốc)
└── .streamlit/config.toml              # Màu giao diện
```

## Cài đặt và chạy thử

Yêu cầu: Python 3.10 trở lên. Nhóm đã chạy trên Python 3.15.1 (máy tính chỉ số CSI); ứng dụng trên mạng chạy Python 3.14.

Giải nén tệp `AQ2026-R2-163-Ma_nguon.zip` (chuột phải, Extract All), rồi mở PowerShell trong thư mục vừa giải nén, nơi có `app.py`. Chạy lần lượt:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Trên macOS hoặc Linux, thay dòng thứ hai bằng `source .venv/bin/activate`. Trình duyệt mở `http://localhost:8501`. Dừng bằng Ctrl + C.

Máy có AVX-512 cần đặt biến môi trường trước khi chạy, xem mục 7 của `HUONG_DAN`.

## Dữ liệu

Kho chỉ chứa bản công bố đã ẩn danh (data/CSI_Public_v5.3_cong_bo_chuan.xlsx) và tệp nhãn vàng rút gọn (data/Nhan_vang_chot.xlsx, chỉ cột ID, KN1 đến KN7, không có nội dung phản ánh). Tab 1 đọc bản công bố; Tab 2, 3, 4 đọc các tệp trong ket_qua/.

.gitignore chặn mọi tệp xlsx khác và csv trong data/. Bản nội bộ (giữ URL và địa danh gốc) và tệp nhãn vàng đầy đủ không đưa lên kho. Ứng dụng và báo cáo chỉ dùng bản đã ẩn danh. Nhóm rà danh sách tệp trên kho trước mỗi mốc nộp.
## Quy ước làm việc nhóm

1. Mỗi người chỉ sửa tệp tab mình phụ trách. Muốn sửa `app.py`, `_khung.py` hay `data_loader.py` thì báo Nhung trước.
2. Ưu tiên commit từ máy bằng git. Nếu có tệp phải tải trực tiếp qua giao diện web, người tải ghi rõ trong thông điệp commit đã tải tệp nào và lý do. Thông điệp commit nói rõ đã làm gì, ví dụ tab4: thêm hàm lập ma trận QUBO
3. Kéo bản mới (`git pull`) trước khi bắt đầu làm, đẩy lên (`git push`) sau mỗi phần chạy được.
4. Chạy `streamlit run app.py` trên máy trước khi đẩy lên. Không đẩy mã làm hỏng ứng dụng.
5. Mỗi tab có khối "Việc còn lại": đánh dấu xong thì xóa dòng đó, hết việc thì xóa cả khối.
6. Thư viện mới cần dùng thì thêm vào `requirements.txt` trong cùng commit.

Lịch sử commit là bằng chứng quá trình làm việc theo Điều 16.4 Thể lệ, nên mỗi thành viên cần có commit của chính mình.

## Thành viên

| Thành viên | Vai trò |
|---|---|
| Thịnh (đội trưởng) | Chính sách, công thức chỉ số |
| Đức Anh | Dữ liệu |
| Phương Linh | NLP, gán nhãn |
| Minh Thư | Tối ưu lượng tử (QUBO, QAOA, QSVC) |
| Nhung | Ứng dụng, trình bày |

Giảng viên hướng dẫn: TS. Hà Thị Đoan Trang.
