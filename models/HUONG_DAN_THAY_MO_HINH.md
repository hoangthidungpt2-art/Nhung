# Hướng dẫn thay thế mô hình mới (Linh -> App CSI-Public)

1. **Tệp mô hình chính (`models/mo_hinh_csi.joblib`):**
   - Lưu bằng `joblib.dump(models_dict, "models/mo_hinh_csi.joblib")`.
   - `models_dict` là dictionary có các khóa `"KN3"`, `"KN4"` (bắt buộc), mỗi giá trị là một mô hình/pipeline scikit-learn có hàm `.predict(texts)` và `.predict_proba(texts)`.
2. **Thông số hiệu chỉnh Forman (`models/thong_so_hieu_chinh.json` — tùy chọn):**
   - Nếu mô hình mới thay đổi `TPR`, `FPR` trên tập nhãn vàng, đặt thêm tệp `models/thong_so_hieu_chinh.json` theo đúng số thực tế của bộ chuẩn `v5.3` (KN3: 62 trên 90 ca X, 23 trên 123 ca không X; KN4: 37 trên 55 ca X, 16 trên 158 ca không X):
     ```json
     {
       "KN3": {"TP": 62, "P": 90, "FP": 23, "N": 123, "TPR": 0.6889, "FPR": 0.1870},
       "KN4": {"TP": 37, "P": 55, "FP": 16, "N": 158, "TPR": 0.6727, "FPR": 0.1013}
     }
     ```
   - Nếu không có tệp JSON này, ứng dụng tự đọc `ket_qua/ma_tran_nham_lan_v5_3.csv`.
3. **Cách thay thế:** Chỉ cần chép đè `mo_hinh_csi.joblib` vào thư mục `models/` và khởi động lại ứng dụng (`streamlit run app.py`).
