import os
import numpy as np
import unicodedata
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

KN = [f"KN{i}" for i in range(1, 8)]


def nfc(s):
    return unicodedata.normalize("NFC", str(s))


# --- Đọc v5.3 công bố ---
PHIEN_BAN = "v5_3"
FILE_V = "data/CSI_Public_v5.3_cong_bo_chuan.xlsx"
d = pd.read_excel(FILE_V, sheet_name="du_lieu")
d = d[d["giu_lai"] == "Có"].copy()
d["id"] = d["id"].astype(str).str.strip()
d = d.sort_values("id").reset_index(drop=True)

# --- Văn bản: giống notebook của Linh ---
raw = (d["tieu_de_an_danh"].fillna("").astype(str) + " - "
       + d["noi_dung_an_danh"].fillna("").astype(str))
d["text_nfc"] = raw.apply(nfc)

# --- Nhãn vàng: chỉ lấy ID và KN1..KN7 ---
g = pd.read_excel("data/Nhan_vang_chot.xlsx", usecols=["ID"] + KN)
g = g.rename(columns={"ID": "id"})
g["id"] = g["id"].astype(str).str.strip()
for k in KN:
    g[k] = g[k].astype(str).str.strip().str.upper()

m = d.merge(g, on="id", how="left")
m["co_nhan_vang"] = m["KN3"].notna()

# --- Kiểm tra ghép ---
assert len(m) == 962, len(m)
assert int(m["co_nhan_vang"].sum()) == 213
assert int((m["KN3"] == "X").sum()) == 90
assert int((m["KN4"] == "X").sum()) == 55

print("Kiểm tra ghép nhãn vàng: đạt")

CHO_PHEP = {
    "Hộ tịch, cư trú, căn cước": 232,
    "Đất đai, nhà ở": 200,
    "Khác, chưa phân loại": 192,
    "Bảo hiểm xã hội, y tế, thất nghiệp": 130,
    "Thuế, phí, lệ phí": 77,
    "Giáo dục, y tế, lao động khác": 53,
    "Doanh nghiệp, hộ kinh doanh": 41,
    "Kỹ thuật cổng, tài khoản": 37,
}
thuc = m["nhom_thu_tuc"].value_counts().to_dict()
print("--- Số dòng từng lĩnh vực (thực tế / cô dặn) ---")
for lv, n_co in CHO_PHEP.items():
    n_tt = thuc.get(lv, 0)
    print(f"{lv}: {n_tt} / {n_co}", "OK" if n_tt == n_co else "<-- LỆCH, báo cô")

def tao_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=1000, ngram_range=(1, 2), min_df=2)),
        ("clf", LogisticRegression(class_weight="balanced", random_state=42)),
    ])


# --- Huấn luyện trên 213 dòng nhãn vàng, dự đoán dòng còn lại ---
vang = m["co_nhan_vang"]
for kn in ["KN3", "KN4"]:
    y = (m.loc[vang, kn] == "X").astype(int)
    pipe = tao_pipeline().fit(m.loc[vang, "text_nfc"], y)
    m[kn + "_du_doan"] = pipe.predict(m["text_nfc"])
    chua = ~vang
    print(kn, "| dòng chưa nhãn:", int(chua.sum()),
          "| dự đoán X:", int(m.loc[chua, kn + "_du_doan"].sum()))    
# --- Ma trận nhầm lẫn đọc từ ket_qua/, không gõ tay: (TP, P, FP, N) ---
mt = pd.read_csv("ket_qua/ma_tran_nham_lan_v5_3.csv", encoding="utf-8-sig")
mt.columns = [str(c).strip() for c in mt.columns]
if "mo_hinh" in mt.columns:                      # Linh sắp thêm cột này
    mt = mt[mt["mo_hinh"].astype(str).str.strip() == "TF-IDF + LR"]
mt["khia_canh"] = mt["khia_canh"].astype(str).str.strip()
assert mt["khia_canh"].is_unique, "Ma trận có nhiều hơn một dòng cho một khía cạnh"
mt = mt.set_index("khia_canh")
CM = {
    kn: (int(mt.loc[kn, "TP"]), int(mt.loc[kn, "TP"] + mt.loc[kn, "FN"]),
         int(mt.loc[kn, "FP"]), int(mt.loc[kn, "FP"] + mt.loc[kn, "TN"]))
    for kn in ["KN3", "KN4"]
}
for kn in ["KN3", "KN4"]:
    n_x = int((m[kn] == "X").sum())          # số ca X đếm từ nhãn vàng, không gõ tay
    assert CM[kn][1] == n_x, f"{kn}: ma trận có {CM[kn][1]} ca X, nhãn vàng có {n_x}"
    tong_o = sum(int(mt.loc[kn, c]) for c in ("TP", "FP", "FN", "TN"))
    assert tong_o == int(m["co_nhan_vang"].sum()), f"{kn}: tổng 4 ô {tong_o} khác số dòng nhãn vàng"
