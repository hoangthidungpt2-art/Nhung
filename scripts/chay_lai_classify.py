"""Chạy lại hàm classify của crawl_csi_v2.js để đối chiếu cột nhom_thu_tuc.

Quy tắc từ khóa lấy từ mã thu thập (không phải từ dữ liệu). Script đọc file dữ liệu
do người dùng truyền vào, ghi ra các dòng mà nhóm hiện tại khác nhóm khi chạy lại.
Không đọc, không ghi nội dung phản ánh ra file kết quả: chỉ có id và tên nhóm.

Dùng:
  python scripts/chay_lai_classify.py --dau-vao <file.xlsx> --dau-ra <ket_qua.csv>
"""
import argparse
import csv
import re
import unicodedata

import openpyxl

# Thứ tự quan trọng: nhóm khớp đầu tiên được chọn (giống crawl_csi_v2.js).
RULES = [
    ("Bảo hiểm xã hội, y tế, thất nghiệp", r"bảo hiểm|bhxh|bhyt|thất nghiệp|vssid|lương hưu"),
    ("Đất đai, nhà ở", r"đất|thửa|sổ đỏ|sổ hồng|bìa đỏ|quyền sử dụng|gcn|nhà ở|tách thửa|biến động|địa chính|vpđk"),
    ("Thuế, phí, lệ phí", r"thuế|etax|lệ phí|hóa đơn|quyết toán|nộp phí|phí "),
    ("Doanh nghiệp, hộ kinh doanh", r"doanh nghiệp|hộ kinh doanh|đăng ký kinh doanh|công ty|thành lập|kinh doanh"),
    ("Hộ tịch, cư trú, căn cước", r"khai sinh|khai tử|kết hôn|hộ tịch|cư trú|tạm trú|thường trú|căn cước|cccd|cmnd|định danh|hộ khẩu|lý lịch tư pháp|hôn nhân|trích lục|vneid"),
    ("Giáo dục, y tế, lao động khác", r"học sinh|giáo dục|trường|thi |y tế|bệnh viện|lao động|giấy phép lái xe|gplx|người có công|liệt sĩ"),
    ("Kỹ thuật cổng, tài khoản", r"cổng dịch vụ công|đăng nhập|tài khoản|mật khẩu|lỗi hệ thống|không truy cập|otp|xác thực|website|trang web|ứng dụng|không thể nộp|không nộp được|hệ thống"),
]
MAC_DINH = "Khác, chưa phân loại"
RULES_RE = [(ten, re.compile(mau)) for ten, mau in RULES]


def nfc(s):
    return unicodedata.normalize("NFC", s or "")


def classify(tieu_de, noi_dung):
    t = nfc((tieu_de or "") + " " + (noi_dung or "")).lower()
    for ten, mau in RULES_RE:
        if mau.search(t):
            return ten
    return MAC_DINH


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dau-vao", required=True, help="file xlsx, sheet du_lieu")
    ap.add_argument("--dau-ra", required=True, help="file csv kết quả")
    ap.add_argument("--sheet", default="du_lieu")
    a = ap.parse_args()

    ws = openpyxl.load_workbook(a.dau_vao, read_only=True)[a.sheet]
    rows = ws.iter_rows(values_only=True)
    cot = {ten: i for i, ten in enumerate(next(rows)) if ten}
    can = ("id", "tieu_de_an_danh", "noi_dung_an_danh", "nhom_thu_tuc")
    thieu = [c for c in can if c not in cot]
    if thieu:
        raise SystemExit("Thiếu cột: " + ", ".join(thieu))

    lech, tong = [], 0
    for r in rows:
        if not r[cot["id"]]:
            continue
        tong += 1
        moi = classify(r[cot["tieu_de_an_danh"]], r[cot["noi_dung_an_danh"]])
        cu = r[cot["nhom_thu_tuc"]]
        if nfc(cu) != moi:
            lech.append((r[cot["id"]], cu, moi))

    with open(a.dau_ra, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "nhom_hien_tai", "nhom_khi_chay_lai_classify"])
        w.writerows(lech)
    print(f"Tổng {tong} dòng; trùng {tong - len(lech)}; không tái lập được {len(lech)}")


if __name__ == "__main__":
    main()
