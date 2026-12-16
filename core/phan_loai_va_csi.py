"""Mô-đun Bước 3 & Bước 4: Nạp tệp mô hình (hoặc huấn luyện chuẩn v5.3), giải thích từ khóa (B3) và tính CSI.

Dự án: CSI-Public (Đội Bunny Squad - AQ2026-163)
"""
from __future__ import annotations

import json
from pathlib import Path
import unicodedata

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

KHIA_CANH_CHINH = ["KN3", "KN4"]

KHIA_CANH_TEN = {
    "KN3": "Độ tin cậy kỹ thuật",
    "KN4": "Thời gian xử lý",
}


def nfc(s) -> str:
    """Chuẩn hóa chuỗi văn bản về dạng Unicode NFC."""
    return unicodedata.normalize("NFC", "" if pd.isna(s) else str(s))


def tao_pipeline() -> Pipeline:
    """Khởi tạo pipeline phân loại văn bản chuẩn v5.3 (TF-IDF + Hồi quy Logistic)."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=1000, ngram_range=(1, 2), min_df=2)),
        ("clf", LogisticRegression(class_weight="balanced", random_state=42)),
    ])


def _doc_cm_tu_csv(file_cm: Path) -> dict:
    """Đọc ma trận nhầm lẫn từ tệp CSV và tính độ nhạy (TPR), tỷ lệ dương tính giả (FPR)."""
    if not file_cm.exists():
        raise ValueError("Thiếu tệp ma trận nhầm lẫn (TPR, FPR) đi kèm mô hình. Kiểm tra thư mục ket_qua/.")
    mt = pd.read_csv(file_cm, encoding="utf-8-sig")
    mt.columns = [str(c).strip() for c in mt.columns]
    if "mo_hinh" in mt.columns:
        mt = mt[mt["mo_hinh"].astype(str).str.strip() == "TF-IDF + LR"]
    mt["khia_canh"] = mt["khia_canh"].astype(str).str.strip()
    mt = mt.set_index("khia_canh")

    cm_info = {}
    for kn in KHIA_CANH_CHINH:
        if kn not in mt.index:
            raise ValueError(f"Thiếu TPR, FPR của {kn} đi kèm mô hình.")
        tp = int(mt.loc[kn, "TP"])
        fn = int(mt.loc[kn, "FN"])
        fp = int(mt.loc[kn, "FP"])
        tn = int(mt.loc[kn, "TN"])
        p_tot = tp + fn
        n_tot = fp + tn
        tpr = tp / p_tot if p_tot > 0 else 0.0
        fpr = fp / n_tot if n_tot > 0 else 0.0
        if tpr <= fpr:
            raise ValueError(f"Không hiệu chỉnh được {kn} vì TPR bằng hoặc nhỏ hơn FPR.")
        cm_info[kn] = {"TP": tp, "P": p_tot, "FP": fp, "N": n_tot, "TPR": tpr, "FPR": fpr}
    return cm_info


def huan_luyen_mo_hinh_va_nap_cm(root_dir: Path) -> tuple[dict[str, Pipeline], dict]:
    """Ưu tiên nạp tệp mô hình đóng gói sẵn tại models/mo_hinh_csi.joblib.
    Nếu chưa có tệp rời, tự huấn luyện từ 213 dòng nhãn vàng v5.3 và lưu ra models/mo_hinh_csi.joblib.
    """
    models_dir = root_dir / "models"
    file_model_joblib = models_dir / "mo_hinh_csi.joblib"
    file_cm_json = models_dir / "thong_so_hieu_chinh.json"
    file_cm_csv = root_dir / "ket_qua" / "ma_tran_nham_lan_v5_3.csv"

    if file_model_joblib.exists():
        try:
            loaded = joblib.load(file_model_joblib)
        except Exception as exc:
            raise ValueError(
                f"Không tải được mô hình tại {file_model_joblib.name}. "
                f"Kiểm tra tệp và phiên bản scikit-learn {sklearn.__version__}. Chi tiết: {exc}"
            ) from exc

        if not isinstance(loaded, dict) or not all(k in loaded for k in KHIA_CANH_CHINH):
            raise ValueError("Tệp mô hình không đúng định dạng (cần dictionary chứa tối thiểu KN3 và KN4).")

        if file_cm_json.exists():
            cm_raw = json.loads(file_cm_json.read_text(encoding="utf-8"))
            cm_info = {}
            for kn in KHIA_CANH_CHINH:
                if kn not in cm_raw:
                    raise ValueError(f"Thiếu TPR, FPR của {kn} trong thong_so_hieu_chinh.json.")
                info = cm_raw[kn]
                if float(info["TPR"]) <= float(info["FPR"]):
                    raise ValueError(f"Không hiệu chỉnh được {kn} vì TPR bằng hoặc nhỏ hơn FPR.")
                cm_info[kn] = {
                    "TP": int(info.get("TP", 0)),
                    "P": int(info.get("P", 100)),
                    "FP": int(info.get("FP", 0)),
                    "N": int(info.get("N", 100)),
                    "TPR": float(info["TPR"]),
                    "FPR": float(info["FPR"]),
                }
        else:
            cm_info = _doc_cm_tu_csv(file_cm_csv)

        cm_info["_nguon_mo_hinh"] = f"models/{file_model_joblib.name}"
        return loaded, cm_info

    file_cb = root_dir / "data" / "CSI_Public_v5.3_cong_bo_chuan.xlsx"
    file_nv = root_dir / "data" / "Nhan_vang_chot.xlsx"

    if not (file_cb.exists() and file_nv.exists() and file_cm_csv.exists()):
        raise ValueError(
            f"Không tải được mô hình. Kiểm tra tệp và phiên bản scikit-learn {sklearn.__version__}."
        )

    d = pd.read_excel(file_cb, sheet_name="du_lieu")
    d = d[d["giu_lai"].astype(str).str.strip().str.upper().isin(["CÓ", "CO", "1", "TRUE"])].copy()
    d["id"] = d["id"].astype(str).str.strip()
    d = d.sort_values("id").reset_index(drop=True)
    d["text_nfc"] = (
        d["tieu_de_an_danh"].fillna("").astype(str) + " - " + d["noi_dung_an_danh"].fillna("").astype(str)
    ).apply(nfc)

    g = pd.read_excel(file_nv, usecols=["ID"] + KHIA_CANH_CHINH)
    g = g.rename(columns={"ID": "id"})
    g["id"] = g["id"].astype(str).str.strip()
    for kn in KHIA_CANH_CHINH:
        g[kn] = g[kn].astype(str).str.strip().str.upper()

    m = d.merge(g, on="id", how="inner")

    models: dict[str, Pipeline] = {}
    for kn in KHIA_CANH_CHINH:
        y = (m[kn] == "X").astype(int)
        models[kn] = tao_pipeline().fit(m["text_nfc"], y)

    cm_info = _doc_cm_tu_csv(file_cm_csv)
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, file_model_joblib)
    cm_info["_nguon_mo_hinh"] = f"models/{file_model_joblib.name} (chuẩn v5.3)"
    return models, cm_info


def gan_nhan_vang_neu_co(df_sach: pd.DataFrame, root_dir: Path) -> pd.DataFrame:
    """Trường hợp (a) ô 4 sơ đồ: nếu tệp nạp có cột `id` khớp với tệp nhãn vàng chốt (`data/Nhan_vang_chot.xlsx`),
    đánh dấu `co_nhan_vang = True` và lưu nhãn người gán (`KN3_nhan_vang`, `KN4_nhan_vang`) để không dự đoán đè.
    """
    df_out = df_sach.copy()
    df_out["co_nhan_vang"] = False
    for kn in KHIA_CANH_CHINH:
        df_out[f"{kn}_nhan_vang"] = np.nan

    file_nv = root_dir / "data" / "Nhan_vang_chot.xlsx"
    if "id" not in df_out.columns or not file_nv.exists():
        return df_out

    g = pd.read_excel(file_nv, usecols=["ID"] + KHIA_CANH_CHINH)
    g = g.rename(columns={"ID": "id"})
    g["id"] = g["id"].astype(str).str.strip()
    for kn in KHIA_CANH_CHINH:
        g[f"{kn}_nv"] = (g[kn].astype(str).str.strip().str.upper() == "X").astype(int)

    df_out["_id_norm"] = df_out["id"].astype(str).str.strip()
    merged = df_out.merge(g[["id", "KN3_nv", "KN4_nv"]], left_on="_id_norm", right_on="id", how="left", suffixes=("", "_g"))
    df_out["co_nhan_vang"] = merged["KN3_nv"].notna().to_numpy()
    df_out["KN3_nhan_vang"] = merged["KN3_nv"].to_numpy()
    df_out["KN4_nhan_vang"] = merged["KN4_nv"].to_numpy()
    df_out = df_out.drop(columns=["_id_norm"])
    return df_out


def du_doan_bang(df_sach: pd.DataFrame, models: dict[str, Pipeline], root_dir: Path | None = None) -> pd.DataFrame:
    """Bước 3: Dự đoán thuần bằng mô hình (nhãn 1/0 và xác suất lớp X) cho KN3, KN4.
    Đồng thời gắn thông tin nhãn vàng (nếu tệp nạp có các dòng thuộc tệp nhãn vàng chốt).
    """
    if root_dir is not None:
        df_out = gan_nhan_vang_neu_co(df_sach, root_dir)
        if "id" in df_out.columns:
            df_out["id"] = df_out["id"].astype(str).str.strip()
            df_out = df_out.sort_values("id").reset_index(drop=True)
    else:
        df_out = df_sach.copy()
        if "co_nhan_vang" not in df_out.columns:
            df_out["co_nhan_vang"] = False

    texts = df_out["text_nfc"].fillna("").astype(str).apply(nfc)
    for kn in KHIA_CANH_CHINH:
        pipe = models[kn]
        df_out[f"{kn}_du_doan"] = pipe.predict(texts).astype(int)
        df_out[f"{kn}_xac_suat"] = pipe.predict_proba(texts)[:, 1]
    return df_out


def giai_thich_mot_phan_anh(van_ban: str, models: dict[str, Pipeline], top_k: int = 6) -> dict:
    """Nhánh phụ 3a (B3): Dự đoán thuần từ mô hình và trích xuất đóng góp TF-IDF * hệ số hồi quy cho KN3, KN4."""
    text_clean = nfc(van_ban).strip()

    ket_qua = {}
    for kn in KHIA_CANH_CHINH:
        if kn not in models:
            continue
        pipe = models[kn]
        prob = float(pipe.predict_proba([text_clean])[0, 1])
        pred = int(pipe.predict([text_clean])[0])

        contribs = []
        if hasattr(pipe, "named_steps") and "tfidf" in pipe.named_steps and "clf" in pipe.named_steps:
            vec = pipe.named_steps["tfidf"]
            clf = pipe.named_steps["clf"]
            X_vec = vec.transform([text_clean])
            feature_names = vec.get_feature_names_out()
            if hasattr(clf, "coef_"):
                coefs = clf.coef_[0]
                nz_idx = X_vec.nonzero()[1]
                for idx in nz_idx:
                    term = str(feature_names[idx]).strip()
                    score = float(X_vec[0, idx] * coefs[idx])
                    contribs.append((term, score))

        contribs.sort(key=lambda x: x[1], reverse=True)
        tu_tang_x = [(w, round(s, 4)) for w, s in contribs if s > 0][:top_k]
        tu_giam_x = [(w, round(s, 4)) for w, s in reversed(contribs) if s < 0][:top_k]

        prob_pct = round(prob * 100, 1)
        if pred == 1:
            trang_thai = "co_van_de"
            nhan_hien = "Có X"
        else:
            trang_thai = "binh_thuong"
            nhan_hien = "Không X"

        ket_qua[kn] = {
            "ten": KHIA_CANH_TEN[kn],
            "nhan": nhan_hien,
            "trang_thai": trang_thai,
            "xac_suat_X": prob_pct,
            "tu_tang_X": tu_tang_x,
            "tu_giam_X": tu_giam_x,
        }
    return ket_qua


def _forman(q: float, tpr: float, fpr: float) -> tuple[float, bool, bool]:
    """Hiệu chỉnh tỷ lệ dự đoán thô q theo công thức Forman (2008) và cắt về [0, 1]."""
    raw = (q - fpr) / (tpr - fpr)
    return min(max(raw, 0.0), 1.0), (raw < 0.0), (raw > 1.0)


def _tinh_s_ket_hop(sub: pd.DataFrame, kn: str, tpr: float, fpr: float) -> tuple[float, float, bool, bool]:
    """Tính s_{jk} theo đúng công thức chuẩn:
    - Nếu có nhãn vàng: s = (x_that + p_hat * n_chua) / N_j, với p_hat hiệu chỉnh Forman trên phần chưa nhãn.
    - Nếu không có nhãn vàng: s = p_hat hiệu chỉnh Forman trên toàn bộ N_j dòng.
    """
    n = len(sub)
    has_gold = "co_nhan_vang" in sub.columns and f"{kn}_nhan_vang" in sub.columns
    if has_gold:
        vang = sub["co_nhan_vang"].to_numpy(dtype=bool)
    else:
        vang = np.zeros(n, dtype=bool)

    nv = int(vang.sum())
    nc = int((~vang).sum())
    x_that = int(sub.loc[vang, f"{kn}_nhan_vang"].sum()) if nv > 0 else 0

    if nc == 0:
        q_unlabeled = 0.0
        return x_that / n, q_unlabeled, False, False

    q_unlabeled = float(sub.loc[~vang, f"{kn}_du_doan"].mean())
    p_hat, c0, c1 = _forman(q_unlabeled, tpr, fpr)
    s_val = (x_that + p_hat * nc) / n
    return s_val, q_unlabeled, c0, c1


def tinh_csi_cho_bang(
    df_pred: pd.DataFrame,
    cm_info: dict,
    so_lan_bootstrap: int = 2000,
    seed: int = 42,
) -> pd.DataFrame:
    """Bước 4: Tính CSI theo lĩnh vực (nhom_thu_tuc), kết hợp nhãn vàng (nếu có) + hiệu chỉnh Forman + Bootstrap 95%."""
    rng = np.random.default_rng(seed)

    def rut_tpr_fpr(kn: str) -> tuple[float, float]:
        P = cm_info[kn]["P"]
        N = cm_info[kn]["N"]
        tpr0 = cm_info[kn]["TPR"]
        fpr0 = cm_info[kn]["FPR"]
        for _ in range(500):
            t = rng.binomial(P, tpr0) / P
            f = rng.binomial(N, fpr0) / N
            if t > f:
                return t, f
        return tpr0, fpr0

    def s_boot(vang: np.ndarray, xthat: np.ndarray, pred: np.ndarray, idx: np.ndarray, t: float, f: float) -> tuple[float, bool, bool]:
        v = vang[idx]
        n_sub = len(idx)
        x = int(xthat[idx].sum())
        chua = ~v
        nc = int(chua.sum())
        if nc == 0:
            return x / n_sub, False, False
        q = float(pred[idx][chua].mean())
        p, c0, c1 = _forman(q, t, f)
        return (x + p * nc) / n_sub, c0, c1

    rows = []
    for lv, sub in df_pred.groupby("nhom_thu_tuc", dropna=False):
        n = len(sub)
        if n == 0:
            continue

        has_gold = "co_nhan_vang" in sub.columns
        vang_arr = sub["co_nhan_vang"].to_numpy(dtype=bool) if has_gold else np.zeros(n, dtype=bool)
        nv = int(vang_arr.sum())

        s_vals = {}
        q_vals = {}
        for kn in KHIA_CANH_CHINH:
            s_v, q_v, _, _ = _tinh_s_ket_hop(sub, kn, cm_info[kn]["TPR"], cm_info[kn]["FPR"])
            s_vals[kn] = s_v
            q_vals[kn] = q_v

        csi_val = 100.0 * (1.0 - 0.5 * s_vals["KN3"] - 0.5 * s_vals["KN4"])

        xthat3 = ((sub["KN3_nhan_vang"] == 1) & sub["co_nhan_vang"]).to_numpy(dtype=int) if has_gold and "KN3_nhan_vang" in sub.columns else np.zeros(n, dtype=int)
        xthat4 = ((sub["KN4_nhan_vang"] == 1) & sub["co_nhan_vang"]).to_numpy(dtype=int) if has_gold and "KN4_nhan_vang" in sub.columns else np.zeros(n, dtype=int)
        pred3 = sub["KN3_du_doan"].to_numpy(dtype=int)
        pred4 = sub["KN4_du_doan"].to_numpy(dtype=int)

        csi_b = np.empty(so_lan_bootstrap, dtype=float)
        dem_cat = {"KN3": 0, "KN4": 0}

        for b in range(so_lan_bootstrap):
            idx = rng.integers(0, n, n)
            t3, f3 = rut_tpr_fpr("KN3")
            p3, c30, c31 = s_boot(vang_arr, xthat3, pred3, idx, t3, f3)
            dem_cat["KN3"] += int(c30 or c31)

            t4, f4 = rut_tpr_fpr("KN4")
            p4, c40, c41 = s_boot(vang_arr, xthat4, pred4, idx, t4, f4)
            dem_cat["KN4"] += int(c40 or c41)

            csi_b[b] = 100.0 * (1.0 - 0.5 * p3 - 0.5 * p4)

        ghi_chu = []
        if n < 30:
            ghi_chu.append("Cỡ mẫu nhỏ (<30)")
        if 0 < nv < 10:
            ghi_chu.append("Ít nhãn vàng")
        for kn in KHIA_CANH_CHINH:
            if dem_cat[kn] > so_lan_bootstrap * 0.1:
                ghi_chu.append(f"{kn}: p chạm biên, KTC chỉ để tham khảo")

        rows.append({
            "linh_vuc": str(lv),
            "N_j": int(n),
            "so_nhan_vang": int(nv),
            "KN3_ty_le_du_doan_X": round(q_vals["KN3"], 4),
            "KN4_ty_le_du_doan_X": round(q_vals["KN4"], 4),
            "s_KN3": round(s_vals["KN3"], 4),
            "s_KN4": round(s_vals["KN4"], 4),
            "CSI": round(csi_val, 2),
            "can_duoi": round(float(np.percentile(csi_b, 2.5)), 2),
            "can_tren": round(float(np.percentile(csi_b, 97.5)), 2),
            "ghi_chu": "; ".join(ghi_chu),
        })

    kq = pd.DataFrame(rows).sort_values("N_j", ascending=False).reset_index(drop=True)
    return kq