print("Ma trận dùng để hiệu chỉnh:", CM)
TPR = {k: v[0] / v[1] for k, v in CM.items()}
FPR = {k: v[2] / v[3] for k, v in CM.items()}


def forman(q, tpr, fpr):
    raw = (q - fpr) / (tpr - fpr)
    return min(max(raw, 0.0), 1.0), (raw < 0 or raw > 1)


def tinh_s(sub, kn):
    vang = sub["co_nhan_vang"]
    n = len(sub)
    x_that = int((sub.loc[vang, kn] == "X").sum())
    chua = sub[~vang]
    if len(chua) == 0:                      # lĩnh vực không có dòng chưa nhãn
        return x_that / n, False
    q = chua[kn + "_du_doan"].mean()
    p, cat = forman(q, TPR[kn], FPR[kn])
    return (x_that + p * len(chua)) / n, cat


def csi(s3, s4):
    return 100 * (1 - 0.5 * s3 - 0.5 * s4)


hang = []
for lv, sub in m.groupby("nhom_thu_tuc", dropna=False):
    s3, c3 = tinh_s(sub, "KN3")
    s4, c4 = tinh_s(sub, "KN4")
    hang.append({
        "linh_vuc": lv,
        "N_j": len(sub),
        "so_nhan_vang": int(sub["co_nhan_vang"].sum()),
        "s_KN3": round(s3, 4),
        "s_KN4": round(s4, 4),
        "CSI": round(csi(s3, s4), 2),
        "p_bi_cat": int(c3) + int(c4),
        "ghi_chu": "cỡ mẫu nhỏ" if len(sub) < 30 else "",
    })

kq = pd.DataFrame(hang)
print(kq.to_string(index=False))
print("Tổng N_j:", kq["N_j"].sum())
print("Tổng nhãn vàng:", kq["so_nhan_vang"].sum())
# --- Bootstrap 2.000 lần, cố định seed ---
B = 2000
rng = np.random.default_rng(42)
PN = {k: (v[1], v[3]) for k, v in CM.items()}   # (số dương thật, số âm thật) lấy từ ma trận

def rut_tpr_fpr(kn):
    P, N = PN[kn]
    while True:                              # rút lại nếu TPR <= FPR
        t = rng.binomial(P, TPR[kn]) / P
        f = rng.binomial(N, FPR[kn]) / N
        if t > f:
            return t, f


def s_boot(vang, xthat, pred, idx, t, f):
    v = vang[idx]
    n = len(idx)
    x = int(xthat[idx].sum())
    chua = ~v
    nc = int(chua.sum())
    if nc == 0:
        return x / n, False, False
    q = pred[idx][chua].mean()
    raw = (q - f) / (t - f)
    p = min(max(raw, 0.0), 1.0)
    return (x + p * nc) / n, raw < 0, raw > 1   # (s, cắt về 0, cắt về 1)


ket = []
for lv, sub in m.groupby("nhom_thu_tuc", dropna=False):
    vang = sub["co_nhan_vang"].to_numpy()
    n = len(sub)
    nv = int(vang.sum())
    nc = int((~vang).sum())
    dong = {"linh_vuc": lv, "so_dong_chua_nhan": nc}
    du, dem = {}, {}
    for kn in ["KN3", "KN4"]:
        xthat = ((sub[kn] == "X") & sub["co_nhan_vang"]).to_numpy()
        pred = sub[kn + "_du_doan"].to_numpy()
        du[kn] = (xthat, pred)
        dem[kn] = [0, 0]
        dong[kn + "_so_X_nhan_vang"] = int(xthat.sum())
        dong[kn + "_ty_le_X_nhan_vang"] = round(xthat.sum() / nv, 4) if nv else np.nan
        dong[kn + "_ty_le_du_doan_X"] = round(float(pred[~vang].mean()), 4) if nc else np.nan
    csi_b = []
    for _ in range(B):
        idx = rng.integers(0, n, n)
        s = {}
        for kn in ["KN3", "KN4"]:
            t, f = rut_tpr_fpr(kn)
            s[kn], c0, c1 = s_boot(vang, du[kn][0], du[kn][1], idx, t, f)
            dem[kn][0] += int(c0)
            dem[kn][1] += int(c1)
        csi_b.append(csi(s["KN3"], s["KN4"]))
    ghi = []
    if n < 30:
        ghi.append("cỡ mẫu nhỏ")
    if nv < 10:
        ghi.append("ít nhãn vàng")
    for kn in ["KN3", "KN4"]:
        if dem[kn][0] + dem[kn][1] > 200:
            ghi.append(kn + ": p chạm biên, khoảng tin cậy chỉ để tham khảo")
    dong.update({
        "can_duoi": round(float(np.percentile(csi_b, 2.5)), 2),
        "can_tren": round(float(np.percentile(csi_b, 97.5)), 2),
        "KN3_cat_ve_0": dem["KN3"][0], "KN3_cat_ve_1": dem["KN3"][1],
        "KN4_cat_ve_0": dem["KN4"][0], "KN4_cat_ve_1": dem["KN4"][1],
        "ghi_chu": "; ".join(ghi),
    })
    ket.append(dong)

