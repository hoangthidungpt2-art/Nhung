"""Mô-đun Bước 1 & Bước 2: Nạp tệp, làm sạch, ẩn danh 19 loại thông tin cá nhân và gán 8 lĩnh vực.

Dự án: CSI-Public (Đội Bunny Squad - AQ2026-163)
Phụ trách: Nguyễn Đức Anh
"""
from __future__ import annotations

import io
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

# ==============================================================================
# 1. CẤU HÌNH ÁNH XẠ CỘT & QUY TẮC GÁN 8 LĨNH VỰC (từ scripts/chay_lai_classify.py)
# ==============================================================================
ANH_XA_COT_DAU_VAO = {
    "tieu_de": ["tieu_de", "tieu_de_an_danh", "tiêu đề", "thủ tục ( yêu cầu)", "thủ tục", "thu_tuc", "title"],
    "noi_dung": ["noi_dung", "noi_dung_an_danh", "nội dung", "content"],
    "ngay_phan_anh": ["ngay_phan_anh", "ngay_gui", "ngày phản ánh", "ngày gửi", "date"],
}

RULES_LINH_VUC = [
    ("Bảo hiểm xã hội, y tế, thất nghiệp", r"bảo hiểm|bhxh|bhyt|thất nghiệp|vssid|lương hưu"),
    ("Đất đai, nhà ở", r"đất|thửa|sổ đỏ|sổ hồng|bìa đỏ|quyền sử dụng|gcn|nhà ở|tách thửa|biến động|địa chính|vpđk"),
    ("Thuế, phí, lệ phí", r"thuế|etax|lệ phí|hóa đơn|quyết toán|nộp phí|phí "),
    ("Doanh nghiệp, hộ kinh doanh", r"doanh nghiệp|hộ kinh doanh|đăng ký kinh doanh|công ty|thành lập|kinh doanh"),
    ("Hộ tịch, cư trú, căn cước", r"khai sinh|khai tử|kết hôn|hộ tịch|cư trú|tạm trú|thường trú|căn cước|cccd|cmnd|định danh|hộ khẩu|lý lịch tư pháp|hôn nhân|trích lục|vneid"),
    ("Giáo dục, y tế, lao động khác", r"học sinh|giáo dục|trường|thi |y tế|bệnh viện|lao động|giấy phép lái xe|gplx|người có công|liệt sĩ"),
    ("Kỹ thuật cổng, tài khoản", r"cổng dịch vụ công|đăng nhập|tài khoản|mật khẩu|lỗi hệ thống|không truy cập|otp|xác thực|website|trang web|ứng dụng|không thể nộp|không nộp được|hệ thống"),
]
MAC_DINH_LINH_VUC = "Khác, chưa phân loại"
RULES_LINH_VUC_RE = [(ten, re.compile(mau)) for ten, mau in RULES_LINH_VUC]

# ==============================================================================
# 2. BẢNG CHỮ CÁI TIẾNG VIỆT CHÍNH XÁC (TÁCH RIÊNG CHỮ HOA / CHỮ THƯỜNG)
# Lưu ý: Không dùng dải [A-ZÀ-Ỹ] vì trong Unicode dải này chứa cả chữ thường có dấu (đ, ế, ộ...)
# ==============================================================================
_VI_UPPER = "A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĂĐĨŨƠƯẠẢẤẦẨẪẬẮẰẲẴẶẸẺẼẾỀỂỄỆỈỊỌỎỐỒỔỖỘỚỜỞỠỢỤỦỨỪỬỮỰỲỴỶỸ"
_VI_LOWER = "a-zàáâãèéêìíòóôõùúýăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ"

DANH_SACH_19_NHAN = [
    "MA_HO_SO", "TEN", "HO_TEN", "DIA_CHI", "SO_NHA", "SO_THUA", "SO_TO",
    "MA_SO", "SDT", "SO_DINH_DANH", "NGAY_SINH", "EMAIL", "BIEN_SO", "LOP",
    "TRUONG", "TEN_TRUONG", "DUONG_DAN_NGOAI", "TEN_CONG_TY", "DIA_DANH",
]

TINH_THANH_GIU_NGUYEN = {
    "hà nội", "hồ chí minh", "tp hcm", "tphcm", "hải phòng", "đà nẵng", "cần thơ", "huế",
    "an giang", "bà rịa", "vũng tàu", "bắc giang", "bắc kạn", "bạc liêu", "bắc ninh",
    "bến tre", "bình định", "bình dương", "bình phước", "bình thuận", "cà mau", "cao bằng",
    "đắk lắk", "đắk nông", "điện biên", "đồng nai", "đồng tháp", "gia lai", "hà giang",
    "hà nam", "hà tĩnh", "hải dương", "hậu giang", "hòa bình", "hưng yên", "khánh hòa",
    "kiên giang", "kon tum", "lai châu", "lâm đồng", "lạng sơn", "lào cai", "long an",
    "nam định", "nghệ an", "ninh bình", "ninh thuận", "phú thọ", "phú yên", "quảng bình",
    "quảng nam", "quảng ngãi", "quảng ninh", "quảng trị", "sóc trăng", "sơn la", "tây ninh",
    "thái bình", "thái nguyên", "thanh hóa", "thừa thiên huế", "tiền giang", "trà vinh",
    "tuyên quang", "vĩnh long", "vĩnh phúc", "yên bái",
}

TU_LOAI_TRU_DAU_TEN = {
    "cổng", "dịch", "vụ", "bảo", "hiểm", "xã", "hội", "ủy", "ban", "sở", "phòng",
    "chi", "cục", "bộ", "căn", "cước", "định", "danh", "điện", "tử", "trực", "tuyến",
    "sơ", "kính", "gửi", "trân", "trọng", "cảm", "cám", "ơn", "xin", "chào", "tôi",
    "hiện", "nay", "ngày", "tháng", "năm", "tỉnh", "huyện", "quận", "phường", "thị",
    "trấn", "thôn", "xóm", "tnhh", "cổ", "phần", "quý", "cơ", "quan", "lãnh", "đạo",
    "người", "đơn", "giấy", "thủ", "tục", "hệ", "thống", "cán", "chuyên", "viên",
    "nhân", "chính", "quyền", "bị", "chủ", "đại", "diện", "giám",
    "trưởng", "phó", "tổng", "bưu", "vp", "đăng", "ký", "đóng", "thuế",
    "trả", "lời", "có", "đã", "không", "tại", "công", "trung", "tâm", "đoàn",
    "ubnd", "hđnd", "tòa", "viện", "tập", "doanh", "hợp", "bệnh", "trường", "ngân",
    "việt", "nam", "tiếp", "nhận", "một", "cửa", "giải", "quyết", "xử", "hành",
    "các", "chân", "thành", "nhiều", "rất", "lắm", "sự", "vì", "ạ", "nếu", "khi",
    "sau", "trước", "về", "từ", "đến", "theo", "trong", "ngoài", "nhưng", "tuy",
    "nên", "vậy", "thì", "mà", "được", "phải", "cần", "sẽ", "đang", "bằng",
}

# Các từ thông dụng KHÔNG thể nằm trong tên người khi câu viết IN HOA toàn bộ
TU_PHI_TEN_IN_HOA = {
    "có", "đã", "không", "tại", "đó", "này", "của", "về", "để", "và", "nhưng",
    "khi", "nếu", "từ", "đến", "cho", "với", "trả", "lời", "gửi", "nộp", "đóng",
    "thuế", "đất", "đai", "đăng", "ký", "hồ", "sơ", "công", "an", "vp", "ubnd",
    "hướng", "dẫn", "giải", "quyết", "tiếp", "nhận", "thông", "báo", "đề", "xuất",
    "làm", "việc", "yêu", "cầu", "xử", "lý", "sai", "quy", "định", "trách", "nhiệm",
    "thương", "dân", "chính", "quốc", "gia", "hội", "đồng", "thành", "phố", "tỉnh",
    "tài", "liệu", "kèm", "đính", "phần", "mục", "trang", "bản",
}

