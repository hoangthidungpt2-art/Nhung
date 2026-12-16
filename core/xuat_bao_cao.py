"""Mô-đun Bước 6: Xuất báo cáo 1 trang dành cho Lãnh đạo (văn phong tham mưu - điều hành, tự động phân tích & đề xuất).

Dự án: CSI-Public (Đội Bunny Squad - AQ2026-163)
"""
from __future__ import annotations

from datetime import datetime
import html
import pandas as pd


def _danh_gia_muc_do(csi: float) -> tuple[str, str, str]:
    """Trả về (nhãn mức độ, màu chữ, màu nền) theo điểm hài lòng CSI."""
    if csi < 50:
        return "Báo động đỏ", "#B91C1C", "#FEE2E2"
    if csi < 65:
        return "Cần ưu tiên", "#B45309", "#FEF3C7"
    return "Tương đối ổn định", "#1E40AF", "#DBEAFE"


def _dich_ghi_chu_hanh_chinh(n_dong: int, raw_note: str) -> str:
    """Chuyển ghi chú kỹ thuật sang ngôn ngữ điều hành dễ hiểu."""
    notes = []
    if n_dong < 30:
        notes.append(f"Ít phản ánh ({n_dong} lượt), điểm tham khảo")
    if "chạm biên" in str(raw_note).lower():
        notes.append("Lỗi tập trung lệch rõ về một nhóm nguyên nhân")
    if not notes:
        return "Dữ liệu đủ độ tin cậy"
    return "; ".join(notes)