out = kq[["linh_vuc", "N_j", "so_nhan_vang", "s_KN3", "s_KN4", "CSI"]].merge(
    pd.DataFrame(ket), on="linh_vuc")
cot = ["linh_vuc", "N_j", "so_nhan_vang", "so_dong_chua_nhan",
       "KN3_so_X_nhan_vang", "KN3_ty_le_X_nhan_vang", "KN3_ty_le_du_doan_X",
       "KN4_so_X_nhan_vang", "KN4_ty_le_X_nhan_vang", "KN4_ty_le_du_doan_X",
       "s_KN3", "s_KN4", "CSI", "can_duoi", "can_tren",
       "KN3_cat_ve_0", "KN3_cat_ve_1", "KN4_cat_ve_0", "KN4_cat_ve_1", "ghi_chu"]
out = out[cot]
os.makedirs("ket_qua", exist_ok=True)
# --- Kiểm chéo 5 gập trên 213 dòng nhãn vàng (giống notebook của Linh) ---
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict

vv = m[m["co_nhan_vang"]].copy()
X_cv = vv["text_nfc"]
groups = vv["ma_nhom_vu_viec"].fillna("UNKNOWN")
sgkf = StratifiedGroupKFold(n_splits=5)

dong_cv = {}
for kn in ["KN3", "KN4"]:
    y_cv = (vv[kn] == "X").astype(int)
    pred_cv = cross_val_predict(tao_pipeline(), X_cv, y_cv, cv=sgkf, groups=groups)
    vv[kn + "_x_that"] = y_cv.to_numpy()
    vv[kn + "_x_cv"] = pred_cv

kc = vv.groupby("nhom_thu_tuc").agg(
    so_dong_nhan_vang=("id", "count"),
    KN3_X_that=("KN3_x_that", "sum"), KN3_X_du_doan_cheo=("KN3_x_cv", "sum"),
    KN4_X_that=("KN4_x_that", "sum"), KN4_X_du_doan_cheo=("KN4_x_cv", "sum"),
).reset_index().rename(columns={"nhom_thu_tuc": "linh_vuc"})
kc["KN3_lech"] = kc["KN3_X_du_doan_cheo"] - kc["KN3_X_that"]
kc["KN4_lech"] = kc["KN4_X_du_doan_cheo"] - kc["KN4_X_that"]
print("--- Kiểm chéo 5 gập: số ca X thật so với mô hình dự đoán ---")
print(kc.to_string(index=False))
print("Tổng KN3 X thật:", int(kc["KN3_X_that"].sum()), "| dự đoán chéo:", int(kc["KN3_X_du_doan_cheo"].sum()))
print("Tổng KN4 X thật:", int(kc["KN4_X_that"].sum()), "| dự đoán chéo:", int(kc["KN4_X_du_doan_cheo"].sum()))
out.to_csv(f"ket_qua/csi_theo_linh_vuc_v5_3.csv", index=False, encoding="utf-8-sig")
print(out[["linh_vuc", "CSI", "can_duoi", "can_tren", "KN3_cat_ve_0",
           "KN3_cat_ve_1", "KN4_cat_ve_0", "KN4_cat_ve_1"]].to_string(index=False))
print(out[["linh_vuc", "ghi_chu"]].to_string(index=False))
kc.to_csv(f"ket_qua/kiem_cheo_5_gap_v5_3.csv", index=False, encoding="utf-8-sig")
print(f"Đã ghi: ket_qua/csi_theo_linh_vuc_v5_3.csv và ket_qua/kiem_cheo_5_gap_v5_3.csv")