CUM_LOAI_TRU_TEN = {
    "cán bộ", "công dân", "nguyên đơn", "bị đơn", "người dân", "chuyên viên", "công chức",
    "viên chức", "lãnh đạo", "giám đốc", "phó giám đốc", "trưởng phòng", "phó phòng",
    "chủ tịch", "phó chủ tịch", "đại diện", "chủ đầu tư", "hộ gia đình", "gia đình",
    "việt nam", "cổng dịch vụ", "dịch vụ công", "bảo hiểm xã hội", "ủy ban nhân dân",
    "căn cước công dân", "trung tâm hành chính", "trung tâm phục vụ", "hành chính công",
    "bộ phận một cửa", "một cửa", "hồ sơ", "văn phòng", "văn bản", "bảo hiểm",
    "quý cơ quan", "cơ quan chức năng", "công ty", "tập đoàn", "tổng công ty",
    "doanh nghiệp", "hợp tác xã", "hộ kinh doanh", "thành phố", "bệnh viện", "trường học",
    "ngân hàng", "xã hội", "chủ nghĩa", "độc lập", "tự do", "hạnh phúc", "cộng hòa",
    "hà nội", "hồ chí minh", "đà nẵng", "hải phòng", "cần thơ", "tuyên quang",
    "công an", "đăng ký đất đai", "ubnd", "hội đồng nhân dân", "quốc hội", "chính phủ",
    "lý lịch", "xử lý", "quản lý", "hợp lý", "vô lý",
    "nhà nước", "tòa án", "viện kiểm sát", "bộ công an", "bộ tài chính", "bộ xây dựng",
    "bộ giáo dục", "bộ y tế", "bộ nội vụ", "bộ tư pháp", "sở giáo dục", "sở tài chính",
    "sở xây dựng", "sở nội vụ", "sở y tế", "sở nông nghiệp", "phòng kinh tế",
    "phòng tài nguyên", "phòng tư pháp", "chi cục thuế", "kho bạc", "bưu điện",
    "đơn đề nghị", "đơn phản ánh", "đơn tố giác", "tình trạng", "quá trình",
}

# Tập họ Việt Nam phổ biến (có dấu & không dấu) dùng nhận diện tên viết thường/không dấu hoặc sau chức danh gắn địa bàn
HO_VIET_NAM_CHUAN = {
    "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng",
    "bùi", "đỗ", "hồ", "ngô", "dương", "lý", "đinh", "đoàn", "lâm", "trịnh",
    "mai", "đào", "cao", "tạ", "tô", "lưu", "chu", "châu", "lương", "thái",
    "tăng", "vương", "trương", "hà", "quách", "nghiêm", "kiều", "phùng", "tống",
    "triệu", "hứa", "thạch", "lục", "bạch", "diệp", "mạc", "la", "thân", "nông",
    "văn", "bảo", "nguyên", "từ", "đàm", "trà", "doãn", "giang", "hàn", "khuất",
    "khổng", "lại", "liễu", "nhâm", "ninh", "quản", "sử", "tiêu", "trình", "vi",
}
HO_VIET_NAM_KHONG_DAU = {
    "nguyen", "tran", "le", "pham", "hoang", "huynh", "phan", "vu", "vo", "dang",
    "bui", "do", "ho", "ngo", "duong", "ly", "dinh", "doan", "lam", "trinh",
    "mai", "dao", "cao", "ta", "to", "luu", "chu", "chau", "luong", "thai",
    "tang", "vuong", "truong", "ha", "quach", "nghiem", "kieu", "phung", "tong",
    "trieu", "hua", "thach", "luc", "bach", "diep", "mac", "la", "than", "nong",
    "van", "bao", "doan", "dam", "doan", "giang", "khuat", "khong", "lieu", "ninh",
}
HO_VIET_NAM_KHONG_CHUAN = {
    "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng",
    "bùi", "đỗ", "hồ", "ngô", "dương", "đinh", "đoàn", "trịnh", "đào", "lưu",
    "lương", "vương", "trương", "phùng", "triệu", "nghiêm", "kiều", "tống", "quách",
    "nguyen", "tran", "le", "pham", "hoang", "huynh", "phan", "vu", "vo", "dang",
    "bui", "do", "ngo", "duong", "dinh", "doan", "trinh", "dao", "luu",
    "luong", "vuong", "truong", "phung", "trieu", "nghiem", "kieu", "tong", "quach",
}
TU_THONG_DUNG_KHONG_PHAI_TEN = TU_PHI_TEN_IN_HOA | {
    "là", "ở", "và", "đang", "sẽ", "được", "bị", "với", "cho", "của", "này", "đó",
    "lại", "mang", "tên", "người", "khác", "bao", "nhiêu", "ngày", "tháng", "năm",
    "giờ", "phút", "gì", "nào", "sao", "vậy", "như", "rồi", "chưa", "cũng", "mới",
    "cũ", "thêm", "nữa", "hơn", "nhất", "biết", "thấy", "xin", "mong", "nhờ", "hỏi",
    "từng", "một", "hai", "ba", "bốn", "sáu", "bảy", "tám", "chín", "mười",
    "co", "la", "da", "khong", "o", "tai", "ma", "va", "bi", "duoc", "cua", "den", "tu", "ve",
}
HO_VIET_NAM_DOC_LAP = {
    "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng",
    "bùi", "đỗ", "ngô", "dương", "đinh", "đoàn", "trịnh", "lưu", "lương", "vương",
    "trương", "phùng", "triệu", "nghiêm", "kiều", "tống", "quách", "doãn",
}
DEM_VIET_NAM_PHO_BIEN = {
    "văn", "thị", "minh", "đức", "hoàng", "ngọc", "thanh", "quang", "hữu", "xuân",
    "thu", "anh", "công", "đình", "gia", "quốc", "tuấn", "bảo", "mạnh", "hải",
    "thành", "trung", "bá", "thế", "huy", "kiều", "duy", "nhật", "bích", "kim",
    "phương", "mỹ", "thúy", "hồng", "tú", "tấn", "trọng", "chí", "vĩnh", "phước",
    "khắc", "sỹ", "tất", "đắc", "yến", "thảo", "trang", "mai", "lan", "linh",
    "hoa", "quân", "phúc", "thuận", "đạt", "hiếu", "long", "nam", "bình", "tâm",
    "chi", "vân", "an", "khoa", "hà", "nga", "tiến", "việt", "triều", "khánh",
}
CUM_PHI_TEN_CO_HO = {
    "hồ chí minh", "hồ hoàn kiếm", "nguyễn trãi", "nguyễn huệ", "nguyễn du",
    "nguyễn văn cừ", "nguyễn thị minh khai", "lê lợi", "lê duẩn", "lê thánh tông",
    "trần hưng đạo", "trần phú", "hoàng hoa thám", "hoàng diệu", "lý thường kiệt",
    "lý thái tổ", "bùi huy bích", "bùi thị xuân", "bùi viện", "đinh tiên hoàng",
    "phạm văn đồng", "phạm hùng", "võ văn kiệt", "võ nguyên giáp", "phan đình phùng",
    "phan chu trinh", "phan bội châu", "hai bà trưng", "nguyễn ái quốc",
    "thái bình", "thái nguyên", "hà nội", "hà nam", "hà tĩnh", "hà giang",
    "lâm đồng", "cao bằng", "đoàn kết", "bình dương", "hải dương", "quảng ninh",
    "bắc ninh", "tuyên quang", "an giang", "tiền giang", "hậu giang", "kiên giang",
    "nguyễn hồng", "ngô quyền", "trần quốc toản", "lê đại hành", "lê văn lương",
    "phạm ngọc thạch", "hoàng quốc việt", "nguyễn chí thanh", "trần duy hưng",
    "lê trọng tấn", "hoàng văn thụ", "nguyễn thái học", "lê văn sỹ", "nguyễn văn trỗi",
    "trần quang khải", "phạm ngũ lão", "đỗ xuân hợp", "dương bá trạc", "trương định",
}