def _phan_tich_va_dan_dat(df_csi: pd.DataFrame) -> dict:
    """Tự động tổng hợp nhận định bức tranh chung, phân nhóm nguyên nhân và kiến nghị hành động cho lãnh đạo."""
    if df_csi.empty:
        return {
            "tom_tat_chung": "Chưa đủ dữ liệu phản ánh hợp lệ để đưa ra nhận định điều hành.",
            "nhom_ky_thuat": [],
            "nhom_thoi_gian": [],
            "kien_nghi": ["Tiếp tục thu thập thêm phản ánh thực tế từ Cổng Dịch vụ công."],
        }

    tong_pa = int(df_csi["N_j"].sum())
    csi_tb = float((df_csi["CSI"] * df_csi["N_j"]).sum() / tong_pa) if tong_pa > 0 else float(df_csi["CSI"].mean())

    # Sắp xếp từ CSI thấp nhất (bức xúc nhất) lên cao nhất
    df_sorted = df_csi.sort_values("CSI", ascending=True).reset_index(drop=True)
    top_thap = df_sorted.head(2)

    # Phân nhóm lĩnh vực theo nguyên nhân gốc rễ
    nhom_kt = []  # Lỗi kỹ thuật >= 40%
    nhom_tg = []  # Chậm xử lý >= 40%
    for _, r in df_sorted.iterrows():
        lv = str(r["linh_vuc"])
        kt = float(r["s_KN3"]) * 100
        tg = float(r["s_KN4"]) * 100
        n_j = int(r["N_j"])
        if kt >= 40:
            nhom_kt.append(f"<b>{html.escape(lv)}</b> ({kt:.1f}% phản ánh lỗi kỹ thuật, {n_j} lượt)")
        if tg >= 40:
            nhom_tg.append(f"<b>{html.escape(lv)}</b> ({tg:.1f}% phản ánh chậm trễ, {n_j} lượt)")

    # Câu dẫn dắt bức tranh tổng thể
    r1 = top_thap.iloc[0]
    lv1, csi1, n1 = str(r1["linh_vuc"]), float(r1["CSI"]), int(r1["N_j"])
    kt1, tg1 = float(r1["s_KN3"]) * 100, float(r1["s_KN4"]) * 100

    dan_dat_1 = (
        f"Trên tổng số <b>{tong_pa} phản ánh hợp lệ</b>, điểm hài lòng bình quân toàn kỳ đạt <b>{csi_tb:.1f}/100 điểm</b>. "
        f"Điểm nghẽn nghiêm trọng nhất rơi vào nhóm <b>{html.escape(lv1)}</b> (chỉ đạt <b>{csi1:.1f}/100 điểm</b> qua {n1} phản ánh), "
        f"trong đó tỷ lệ gặp lỗi kỹ thuật chiếm <b>{kt1:.1f}%</b> và chậm trễ xử lý chiếm <b>{tg1:.1f}%</b>."
    )

    if len(top_thap) > 1:
        r2 = top_thap.iloc[1]
        dan_dat_2 = (
            f"Đứng thứ hai về mức độ bức xúc là <b>{html.escape(str(r2['linh_vuc']))}</b> "
            f"(<b>{float(r2['CSI']):.1f}/100 điểm</b> — lỗi kỹ thuật {float(r2['s_KN3'])*100:.1f}%, chậm xử lý {float(r2['s_KN4'])*100:.1f}%). "
            f"Phân tích dữ liệu cho thấy bức xúc của người dân phân hóa thành 2 nhóm nguyên nhân rõ rệt, đòi hỏi giải pháp điều hành khác nhau thay vì dàn trải:"
        )
    else:
        dan_dat_2 = "Phân tích dữ liệu cho thấy cần tập trung nguồn lực xử lý đúng nguyên nhân gốc rễ:"

    # Kiến nghị hành động cụ thể theo nhóm nguyên nhân
    kien_nghi = []
    if nhom_kt:
        kien_nghi.append(
            "<b>1. Chỉ đạo khối Công nghệ thông tin &amp; Vận hành Cổng khắc phục ngay lỗi kết nối/đồng bộ dữ liệu:</b> "
            f"Tập trung rà soát hạ tầng tại các lĩnh vực đang có tỷ lệ lỗi kỹ thuật cao gồm {', '.join(nhom_kt)}. "
            "Cần kiểm tra lỗi liên thông dữ liệu chuyên ngành (như VssID, xác thực tài khoản, tra cứu trạng thái hồ sơ) để người dân không phải nộp đi nộp lại."
        )
    if nhom_tg:
        kien_nghi.append(
            "<b>2. Siết kỷ luật thời hạn giải quyết &amp; công khai tiến độ xử lý hồ sơ:</b> "
            f"Chấn chỉnh quy trình tiếp nhận, luân chuyển tại bộ phận một cửa đối với các lĩnh vực chậm trễ cao gồm {', '.join(nhom_tg)}. "
            "Áp dụng cảnh báo tự động hồ sơ sắp quá hạn và bắt buộc nêu rõ lý do khi trả/yêu cầu bổ sung hồ sơ."
        )
    if not kien_nghi:
        kien_nghi.append(
            "<b>1. Duy trì giám sát định kỳ theo tuần:</b> Các lĩnh vực hiện chưa phát sinh đột biến về lỗi kỹ thuật hay chậm trễ; "
            "tiếp tục theo dõi biến động phản ánh để kịp thời phát hiện điểm nghẽn mới."
        )

    kien_nghi.append(
        "<b>3. Lưu ý nguyên tắc sử dụng chỉ số trong chỉ đạo điều hành:</b> "
        "Các lĩnh vực có ít phản ánh (dưới 30 lượt) hoặc biên độ dao động chồng lấn nhau chỉ dùng làm tín hiệu cảnh báo sớm để kiểm tra quy trình, "
        "không sử dụng để xếp hạng thi đua cứng giữa các đơn vị."
    )

    return {
        "dan_dat_1": dan_dat_1,
        "dan_dat_2": dan_dat_2,
        "nhom_kt": nhom_kt,
        "nhom_tg": nhom_tg,
        "kien_nghi": kien_nghi,
    }


