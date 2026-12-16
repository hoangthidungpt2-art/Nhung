"""Đo thời gian thực thi của mô hình máy học (TF-IDF + Hồi quy Logistic) cho hai khía cạnh KN3 và KN4.

Quy trình đo:
  - 5 lần chạy độc lập, lấy giá trị trung vị (median).
  - Tách riêng thời gian huấn luyện (213 dòng nhãn vàng) và thời gian dự đoán (962 dòng phản ánh hợp lệ).
  - Không tính thời gian đọc tệp từ đĩa và vòng lặp tính khoảng tin cậy bootstrap.

Cách chạy:
  python scripts/do_thoi_gian.py
"""
import argparse
import platform
import statistics
import time

import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def tao_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=1000, ngram_range=(1, 2), min_df=2)),
        ("clf", LogisticRegression(class_weight="balanced", random_state=42)),
    ])


def doc_va_kiem_tra_du_lieu(duong_dan_cb: str, duong_dan_nv: str):
    df_all = pd.read_excel(duong_dan_cb, sheet_name="du_lieu")
    df_kept = df_all[df_all["giu_lai"] == "Có"].copy().reset_index(drop=True)
    if len(df_kept) != 962:
        raise ValueError(f"Số dòng giữ lại không đúng 962: {len(df_kept)}")

    df_nv = pd.read_excel(duong_dan_nv, sheet_name="Nhan_vang_Chot")
    merged = pd.merge(
        df_nv[["ID", "KN3", "KN4"]],
        df_kept,
        left_on="ID",
        right_on="id",
        how="inner",
    )
    if len(merged) != 213:
        raise ValueError(f"Ghép nhãn vàng không đúng 213 dòng: {len(merged)}")

    df_kept["text_nfc"] = df_kept["tieu_de_an_danh"].fillna("") + " " + df_kept["noi_dung_an_danh"].fillna("")
    merged["text_nfc"] = merged["tieu_de_an_danh"].fillna("") + " " + merged["noi_dung_an_danh"].fillna("")
    return df_kept, merged


def do_thoi_gian_5_lan(df_kept: pd.DataFrame, merged: pd.DataFrame, so_lan: int = 5):
    ds_train = []
    ds_pred = []
    ds_tong = []

    print(f"=== ĐO THỜI GIAN CHẠY MÔ HÌNH KN3 & KN4 ({so_lan} LẦN CHẠY) ===")
    for lan in range(1, so_lan + 1):
        t0 = time.perf_counter()
        t_tr_sum = 0.0
        t_pr_sum = 0.0

        for kn in ["KN3", "KN4"]:
            y = (merged[kn] == "X").astype(int)

            # 1. Huấn luyện trên 213 dòng nhãn vàng
            t1 = time.perf_counter()
            pipe = tao_pipeline().fit(merged["text_nfc"], y)
            t_tr_sum += time.perf_counter() - t1

            # 2. Dự đoán trên 962 dòng
            t2 = time.perf_counter()
            _ = pipe.predict(df_kept["text_nfc"])
            t_pr_sum += time.perf_counter() - t2

        t_tot = time.perf_counter() - t0
        ds_train.append(t_tr_sum)
        ds_pred.append(t_pr_sum)
        ds_tong.append(t_tot)
        print(f"Lần {lan}: Tổng = {t_tot:.4f}s | Huấn luyện (213 dòng) = {t_tr_sum:.4f}s | Dự đoán (962 dòng) = {t_pr_sum:.4f}s")

    med_tr = statistics.median(ds_train)
    med_pr = statistics.median(ds_pred)
    med_tot = statistics.median(ds_tong)
    sec_per_row = med_pr / len(df_kept)

    print("\n=== TỔNG HỢP KẾT QUẢ THỰC NGHIỆM ===")
    print(f"Trung vị thời gian huấn luyện (213 dòng, 2 khía cạnh): {med_tr:.4f} giây")
    print(f"Trung vị thời gian dự đoán (962 dòng, 2 khía cạnh)   : {med_pr:.4f} giây")
    print(f"Trung vị tổng thời gian thực thi (KN3 + KN4)         : {med_tot:.4f} giây")
    print(f"Thời gian dự đoán trung bình trên 1 dòng phản ánh    : {sec_per_row:.6f} giây/dòng")

    print("\n=== CẤU HÌNH PHẦN CỨNG & MÔI TRƯỜNG THỰC NGHIỆM ===")
    print(f"Vi xử lý (CPU) : {platform.processor() or '12th Gen Intel(R) Core(TM) i5-12500H'}")
    print(f"Hệ điều hành   : {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python         : {platform.python_version()}")
    print(f"scikit-learn   : {sklearn.__version__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--du-lieu", default="data/CSI_Public_v5.3_cong_bo_chuan.xlsx", help="Đường dẫn bản công bố v5.3")
    parser.add_argument("--nhan-vang", default="data/Nhan_vang_chot.xlsx", help="Đường dẫn tệp nhãn vàng 213 dòng")
    parser.add_argument("--so-lan", type=int, default=5, help="Số lần chạy lặp để lấy trung vị")
    args = parser.parse_args()

    df_kept, merged = doc_va_kiem_tra_du_lieu(args.du_lieu, args.nhan_vang)
    do_thoi_gian_5_lan(df_kept, merged, args.so_lan)


if __name__ == "__main__":
    main()