CUM_LOAI_TRU_DIA_DANH = {
    "hội", "hội chủ nghĩa", "hội địa phương", "hội phường", "hội xã",
    "dây nóng", "dây", "truyền", "link", "dẫn", "đi", "về", "tắt", "vòng", "lối",
    "bộ", "sắt", "hàng không", "bưu điện", "bưu chính", "bưu", "thủy", "ống", "biên",
    "văn phòng đăng ký", "đăng ký đất đai", "công tác", "hành chính", "dịch vụ",
    "này", "đó", "trên", "dưới", "mới", "cũ", "khác", "cấp", "thực hiện",
}

# Pattern nhận diện họ tên người (2-5 âm tiết viết hoa chữ cái đầu, cho phép ký tự viết tắt cuối như "A", "B", hoặc IN HOA toàn bộ)
_STOP_SAU_TEN = (
    r"(?!Ngày\b|Yêu\b|Số\b|Mã\b|Địa\b|Nơi\b|Thông\b|Hiện\b|Kính\b|Tôi\b|Trân\b|Xin\b|Vui\b|"
    r"Cấp\b|Tờ\b|Thửa\b|Công\s+(?:ty|an|dân|chức|tác|văn|nghệ|bố|bằng|khai|trình|nghiệp)\b|"
    r"Phòng\b|Sở\b|Ủy\b|UBND\b|CCCD\b|CMND\b|SĐT\b|SDT\b|ĐT\b|"
    r"MST\b|BHXH\b|MĐV\b|PAKN\b|GPLX\b|GCN\b|Cảm\b|Cám\b|Chân\b|Thành\b)"
)
_TU_TEN = rf"(?:[{_VI_UPPER}][{_VI_LOWER}]+|[{_VI_UPPER}]{{2,}})"
_TU_TEN_TITLE = rf"(?:[{_VI_UPPER}][{_VI_LOWER}]+)"
_TU_TEN_CUOI = rf"(?:[{_VI_UPPER}][{_VI_LOWER}]+|[{_VI_UPPER}]{{1,}})"
_CHUOI_HO_TEN = rf"({_TU_TEN}(?:\s+{_STOP_SAU_TEN}{_TU_TEN}){{0,3}}\s+{_STOP_SAU_TEN}{_TU_TEN_CUOI})"
_CHUOI_TEN_THUONG = rf"([{_VI_UPPER}{_VI_LOWER}]+(?:\s+[{_VI_UPPER}{_VI_LOWER}]+){{1,3}})"
_END_TEN = (
    rf"(?=(?:\s*[,.;:!?()/\-–—\"'“”‘’\[\]]|\s+[{_VI_LOWER}]|\s*\d|"
    rf"\s+(?:SĐT|SDT|ĐT|CCCD|CMND|MST|BHXH|MĐV|UBND|HĐND|TP\.?|TPHCM|VN|PAKN|GCN|QSDĐ|GPLX|"
    rf"Ngày|Yêu|Số|Mã|Địa|Nơi|Thông|Hiện|Kính|Tôi|Trân|Cảm|Cám)\b|$))"
)

# Pattern tên địa danh riêng (BẮT BUỘC viết hoa chữ cái đầu bằng _VI_UPPER, hoặc số/ký hiệu chữ in hoa như "C", "12")
_TU_DIA_DANH = rf"(?:[{_VI_UPPER}][{_VI_LOWER}]+|[{_VI_UPPER}]{{1,4}}|\d+[A-Za-z0-9/-]*)"
_CHUOI_DIA_DANH = rf"({_TU_DIA_DANH}(?:\s+{_TU_DIA_DANH}){{0,3}})"