def tao_bao_cao_html(
    ten_nguon: str,
    thong_ke_loai: dict,
    thong_ke_an_danh: dict,
    df_csi: pd.DataFrame,
    qubo_summary: dict | None = None,
) -> bytes:
    """Tạo báo cáo tham mưu 1-2 trang chuẩn văn phong điều hành cho lãnh đạo."""
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    phan_tich = _phan_tich_va_dan_dat(df_csi)

    # Sắp xếp bảng theo CSI tăng dần (lĩnh vực bức xúc nhất lên đầu để lãnh đạo dễ theo dõi)
    df_hien = df_csi.sort_values("CSI", ascending=True).reset_index(drop=True) if not df_csi.empty else df_csi

    rows_html = []
    for _, r in df_hien.iterrows():
        n_dong = int(r["N_j"])
        csi_val = float(r["CSI"])
        kt_val = float(r["s_KN3"]) * 100
        tg_val = float(r["s_KN4"]) * 100
        cd = float(r["can_duoi"])
        ct = float(r["can_tren"])
        nhan_md, mau_chu, mau_nen = _danh_gia_muc_do(csi_val)
        ghi_chu_dep = _dich_ghi_chu_hanh_chinh(n_dong, r.get("ghi_chu", ""))

        rows_html.append(
            f"<tr>"
            f"<td><b>{html.escape(str(r['linh_vuc']))}</b></td>"
            f"<td style='text-align:center'>{n_dong}</td>"
            f"<td style='text-align:center'>{kt_val:.1f}%</td>"
            f"<td style='text-align:center'>{tg_val:.1f}%</td>"
            f"<td style='text-align:center; font-size:13px'><b>{csi_val:.1f}</b></td>"
            f"<td style='text-align:center'><span style='background:{mau_nen}; color:{mau_chu}; padding:2px 8px; border-radius:10px; font-weight:bold; font-size:11px'>{nhan_md}</span></td>"
            f"<td style='text-align:center; color:#475569'>{cd:.0f} – {ct:.0f}</td>"
            f"<td style='color:#334155'>{html.escape(ghi_chu_dep)}</td>"
            f"</tr>"
        )

    nhom_kt_html = (
        f"<li><b>Nhóm bức xúc do Lỗi kỹ thuật hệ thống:</b> {', '.join(phan_tich['nhom_kt'])}.</li>"
        if phan_tich["nhom_kt"] else ""
    )
    nhom_tg_html = (
        f"<li><b>Nhóm bức xúc do Chậm trễ giải quyết hồ sơ:</b> {', '.join(phan_tich['nhom_tg'])}.</li>"
        if phan_tich["nhom_tg"] else ""
    )
    kien_nghi_items = "".join(f"<li style='margin-bottom:6px'>{item}</li>" for item in phan_tich["kien_nghi"])

    if qubo_summary:
        chon_str = ", ".join(qubo_summary.get("goi_chon", [])) or "Chưa chọn giải pháp nào"
        qubo_html = f"""
        <div class="action-box">
          <h3>4. Phương án phân bổ ngân sách tối ưu (Gợi ý từ mô hình QUBO)</h3>
          <p style="margin:4px 0">Trong điều kiện nguồn lực giới hạn ở mức <b>{qubo_summary.get('ngan_sach', 9)} đơn vị ngân sách</b>, hệ thống tính toán phương án mang lại hiệu quả cải thiện cao nhất là ưu tiên đầu tư đồng thời vào:</p>
          <p style="margin:6px 0; font-size:13.5px; color:#1B365D"><b>&#10148; {html.escape(chon_str)}</b></p>
          <p style="margin:0; font-size:12px; color:#334155">
            • <b>Hiệu quả kỳ vọng:</b> Đạt <b>{qubo_summary.get('loi_ich', 0)} điểm lợi ích</b> (cao nhất trong toàn bộ các phương án khả thi).<br/>
            • <b>Mức chi ngân sách:</b> Sử dụng <b>{qubo_summary.get('chi_phi', 0)}/{qubo_summary.get('ngan_sach', 9)} đơn vị</b> (tối ưu trọn vẹn ngân sách được cấp).
          </p>
        </div>
        """
    else:
        qubo_html = ""

    doc_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<title>Báo cáo Tham mưu Điều hành — CSI-Public</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; color: #0F172A; margin: 20px 28px; line-height: 1.48; font-size: 13px; }}
  .header {{ background: #1B365D; color: #FFFFFF; padding: 14px 20px; border-radius: 6px; margin-bottom: 12px; }}
  .header h1 {{ margin: 0 0 4px 0; font-size: 17.5px; letter-spacing: 0.3px; }}
  .header p {{ margin: 0; font-size: 12px; color: #E2E8F0; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 12px; }}
  .kpi {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-left: 4px solid #1B365D; padding: 8px 12px; border-radius: 4px; }}
  .kpi .lbl {{ font-size: 11px; color: #475569; font-weight: bold; }}
  .kpi .val {{ font-size: 17px; font-weight: bold; color: #1B365D; margin-top: 2px; }}
  .lead-box {{ background: #FFFBEB; border-left: 4px solid #D97706; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px; }}
  .recommend-box {{ background: #F0FDF4; border-left: 4px solid #15803D; padding: 10px 14px; border-radius: 4px; margin-top: 10px; }}
  .action-box {{ background: #EFF6FF; border-left: 4px solid #1B365D; padding: 10px 14px; border-radius: 4px; margin-top: 10px; }}
  h3 {{ color: #1B365D; border-bottom: 1.5px solid #CBD5E1; padding-bottom: 3px; margin: 11px 0 7px 0; font-size: 14px; }}
  ul {{ margin: 5px 0 5px 18px; padding: 0; }}
  li {{ margin-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 8px; font-size: 12px; }}
  th {{ background: #1B365D; color: #FFFFFF; padding: 6px 8px; text-align: left; font-weight: 600; }}
  td {{ border-bottom: 1px solid #E2E8F0; padding: 5px 8px; }}
  tr:nth-child(even) {{ background: #F8FAFC; }}
  .note {{ font-size: 11px; color: #64748B; margin-top: 10px; border-top: 1px dashed #CBD5E1; padding-top: 7px; }}
  @media print {{ body {{ margin: 10px; }} }}
</style>
</head>
<body>
  <div class="header">
    <h1>BÁO CÁO THAM MƯU MỨC ĐỘ HÀI LÒNG DỊCH VỤ CÔNG (CSI-PUBLIC)</h1>
    <p>Nguồn dữ liệu: {html.escape(ten_nguon)} &nbsp;|&nbsp; Ngày lập: {now_str} &nbsp;|&nbsp; Hệ thống phân tích phản ánh công dân CSI-Public</p>
  </div>

  <div class="kpi-grid">
    <div class="kpi"><div class="lbl">Tổng phản ánh tiếp nhận</div><div class="val">{thong_ke_loai.get('tong_dau_vao', 0):,} lượt</div></div>
    <div class="kpi"><div class="lbl">Phản ánh hợp lệ phân tích</div><div class="val">{thong_ke_loai.get('tong_giu_lai', 0):,} lượt</div></div>
    <div class="kpi"><div class="lbl">Trùng lặp / Ngoài phạm vi</div><div class="val">{thong_ke_loai.get('tong_loai', 0):,} lượt</div></div>
    <div class="kpi"><div class="lbl">Thông tin cá nhân đã ẩn</div><div class="val">{thong_ke_an_danh.get('tong_luot_thay', 0):,} mục</div></div>
  </div>

  <div class="lead-box">
    <b style="color:#92400E; font-size:13.5px">1. NHẬN ĐỊNH TỔNG QUAN &amp; PHÂN TÍCH NGUYÊN NHÂN</b>
    <p style="margin:5px 0">{phan_tich['dan_dat_1']}</p>
    <p style="margin:5px 0">{phan_tich['dan_dat_2']}</p>
    <ul>
      {nhom_kt_html}
      {nhom_tg_html}
    </ul>
  </div>

  <h3>2. Bảng theo dõi mức độ hài lòng theo từng lĩnh vực (Sắp xếp từ lĩnh vực bức xúc nhất)</h3>
  <table>
    <thead>
      <tr>
        <th>Lĩnh vực thủ tục</th>
        <th style="text-align:center">Số phản ánh</th>
        <th style="text-align:center">Lỗi kỹ thuật</th>
        <th style="text-align:center">Chậm xử lý</th>
        <th style="text-align:center">Điểm CSI</th>
        <th style="text-align:center">Mức độ</th>
        <th style="text-align:center">Biên độ dao động</th>
        <th>Lưu ý độ tin cậy</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html)}
    </tbody>
  </table>

  <div class="recommend-box">
    <b style="color:#166534; font-size:13.5px">3. KIẾN NGHỊ GIẢI PHÁP CHỈ ĐẠO ĐIỀU HÀNH</b>
    <ul style="margin-top:6px">
      {kien_nghi_items}
    </ul>
  </div>

  {qubo_html}

  <p class="note">
    <b>Cơ sở phương pháp &amp; bảo mật dữ liệu:</b>
    (1) <i>Điểm CSI</i> đo mức độ hài lòng trên thang 100, tổng hợp từ tỷ lệ phản ánh gặp lỗi kỹ thuật và chậm xử lý (đã hiệu chỉnh sai số mô hình phân loại);
    (2) <i>Biên độ dao động</i> thể hiện khoảng ước tính ở độ tin cậy 95%;
    (3) Toàn bộ dữ liệu cá nhân công dân đã được tự động ẩn danh theo định hướng Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15.
  </p>
</body>
</html>"""
    return doc_html.encode("utf-8")