REGEX_AN_DANH = [
    # Chỉ ẩn liên kết ngoài, giữ nguyên các cổng chính phủ (*.gov.vn)
    ("DUONG_DAN_NGOAI", re.compile(r"()https?://(?!(?:[\w.-]+\.)?(?:gov|chinhphu)\.vn\b)[^\s,;\"')\]>]+", re.IGNORECASE)),
    ("EMAIL", re.compile(r"()\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("MA_HO_SO", re.compile(
        r"()\b(?:PAKN[\s.:_-]*\d{3,}(?:[-_.]\d+)*|[A-Z0-9]{2,4}\.\d{2}\.\d{2}\.[A-Z0-9]{2,4}-\d{4,8}-\d{3,6}|(?:DVC|HS|BN)(?:[-_.]\d{2,14})+|\d{6}-[A-Z0-9]{4,8})\b",
        re.IGNORECASE,
    )),
    ("MA_HO_SO", re.compile(
        r"(\b(?:mã hồ sơ|hồ sơ số|hồ sơ mã|mã số hồ sơ|số biên nhận|mã biên nhận|biên nhận(?:\s+hồ sơ)?\s+số|số đơn gốc|số đơn|số pakn|mã giao dịch)\s*(?:bổ sung\s*)?(?:là\s*)?[:#;-]?\s*)(?=[A-Z0-9./-]*\d)([A-Z0-9./-]{5,32}(?:\s+GTN-[A-Z0-9-]+)?)\b",
        re.IGNORECASE,
    )),
    ("SO_DINH_DANH", re.compile(
        r"(\b(?:cccd|cmnd|căn cước|số định danh|định danh cá nhân|mã định danh)\s*(?:số)?\s*[:#;-]?\s*)(\d{9,12})\b",
        re.IGNORECASE,
    )),
    ("SDT", re.compile(
        r"()(?<!\d)(?:\+84|84|0)(?:[\s.-]?\d){8,10}(?!\d)"
    )),
    ("MA_SO", re.compile(
        r"(\b(?:mã bhxh|số sổ bhxh|mã số thuế|mst|số tài khoản|stk|mã đơn vị(?:\s+đóng bhxh)?(?:\s+(?:sai|đúng|cũ|mới))?|mđv)\s*(?:là\s*)?[:#;-]?\s*)([A-Z0-9-]{6,16})\b",
        re.IGNORECASE,
    )),
    ("MA_SO", re.compile(r"()\b(?=[A-Z0-9]*\d)[A-Z]{2}\d{4}[A-Z0-9]\b")),
    ("BIEN_SO", re.compile(r"()\b\d{2}[A-Z]{1,2}\d?[-.\s]?\d{3,5}(?:\.\d{2})?\b")),
    ("NGAY_SINH", re.compile(r"(\b(?:ngày sinh|sinh ngày|sinh năm)\s*[:#;-]?\s*)(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:19\d{2}|20[0-2]\d))\b", re.IGNORECASE)),
    ("SO_THUA", re.compile(r"(\b(?:thửa đất số|thửa số|số thửa)\s*[:#;-]?\s*)(\d+[A-Za-z0-9./-]*)\b", re.IGNORECASE)),
    ("SO_TO", re.compile(r"(\b(?:tờ bản đồ số|tờ số|số tờ)\s*[:#;-]?\s*)(\d+[A-Za-z0-9/-]*)\b", re.IGNORECASE)),
    ("SO_NHA", re.compile(r"(\b(?:số nhà|sn|số)\s+)(\d+[A-Za-z0-9/-]*(?=\s*(?:ngõ|ngách|hẻm|đường|phố|tổ|thôn|xóm|khu|phường|xã)\b))", re.IGNORECASE)),
    ("SO_NHA", re.compile(r"(\b(?:số nhà|sn)\s*[:#;-]?\s*)(\d+[A-Za-z0-9/-]*)\b", re.IGNORECASE)),
    ("LOP", re.compile(r"(\blớp\s+)(\d{1,2}[A-Za-z]\d{0,2})\b", re.IGNORECASE)),
    ("TRUONG", re.compile(rf"((?i:\btrường\s+(?:thpt|thcs|tiểu học|mầm non|th&thcs)\s+))([{_VI_UPPER}][{_VI_UPPER}{_VI_LOWER}0-9\s]{{1,35}}?)(?=[,.;:\n]|$)")),
    # Chỉ bắt tên công ty/HKD khi đứng sau loại hình pháp lý VÀ tên riêng viết hoa chữ cái đầu
    ("TEN_CONG_TY", re.compile(
        rf"((?i:\bhộ kinh doanh\s+))([{_VI_UPPER}][{_VI_UPPER}{_VI_LOWER}0-9&-]+(?:\s+(?!MST\b|MĐV\b|SĐT\b|SDT\b|CCCD\b|CMND\b|BHXH\b|Thời\b|Kính\b|Tôi\b|Mong\b|Hiện\b|Ngày\b)[{_VI_UPPER}0-9][{_VI_UPPER}{_VI_LOWER}0-9&-]*){{0,6}})(?=(?:\s*[,.;:\n()/-]|\s*\(|\s+(?:MST|MĐV|SĐT|SDT|CCCD|CMND|BHXH|Thời|Kính|Tôi|Mong|Hiện|Ngày)\b|\s+[{_VI_LOWER}]|$))"
    )),
    ("TEN_CONG_TY", re.compile(
        rf"()(?i:\b(?:(?:tổng\s+)?công ty\s+(?:tnhh(?:\s+mtv)?|cổ phần|cp|mtv|sản xuất|dược|vật tư)|cty\s+(?:tnhh(?:\s+mtv)?|cổ phần|cp)|tct\s+cp)\s+)[{_VI_UPPER}][{_VI_UPPER}{_VI_LOWER}0-9&-]+(?:\s+(?!MST\b|MĐV\b|SĐT\b|SDT\b|CCCD\b|CMND\b|BHXH\b|Thời\b|Kính\b|Tôi\b|Mong\b|Hiện\b|Ngày\b)[{_VI_UPPER}0-9][{_VI_UPPER}{_VI_LOWER}0-9&-]*){{0,6}}(?=(?:\s*[,.;:\n()/-]|\s*\(|\s+(?:MST|MĐV|SĐT|SDT|CCCD|CMND|BHXH|Thời|Kính|Tôi|Mong|Hiện|Ngày)\b|\s+[{_VI_LOWER}]|$))"
    )),
    ("TEN_CONG_TY", re.compile(
        rf"()(?i:\b(?:công ty|cty)\s+)[{_VI_UPPER}][{_VI_UPPER}{_VI_LOWER}0-9&-]+(?:\s+(?!MST\b|MĐV\b|SĐT\b|SDT\b|CCCD\b|CMND\b|BHXH\b|Thời\b|Kính\b|Tôi\b|Mong\b|Hiện\b|Ngày\b)[{_VI_UPPER}0-9][{_VI_UPPER}{_VI_LOWER}0-9&-]*){{1,5}}(?=(?:\s*[,.;:\n()/-]|\s*\(|\s+(?:MST|MĐV|SĐT|SDT|CCCD|CMND|BHXH|Thời|Kính|Tôi|Mong|Hiện|Ngày)\b|\s+[{_VI_LOWER}]|$))"
    )),
    # Tài khoản mạng xã hội (VD: tài khoản Facebook "...")
    ("TEN", re.compile(
        r"(\b(?:tài khoản|nick(?:\s*name)?)\s+(?:facebook|fb|zalo|tiktok|instagram|mạng xã hội)\s*[:#;-]?\s*[\"“'])([^\"”'\n]{2,50}?)(?=[\"”'])",
        re.IGNORECASE,
    )),
    # Bắt đầy đủ các biến thể xưng tên (P1: trước dấu ngoặc, P2: sau tên/tên là không có tôi)
    ("HO_TEN", re.compile(
        rf"((?i:\b(?:tôi tên là|tôi tên|tên tôi là|tên tôi|tôi là|em tên là|em tên|con tên là|con tên|cháu tên là|cháu tên|"
        rf"(?:bố|mẹ|cha|vợ|chồng|ông|bà)\s+tôi\s+tên(?:\s+là)?|họ và tên|họ tên|người phản ánh|người kiến nghị|"
        rf"người gửi|người làm đơn|chủ hộ|người nộp hồ sơ|người hộp hồ sơ|người đại diện|người nhận|người đăng ký|"
        rf"tên\s+chủ\s+tài\s+khoản|chủ\s+tài\s+khoản|với\s+tên|người\s+tên|có\s+tên|mang\s+tên|biên\s+lai\s+tên|tên\s+là)"
        rf"\b(?:\s*[:#;-]\s*|\s+)(?:(?:ông|bà|anh|chị|em|cháu)\s+)?|\bcông dân\s*[:#-]\s*)){_CHUOI_HO_TEN}{_END_TEN}"
    )),
    # Xử lý các biến thể chức danh / xưng hô (P1, P2, P3): ông, bà, cán bộ, Chủ tịch, liệt sĩ, thầy, cô, chú, bác, nhân viên...
    ("TEN", re.compile(
        rf"((?i:\b(?:ông/bà|anh/chị|cô/chú|ông|bà|anh|chị|chú|bác|cô|thầy|cháu|liệt sĩ|cựu chiến binh|nhân viên|"
        rf"đối tượng|cán bộ|chuyên viên|công chức|viên chức|đồng chí|đ/c|lãnh đạo|trưởng phòng|phó phòng|trưởng công an|"
        rf"phó công an|giám đốc|phó giám đốc|(?:phó\s+)?chủ tịch|chủ xe cũ là|anh đó là|con là|"
        rf"(?:vợ|chồng|cha|mẹ|bố|ông|bà|con gái|con trai|cô ruột)\s+(?:của\s+)?tôi\s+là|của tôi là|của tôi|"
        rf"không phải|thông tin đúng|khai sinh(?:\s+là)?|hồ sơ của)"
        rf"(?:\s+(?:tư pháp|địa chính|một cửa|phụ trách|thụ lý(?:\s+hồ sơ)?|tiếp nhận(?:\s+hồ sơ)?|xử lý(?:\s+hồ sơ)?|"
        rf"giải quyết|chuyên trách|hướng dẫn|bộ phận một cửa|trưởng công an(?:\s+(?:xã|phường))?|công an(?:\s+(?:xã|phường))?|"
        rf"bhxh|phòng\s+(?:kinh tế|tài nguyên|tư pháp|hành chính|tổng hợp)|"
        rf"ubnd(?:\s+(?:xã|phường|thị trấn|huyện|quận|thị xã|tỉnh|thành phố|tp\.?))?))?"
        rf"(?:\s*\[DIA_DANH\])?(?:\s*(?:ông|bà))?(?:\s+tên(?:\s+là)?)?\b(?:\s*[:#;-]\s*|\s+))){_CHUOI_HO_TEN}{_END_TEN}"
    )),
    # Chủ tịch / Phó Chủ tịch gắn trực tiếp đơn vị hành chính trước tên (VD: "Chủ tịch xã Lê Văn Kiên") — kiểm tra họ Việt Nam
    ("TEN_CHUC_DANH_DIA_BAN", re.compile(
        rf"((?i:\b(?:phó\s+)?chủ tịch(?:\s+ubnd)?\s+(?:xã|phường|thị trấn|huyện|quận|thị xã|tỉnh|thành phố|tp\.?)\s+)){_CHUOI_HO_TEN}{_END_TEN}"
    )),
    # P3: Tên đứng sau "cảm ơn / cám ơn / trân trọng / kính đơn / người làm đơn" (bắt buộc bắt đầu bằng họ Việt Nam)
    ("TEN_CHU_KY", re.compile(
        rf"((?i:\b(?:cảm ơn|cám ơn|trân trọng|kính đơn|kính thư|người làm đơn|người viết đơn)\b(?:\s*[,!.:\-]+\s*|\s+))){_CHUOI_HO_TEN}{_END_TEN}"
    )),
    # P4: "Tôi <Họ Tên>" không có "tên"/"là", hoặc "Công dân <Họ Tên>" (bắt buộc bắt đầu bằng họ Việt Nam)
    ("TEN_SAU_TOI", re.compile(
        rf"((?i:\b(?:tôi|công dân)\b(?:\s*[:#;-]\s*|\s+))){_CHUOI_HO_TEN}{_END_TEN}"
    )),
    # Tên 1 chữ viết hoa sau danh xưng + "tên" (VD: "cán bộ tên Hùng"), sau "Ông/Bà/Anh/Chị" ("Ông Hùng") hoặc viết tắt 1 chữ cái ("Ông A")
    ("TEN_NGAN", re.compile(
        rf"((?i:\b(?:ông|bà|anh|chị|cán bộ|chuyên viên|đồng chí|người|chủ hộ|tôi)\s+(?!(?-i:tên)\s*[:#;-]?\s*(?:sinh|zalo|facebook|cty))\s*tên(?:\s+là)?\b(?:\s*[:#;-]\s*|\s+)))([{_VI_UPPER}][{_VI_LOWER}]+){_END_TEN}"
    )),
    ("TEN_NGAN", re.compile(
        rf"((?i:\b(?:ông|bà|anh|chị)\b(?:\s*[:#;-]\s*|\s+)))([{_VI_UPPER}][{_VI_LOWER}]+|[{_VI_UPPER}])(?=(?:\s*[,.;:!?()/\-–—\"'“”‘’\[\]]|\s+[{_VI_LOWER}]|\s*\d|$))"
    )),
    # Tên người viết thường hoặc không dấu sau "ông/bà/tôi là/tôi tên" hoặc "<họ> văn/thị <tên>" (VD: "ong trần đinh nguyên", "vũ văn thuấn")
    ("TEN_KHONG_CHUAN", re.compile(
        rf"(?<!của\s)((?i:\b(?:ông|ong|bà|tôi là|toi la|tôi tên|toi ten|họ tên|ho ten)\b(?:\s*[:#;-]\s*|\s+))){_CHUOI_TEN_THUONG}"
    )),
    ("TEN_THUONG_DEM", re.compile(
        rf"()\b([a-zà-ỹ]{{2,8}}\s+(?:văn|thị|van|thi)\s+[a-zà-ỹ]{{2,10}})\b"
    )),
    # Họ tên Việt Nam 3-4 âm tiết TitleCase đứng độc lập (khi đứng không có danh xưng phía trước)
    ("TEN_DOC_LAP", re.compile(
        rf"()\b({_TU_TEN_TITLE}\s+{_STOP_SAU_TEN}{_TU_TEN_TITLE}(?:\s+{_STOP_SAU_TEN}{_TU_TEN_TITLE}){{1,2}}){_END_TEN}"
    )),
]

# Địa danh dưới cấp tỉnh: CHỈ bật case-insensitive cho tiền tố, BẮT BUỘC viết hoa bằng _VI_UPPER cho tên riêng đi sau
REGEX_DIA_DANH = re.compile(
    rf"(?<!thành\s)(?<!THÀNH\s)(?<!Thành\s)((?i:\b(?:xã|phường|p\.|thị trấn|tt\.|huyện|quận|q\.|thị xã|tx\.|thôn|xóm|tổ dân phố|tdp|khối|ngõ|ngách|hẻm|đường|phố)\s+)){_CHUOI_DIA_DANH}(?=(?:[,.;:\n()/-]|\s*\(|\s+(?i:tỉnh|thành phố|tp\.|tp|huyện|quận|xã|phường|và|về|để|nhưng|từ|ngày)\b|\s+[{_VI_LOWER}]|$))"
)

# Quy tắc rà soát dòng nghi còn sót tên người: quét đủ các mẫu P1-P4, chữ ký và cụm Họ + Tên Việt Nam đứng độc lập
REGEX_NGHI_CON_TEN = re.compile(
    rf"(?:(?i:\b(?:tôi tên(?:\s+là)?|tôi là|con tên(?:\s+là)?|em tên(?:\s+là)?|cháu tên(?:\s+là)?|tên là|"
    rf"với tên|người tên|mang tên|họ(?:\s+và)?\s+tên|người phản ánh|người gửi|người làm đơn|người nhận|"
    rf"người đăng ký|người đại diện|ông|ong|bà|anh|chị|chú|bác|thầy|cô|cháu|liệt sĩ|nhân viên|cán bộ|"
    rf"chuyên viên|đồng chí|đ/c|(?:phó\s+)?chủ tịch(?:\s+ubnd)?(?:\s+(?:xã|phường|huyện|quận))?|giám đốc|trưởng phòng)"
    rf"\s*[:#;-]?\s*){_CHUOI_HO_TEN}|"
    rf"(?i:(?:cảm ơn|cám ơn|trân trọng|kính thư|kính đơn|người viết đơn|người làm đơn|kính báo)[,.\s!:\n]+){_CHUOI_HO_TEN})"
)
_PAT_HO_TEN_DOC_LAP = re.compile(
    rf"\b({_TU_TEN}\s+{_TU_TEN}(?:\s+{_TU_TEN_CUOI}){{1,2}})\b"
)
_PAT_TEN_THUONG_NGHI = re.compile(
    rf"((?i:\b(?:ông|ong|bà|tôi là|toi la|tôi tên|toi ten)\s*[:#;-]?\s*)){_CHUOI_TEN_THUONG}"
)


def nfc(text: Any) -> str:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    return unicodedata.normalize("NFC", str(text))


def _la_cum_ten_hop_le(val: str) -> bool:
    """Kiểm tra cụm từ bắt được có phải tên người hợp lệ (loại bỏ chức danh, cụm hành chính, kể cả viết HOA)."""
    clean = val.strip()
    low = clean.lower()
    words = low.split()
    if len(words) < 2 or len(words) > 5:
        return False
    if words[0] in TU_LOAI_TRU_DAU_TEN:
        return False
    if low in CUM_LOAI_TRU_TEN or any(p in low for p in CUM_LOAI_TRU_TEN):
        return False
    if low in CUM_PHI_TEN_CO_HO or low in TINH_THANH_GIU_NGUYEN:
        return False
    if any(w in TU_PHI_TEN_IN_HOA for w in words[1:]) and not clean.istitle():
        # Với chuỗi viết thường/IN HOA hoàn toàn, loại nếu từ thứ 2 trở đi là từ nối/động từ thông dụng
        if clean.isupper() or clean.islower():
            return False
    if clean.isupper() and any(w in TU_PHI_TEN_IN_HOA for w in words):
        return False
    if sum(1 for w, rw in zip(words, clean.split()) if rw.isupper() and len(rw) >= 2 and w in TU_PHI_TEN_IN_HOA) >= 2:
        return False
    # Loại cụm kết thúc bằng danh từ chỉ sự vật/hành chính không phải tên riêng
    if words[-1] in {"tỉnh", "huyện", "quận", "xã", "phường", "nước", "nam", "đông", "tây", "bắc"} and len(words) == 2:
        if low in TINH_THANH_GIU_NGUYEN or words[0] not in (HO_VIET_NAM_CHUAN | HO_VIET_NAM_KHONG_DAU):
            return False
    return True


def _la_ten_khong_chuan_hop_le(val: str) -> bool:
    """Kiểm tra tên viết thường hoặc không dấu (ví dụ 'trần đinh nguyên', 'tran van nam')."""
    clean = val.strip()
    low = clean.lower()
    words = low.split()
    if len(words) < 2 or len(words) > 4:
        return False
    if words[0] not in HO_VIET_NAM_KHONG_CHUAN:
        return False
    if any(w in TU_THONG_DUNG_KHONG_PHAI_TEN for w in words):
        return False
    if low in CUM_LOAI_TRU_TEN or any(p in low for p in CUM_LOAI_TRU_TEN):
        return False
    if low in CUM_PHI_TEN_CO_HO or low in TINH_THANH_GIU_NGUYEN:
        return False
    return True


def gan_linh_vuc(tieu_de: str, noi_dung: str) -> str:
    t = nfc(f"{tieu_de} {noi_dung}").lower()
    for ten, mau in RULES_LINH_VUC_RE:
        if mau.search(t):
            return ten
    return MAC_DINH_LINH_VUC


def nap_tep_phan_anh(uploaded_file: Any) -> pd.DataFrame:
    """Bước 1: Đọc tệp .xlsx hoặc .csv từ Streamlit uploader hoặc đường dẫn tệp.
    Kiểm tra nghiêm ngặt bảng mã UTF-8 đối với tệp CSV (báo lỗi tiếng Việt rõ ràng theo sơ đồ).
    """
    err_doc = "Không đọc được tệp phản ánh. Kiểm tra định dạng và bảng mã."
    err_rong = "Tệp rỗng (0 dòng)"
    err_bang_ma = "Sai bảng mã (lưu ở UTF-8). Hãy mở tệp và lưu lại ở định dạng CSV UTF-8."
    if uploaded_file is None:
        raise ValueError(err_doc)

    try:
        if isinstance(uploaded_file, (str, Path)):
            path = Path(uploaded_file)
            if not path.exists():
                raise ValueError(err_doc)
            if path.stat().st_size == 0:
                raise ValueError(err_rong)
            name = path.name.lower()
            raw_bytes = path.read_bytes()
        else:
            name = getattr(uploaded_file, "name", "").lower()
            if hasattr(uploaded_file, "seek"):
                uploaded_file.seek(0)
            raw_bytes = uploaded_file.read()
            if hasattr(uploaded_file, "seek"):
                uploaded_file.seek(0)

        if not raw_bytes or len(raw_bytes) == 0:
            raise ValueError(err_rong)

        if name.endswith((".xlsx", ".xls")):
            xl = pd.ExcelFile(io.BytesIO(raw_bytes))
            sheet = "du_lieu" if "du_lieu" in xl.sheet_names else xl.sheet_names[0]
            df = pd.read_excel(xl, sheet_name=sheet)
        elif name.endswith(".csv") or not name:
            try:
                text = raw_bytes.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValueError(err_bang_ma) from exc

            if not text.strip():
                raise ValueError(err_rong)
            first_line = text.splitlines()[0] if text.splitlines() else ""
            sep = ";" if first_line.count(";") > first_line.count(",") else ","
            df = pd.read_csv(io.StringIO(text), sep=sep)
        else:
            raise ValueError(err_doc)

        if df is None or len(df.columns) == 0 or len(df) == 0:
            raise ValueError(err_rong)

        return df

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(err_doc) from exc


def _chuan_hoa_ten_cot(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    col_map = {}
    lower_lookup = {nfc(str(c)).strip().lower(): c for c in df.columns}
    for std_name, aliases in ANH_XA_COT_DAU_VAO.items():
        if std_name in df.columns:
            continue
        for alias in aliases:
            if alias in lower_lookup:
                col_map[lower_lookup[alias]] = std_name
                break
    if col_map:
        df = df.rename(columns=col_map)
    return df


def _cat_khoi_cung_chu_de(text: str) -> str:
    if not text:
        return ""
    patterns = [
        r"Phản ánh kiến nghị cùng chủ đề.*",
        r"Các phản ánh cùng chủ đề.*",
        r"Xem thêm phản ánh.*",
    ]
    out = text
    for pat in patterns:
        out = re.sub(pat, "", out, flags=re.IGNORECASE | re.DOTALL)
    return out.strip()


def _la_dong_rong(tieu_de: str, noi_dung: str) -> bool:
    nd = noi_dung.strip()
    return (not nd) or (nd.lower() in {"nan", "none", "null", "n/a"})


def _la_dong_thu_nghiem(tieu_de: str, noi_dung: str) -> bool:
    t = f"{tieu_de} {noi_dung}".lower().strip()
    return bool(re.search(r"\b(test hệ thống|dữ liệu test|kiểm thử hệ thống|test pakn)\b", t))


def _la_dong_r14(tieu_de: str, noi_dung: str) -> bool:
    td = tieu_de.lower().strip()
    nd = noi_dung.lower().strip()
    full = f"{td} {nd}"

    if len(nd) < 15:
        return True
    chi_dinh_kem = [
        r"^nội\s*d[uụ]ng\s*kiến\s*nghị\s*trong\s*(tập\s*tin|file)\s*đính\s*kèm",
        r"^vui\s*lòng\s*xem\s*nội\s*dung\s*bên\s*dưới",
        r"^tôi\s*cần\s*giải\s*đáp\.?$",
        r"^kính\s*gửi\s*quý\s*cơ\s*quan\.?$",
    ]
    if any(re.search(p, nd) for p in chi_dinh_kem):
        return True

    ngoai_pham_vi = [
        r"\bthi hành án dân sự\b|\bthads\b|\bchậm thi hành án\b",
        r"\blấn chiếm vỉa hè\b|\bthu gom rác thải\b|\bhệ thống chiếu sáng\b",
    ]
    if any(re.search(p, full) for p in ngoai_pham_vi):
        return True

    return False


def _token_set(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _thay_ten_trung_lap_trong_dong(text: str, found_names: set[str], counter: Counter) -> str:
    """Thay thế các lần xuất hiện lặp lại của tên người đã phát hiện trong cùng một phản ánh."""
    if not text or not found_names:
        return text
    out = text
    for name in sorted(found_names, key=len, reverse=True):
        clean_n = name.strip()
        if len(clean_n.split()) < 2:
            continue
        pat = re.compile(rf"(?<![\w\[]){re.escape(clean_n)}(?=(?:\s*[,.;:!?()/\-–—\"'“”‘’\[\]]|\s*\d|\s+[^\w]|$))")
        out, n_sub = pat.subn("[TEN]", out)
        if n_sub:
            counter["TEN"] += n_sub
    return out


def _an_danh_van_ban(text: str, counter: Counter, found_names: set[str] | None = None) -> str:
    if not text:
        return ""

    if found_names is None:
        found_names = set()

    for tag in DANH_SACH_19_NHAN:
        existing = len(re.findall(rf"\[{tag}\]", text))
        if existing:
            counter[tag] += existing

    out = text
    for tag, pattern in REGEX_AN_DANH:
        def _repl(match, _tag=tag):
            prefix = match.group(1) if match.lastindex and match.lastindex >= 1 else ""
            val = match.group(2) if match.lastindex and match.lastindex >= 2 else match.group(0)
            if val.startswith("[") and val.endswith("]"):
                return match.group(0)
            if _tag in ("HO_TEN", "TEN"):
                if not _la_cum_ten_hop_le(val):
                    return match.group(0)
                if len(val.strip().split()) >= 2:
                    found_names.add(val.strip())
            if _tag == "TEN_CHUC_DANH_DIA_BAN":
                words = val.strip().lower().split()
                if len(words) < 3 or words[0] not in HO_VIET_NAM_CHUAN or not _la_cum_ten_hop_le(val):
                    return match.group(0)
                found_names.add(val.strip())
                counter["TEN"] += 1
                return f"{prefix}[TEN]"
            if _tag in ("TEN_CHU_KY", "TEN_SAU_TOI"):
                words = val.strip().lower().split()
                if not words or words[0] not in HO_VIET_NAM_CHUAN or not _la_cum_ten_hop_le(val):
                    return match.group(0)
                found_names.add(val.strip())
                counter["TEN"] += 1
                return f"{prefix}[TEN]"
            if _tag == "TEN_DOC_LAP":
                words = val.strip().lower().split()
                if len(words) < 3 or words[0] not in HO_VIET_NAM_DOC_LAP or words[1] not in DEM_VIET_NAM_PHO_BIEN:
                    return match.group(0)
                if not _la_cum_ten_hop_le(val):
                    return match.group(0)
                before = match.string[max(0, match.start() - 22):match.start()].lower()
                if re.search(r"(?:đường|phố|ngõ|ngách|xã|phường|thị trấn|huyện|quận|tỉnh|tp\.?|thành phố|trường|bệnh viện|công ty|cty|tnhh|hộ kinh doanh|khu đô thị|tòa nhà|chung cư|sông|cầu)\s*$", before):
                    return match.group(0)
                found_names.add(val.strip())
                counter["TEN"] += 1
                return f"{prefix}[TEN]"
            if _tag == "TEN_THUONG_DEM":
                if not _la_ten_khong_chuan_hop_le(val):
                    return match.group(0)
                found_names.add(val.strip())
                counter["TEN"] += 1
                return f"{prefix}[TEN]"
            if _tag == "TEN_NGAN":
                low_v = val.strip().lower()
                if low_v in (
                    TU_LOAI_TRU_DAU_TEN | TU_PHI_TEN_IN_HOA
                    | {"chủ", "phó", "trưởng", "giám", "cán", "chuyên", "công", "tôi", "em", "anh", "chị", "ông", "bà", "bộ", "sở", "phòng", "ủy", "ban", "tỉnh", "thành", "huyện", "quận", "xã", "phường", "này", "đó", "ấy", "ta", "sinh", "zalo", "facebook", "fb", "tiktok", "instagram", "cty", "mã", "số", "địa", "tài", "bên", "lập", "ký", "bổ"}
                ):
                    return match.group(0)
                counter["TEN"] += 1
                return f"{prefix}[TEN]"
            if _tag == "TEN_KHONG_CHUAN":
                # Tách phần từ nối / động từ phổ biến bị khớp ở cuối cụm (VD: "trần đinh nguyên có" -> "trần đinh nguyên" + " có")
                raw_words = val.strip().split()
                kept_words = []
                for w in raw_words:
                    if w.lower() in TU_THONG_DUNG_KHONG_PHAI_TEN:
                        break
                    kept_words.append(w)
                cand_name = " ".join(kept_words)
                tail = match.group(0)[len(prefix) + len(cand_name):]
                if not _la_ten_khong_chuan_hop_le(cand_name):
                    return match.group(0)
                found_names.add(cand_name)
                counter["TEN"] += 1
                return f"{prefix}[TEN]{tail}"
            if _tag == "TEN_CONG_TY":
                low_v = val.strip().lower()
                if low_v.startswith(("nhà nước", "tư nhân", "cũ", "mới", "hiện", "này", "đó", "trên", "chúng")):
                    return match.group(0)
            counter[_tag] += 1
            return f"{prefix}[{_tag}]"

        out = pattern.sub(_repl, out)

    out = _thay_ten_trung_lap_trong_dong(out, found_names, counter)

    def _repl_dia_danh(match):
        prefix = match.group(1)
        ten_rieng = match.group(2).strip()
        if not ten_rieng or (ten_rieng.startswith("[") and ten_rieng.endswith("]")):
            return match.group(0)
        low_prefix = prefix.lower().strip()
        low_ten = ten_rieng.lower()

        if low_ten in CUM_LOAI_TRU_DIA_DANH or any(low_ten.startswith(x) for x in CUM_LOAI_TRU_DIA_DANH):
            return match.group(0)
        if low_ten in TINH_THANH_GIU_NGUYEN:
            return match.group(0)
        if low_prefix in {"xã", "phường", "đường", "phố"} and any(
            kw in low_ten for kw in ("hội", "bưu điện", "dây nóng", "chủ nghĩa", "nhân dân", "công dân")
        ):
            return match.group(0)
        if ten_rieng.isupper() and len(ten_rieng.split()) >= 2 and any(w in TU_PHI_TEN_IN_HOA for w in low_ten.split()):
            return match.group(0)
        if re.match(r"^(số\s*\d+|đt\s*\d+|tl\s*\d+)$", low_ten):
            return match.group(0)
        counter["DIA_DANH"] += 1
        return f"{prefix}[DIA_DANH]"

    out = REGEX_DIA_DANH.sub(_repl_dia_danh, out)
    return out


def _kiem_tra_nghi_con_ten(text: str) -> str:
    """Trả về chuỗi gợi ý cụm nghi là tên người còn sót (rỗng nếu sạch)."""
    if not text:
        return ""
    for m in REGEX_NGHI_CON_TEN.finditer(text):
        cand = (m.group(1) or m.group(2) or "").strip()
        if cand and not cand.startswith("[") and _la_cum_ten_hop_le(cand):
            return cand
    for m in _PAT_TEN_THUONG_NGHI.finditer(text):
        cand = m.group(2).strip()
        if cand and not cand.startswith("[") and _la_ten_khong_chuan_hop_le(cand):
            return cand
    for m in _PAT_HO_TEN_DOC_LAP.finditer(text):
        cand = m.group(1).strip()
        low = cand.lower()
        words = cand.split()
        low_words = low.split()
        # Không bắt chuỗi toàn chữ IN HOA hoặc từ viết không đúng quy cách TitleCase (vd: "LẠI TIỀN CHUYỂN MỤC", "Đào Tạo An Giang")
        if cand.isupper():
            continue
        if not all(len(w) >= 2 and w[0].isupper() and w[1:].islower() for w in words[:-1]):
            continue
        if len(low_words) >= 3 and low_words[0] in (HO_VIET_NAM_CHUAN - {"lại", "sử", "vi", "từ", "đào", "thái", "cao", "hà", "lâm", "bảo", "nguyên"}) and _la_cum_ten_hop_le(cand):
            before = text[max(0, m.start() - 18):m.start()].lower()
            if re.search(r"(?:đường|phố|ngõ|ngách|xã|phường|thị trấn|huyện|quận|tỉnh|tp\.?|thành phố|trường|bệnh viện|công ty|cty|tnhh|hộ kinh doanh)\s*$", before):
                continue
            if low not in CUM_PHI_TEN_CO_HO:
                return cand
    return ""


def lam_sach_va_an_danh(df_tho: pd.DataFrame) -> tuple[pd.DataFrame, dict, dict]:
    """Bước 2: Làm sạch dữ liệu, ẩn danh 19 loại PII, lập danh sách nghi sót tên & nghi trùng gần, và gán 8 lĩnh vực.

    Theo quy tắc chốt ngày 22/10 (nhật ký bước 9):
    - Chỉ tự động loại dòng trùng tuyệt đối (`trung_tuyet_doi`).
    - Các cặp trùng gần (Jaccard >= 0,85 và cách nhau <= 3 ngày) KHÔNG tự động loại mà đưa vào danh sách
      `danh_sach_nghi_trung_gan` để người rà soát xác nhận cùng chi tiết vụ việc.
    """
    t0 = time.perf_counter()
    if not isinstance(df_tho, pd.DataFrame):
        raise ValueError("Dữ liệu đầu vào phải là bảng phản ánh (DataFrame).")

    if len(df_tho) == 0:
        raise ValueError("Tệp rỗng (0 dòng)")

    df = _chuan_hoa_ten_cot(df_tho)
    cot_bat_buoc = ["tieu_de", "noi_dung", "ngay_phan_anh"]
    thieu = [c for c in cot_bat_buoc if c not in df.columns]
    if thieu:
        raise ValueError(f"Thiếu cột bắt buộc: {', '.join(thieu)}.")

    tong_dau_vao = len(df)
    chi_tiet_loai = {
        "trung_tuyet_doi": 0,
        "trung_gan": 0,
        "rong": 0,
        "thu_nghiem": 0,
        "ngoai_pham_vi_R14": 0,
    }

    da_an_danh_san = ("tieu_de_an_danh" in df_tho.columns) and ("noi_dung_an_danh" in df_tho.columns)
    if da_an_danh_san:
        df["tieu_de"] = df["tieu_de"].apply(nfc)
        df["noi_dung"] = df["noi_dung"].apply(nfc)
    else:
        df["tieu_de"] = df["tieu_de"].apply(lambda x: _cat_khoi_cung_chu_de(nfc(x)))
        df["noi_dung"] = df["noi_dung"].apply(lambda x: _cat_khoi_cung_chu_de(nfc(x)))
    df["ngay_phan_anh_dt"] = pd.to_datetime(df["ngay_phan_anh"], dayfirst=True, errors="coerce")

    giu_mask = []
    seen_exact: set[str] = set()
    NGUONG_TRUNG_GAN = 0.85
    date_buckets: dict[int, list[tuple[str, set[str], int, str]]] = defaultdict(list)
    nodate_bucket: list[tuple[str, set[str], int, str]] = []
    danh_sach_nghi_trung_gan: list[dict] = []

    has_giu_lai = "giu_lai" in df.columns
    for row_idx, row in df.iterrows():
        td = row["tieu_de"]
        nd = row["noi_dung"]
        row_id = str(row["id"]) if "id" in df.columns else (str(row["ID"]) if "ID" in df.columns else f"Dòng {row_idx + 1}")

        if has_giu_lai:
            gl_val = str(row["giu_lai"]).strip().upper()
            if gl_val in {"CÓ", "CO", "1", "TRUE"}:
                giu_mask.append(True)
            else:
                ttd = str(row.get("trung_tuyet_doi", "")).strip().upper() in {"CÓ", "CO", "1", "TRUE"}
                tg = str(row.get("trung_gan", "")).strip().upper() in {"CÓ", "CO", "1", "TRUE"}
                knd = str(row.get("khong_noi_dung", "")).strip().upper() in {"CÓ", "CO", "1", "TRUE"}
                if ttd:
                    chi_tiet_loai["trung_tuyet_doi"] += 1
                elif tg:
                    chi_tiet_loai["trung_gan"] += 1
                elif _la_dong_rong(td, nd):
                    chi_tiet_loai["rong"] += 1
                elif _la_dong_thu_nghiem(td, nd):
                    chi_tiet_loai["thu_nghiem"] += 1
                elif knd or _la_dong_r14(td, nd):
                    chi_tiet_loai["ngoai_pham_vi_R14"] += 1
                else:
                    chi_tiet_loai["ngoai_pham_vi_R14"] += 1
                giu_mask.append(False)
            continue

        if _la_dong_rong(td, nd):
            chi_tiet_loai["rong"] += 1
            giu_mask.append(False)
            continue

        if _la_dong_thu_nghiem(td, nd):
            chi_tiet_loai["thu_nghiem"] += 1
            giu_mask.append(False)
            continue

        norm_key = re.sub(r"\s+", " ", f"{td} || {nd}").strip().lower()
        if norm_key in seen_exact:
            chi_tiet_loai["trung_tuyet_doi"] += 1
            giu_mask.append(False)
            continue

        if _la_dong_r14(td, nd):
            chi_tiet_loai["ngoai_pham_vi_R14"] += 1
            giu_mask.append(False)
            continue

        toks = _token_set(f"{td} {nd}")
        n_toks = len(toks)
        ngay = row["ngay_phan_anh_dt"]
        day_ord = ngay.toordinal() if pd.notna(ngay) else None

        buckets_to_check = []
        if day_ord is not None:
            for d_check in range(day_ord - 3, day_ord + 4):
                if d_check in date_buckets:
                    buckets_to_check.append(date_buckets[d_check])
        if nodate_bucket:
            buckets_to_check.append(nodate_bucket)

        for bucket in buckets_to_check:
            matched_pair = False
            for prev_id, prev_toks, n_prev, prev_td in bucket:
                if min(n_toks, n_prev) < NGUONG_TRUNG_GAN * max(n_toks, n_prev):
                    continue
                j_score = _jaccard(toks, prev_toks)
                if j_score >= NGUONG_TRUNG_GAN:
                    danh_sach_nghi_trung_gan.append({
                        "dong_truoc": prev_id,
                        "dong_sau": row_id,
                        "jaccard": round(j_score, 3),
                        "tieu_de_truoc": prev_td[:80],
                        "tieu_de_sau": td[:80],
                    })
                    matched_pair = True
                    break
            if matched_pair:
                break

        seen_exact.add(norm_key)
        if day_ord is not None:
            date_buckets[day_ord].append((row_id, toks, n_toks, td))
        else:
            nodate_bucket.append((row_id, toks, n_toks, td))
        giu_mask.append(True)

    df_sach = df[giu_mask].copy().reset_index(drop=True)

    existing_lv_col = None
    for cand_col in ("nhom_thu_tuc", "linh_vuc"):
        if cand_col in df_sach.columns:
            existing_lv_col = cand_col
            break

    pii_counter: Counter = Counter()
    if da_an_danh_san:
        for s in df_sach["tieu_de"].tolist() + df_sach["noi_dung"].tolist():
            for tag in DANH_SACH_19_NHAN:
                c_tag = len(re.findall(rf"\[{tag}\]", str(s)))
                if c_tag:
                    pii_counter[tag] += c_tag
    else:
        td_out, nd_out = [], []
        for td_s, nd_s in zip(df_sach["tieu_de"], df_sach["noi_dung"]):
            row_names: set[str] = set()
            td_a = _an_danh_van_ban(td_s, pii_counter, row_names)
            nd_a = _an_danh_van_ban(nd_s, pii_counter, row_names)
            if row_names:
                td_a = _thay_ten_trung_lap_trong_dong(td_a, row_names, pii_counter)
                nd_a = _thay_ten_trung_lap_trong_dong(nd_a, row_names, pii_counter)
            td_out.append(td_a)
            nd_out.append(nd_a)
        df_sach["tieu_de"] = td_out
        df_sach["noi_dung"] = nd_out

    nghi_list = []
    danh_sach_nghi_sot = []
    for i, r in df_sach.iterrows():
        cum_nghi = _kiem_tra_nghi_con_ten(f"{r['tieu_de']} {r['noi_dung']}")
        nghi_list.append(cum_nghi)
        if cum_nghi:
            danh_sach_nghi_sot.append({
                "dong": int(i + 1),
                "id": str(r["id"]) if "id" in df_sach.columns else f"Dòng {i + 1}",
                "cum_nghi_ten": cum_nghi,
                "trich_doan": str(r["noi_dung"])[:160] + ("..." if len(str(r["noi_dung"])) > 160 else ""),
            })
    df_sach["nghi_con_ten"] = nghi_list

    if existing_lv_col is not None:
        lv_out = []
        for lv_val, td, nd in zip(df_sach[existing_lv_col], df_sach["tieu_de"], df_sach["noi_dung"]):
            s_lv = nfc(lv_val).strip()
            if s_lv and s_lv.lower() not in {"nan", "none", "null"}:
                lv_out.append(s_lv)
            else:
                lv_out.append(gan_linh_vuc(td, nd))
        df_sach["nhom_thu_tuc"] = lv_out
    else:
        df_sach["nhom_thu_tuc"] = [
            gan_linh_vuc(td, nd) for td, nd in zip(df_sach["tieu_de"], df_sach["noi_dung"])
        ]

    df_sach["text_nfc"] = (
        df_sach["tieu_de"].fillna("") + " - " + df_sach["noi_dung"].fillna("")
    ).apply(nfc)

    df_sach["ngay_phan_anh"] = df_sach["ngay_phan_anh_dt"].dt.strftime("%d/%m/%Y").fillna(
        df_sach["ngay_phan_anh"].astype(str)
    )

    cot_loai_nhay_cam = [c for c in ["duong_dan", "đường dẫn", "url"] if c in df_sach.columns]
    if cot_loai_nhay_cam:
        df_sach = df_sach.drop(columns=cot_loai_nhay_cam)

    cot_dau_tien = ["tieu_de", "noi_dung", "text_nfc", "ngay_phan_anh", "nhom_thu_tuc", "nghi_con_ten"]
    cot_con_lai = [c for c in df_sach.columns if c not in cot_dau_tien and c != "ngay_phan_anh_dt"]
    df_sach = df_sach[cot_dau_tien + cot_con_lai]

    tong_loai = sum(chi_tiet_loai.values())
    thong_ke_loai = {
        "tong_dau_vao": int(tong_dau_vao),
        "tong_giu_lai": int(len(df_sach)),
        "tong_loai": int(tong_loai),
        "chi_tiet": chi_tiet_loai,
        "so_cap_nghi_trung_gan": int(len(danh_sach_nghi_trung_gan)),
        "danh_sach_nghi_trung_gan": danh_sach_nghi_trung_gan,
        "thoi_gian_giay": round(time.perf_counter() - t0, 3),
    }

    theo_loai_dict = {k: int(v) for k, v in pii_counter.most_common() if v > 0}
    thong_ke_an_danh = {
        "tong_luot_thay": int(sum(theo_loai_dict.values())),
        "theo_loai": theo_loai_dict,
        "so_dong_nghi_con_ten": int(len(danh_sach_nghi_sot)),
        "danh_sach_nghi_con_ten": danh_sach_nghi_sot,
    }

    return df_sach, thong_ke_loai, thong_ke_an_danh
