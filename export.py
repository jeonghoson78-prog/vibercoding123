"""엑셀보내기 및 인쇄용 보고서 생성"""

import html
import io
from datetime import date
from typing import Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import database as db

APARTMENT_NAME = "아파트 관리사무소"


def _thin_border() -> Border:
    side = Side(style="thin", color="CCCCCC")
    return Border(left=side, right=side, top=side, bottom=side)


def _style_header_row(ws, row: int, col_count: int) -> None:
    fill = PatternFill("solid", fgColor="2F5496")
    font = Font(color="FFFFFF", bold=True, size=11)
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _thin_border()


def _auto_width(ws, min_width: int = 10, max_width: int = 40) -> None:
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        width = min(max(length + 2, min_width), max_width)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = width


def export_daily_logs_excel(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> bytes:
    logs = db.list_daily_logs(limit=1000, start_date=start_date, end_date=end_date)
    wb = Workbook()
    ws = wb.active
    ws.title = "공용업무일지"

    ws.merge_cells("A1:F1")
    title = ws["A1"]
    title.value = f"{APARTMENT_NAME} - 공용업무일지"
    title.font = Font(size=14, bold=True)
    title.alignment = Alignment(horizontal="center")

    headers = ["작성일", "작성자", "공용업무", "직원교육", "관리소장지시", "최종수정"]
    ws.append([])
    ws.append(headers)
    _style_header_row(ws, 3, len(headers))

    for log in logs:
        ws.append([
            log["log_date"],
            log.get("writer") or "",
            log.get("common_work") or "",
            log.get("staff_education") or "",
            log.get("director_instructions") or "",
            log.get("updated_at") or "",
        ])

    for row in ws.iter_rows(min_row=4, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = _thin_border()

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_visits_excel(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    dong: str = "",
    ho: str = "",
) -> bytes:
    visits = db.search_visits(dong=dong, ho=ho, start_date=start_date, end_date=end_date)
    wb = Workbook()
    ws = wb.active
    ws.title = "세대방문일지"

    ws.merge_cells("A1:H1")
    title = ws["A1"]
    title.value = f"{APARTMENT_NAME} - 세대방문일지"
    title.font = Font(size=14, bold=True)
    title.alignment = Alignment(horizontal="center")

    headers = ["방문일", "동", "호", "유형", "방문내용", "방문자", "비고", "등록일시"]
    ws.append([])
    ws.append(headers)
    _style_header_row(ws, 3, len(headers))

    for v in visits:
        ws.append([
            v["visit_date"],
            v["dong"],
            v["ho"],
            v.get("visit_type") or "",
            v.get("content") or "",
            v.get("visitor_name") or "",
            v.get("notes") or "",
            v.get("created_at") or "",
        ])

    for row in ws.iter_rows(min_row=4, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = _thin_border()

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_combined_excel(report_date: date) -> bytes:
    daily = db.get_daily_log(report_date)
    visits = db.get_visits_by_date(report_date)

    wb = Workbook()

    ws1 = wb.active
    ws1.title = "공용업무일지"
    ws1.merge_cells("A1:B1")
    ws1["A1"] = f"{APARTMENT_NAME} 업무일지 ({report_date.isoformat()})"
    ws1["A1"].font = Font(size=14, bold=True)

    sections = [
        ("작성자", daily.get("writer") if daily else ""),
        ("공용업무", daily.get("common_work") if daily else ""),
        ("직원 교육사항", daily.get("staff_education") if daily else ""),
        ("관리소장 지시사항", daily.get("director_instructions") if daily else ""),
    ]
    row = 3
    for label, value in sections:
        ws1.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws1.cell(row=row, column=2, value=value or "(없음)")
        ws1.cell(row=row, column=2).alignment = Alignment(wrap_text=True)
        row += 1

    ws1.column_dimensions["A"].width = 18
    ws1.column_dimensions["B"].width = 60

    ws2 = wb.create_sheet("세대방문일지")
    headers = ["방문일", "동", "호", "유형", "방문내용", "방문자", "비고"]
    ws2.append(headers)
    _style_header_row(ws2, 1, len(headers))
    for v in visits:
        ws2.append([
            v["visit_date"], v["dong"], v["ho"],
            v.get("visit_type") or "", v.get("content") or "",
            v.get("visitor_name") or "", v.get("notes") or "",
        ])
    for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = _thin_border()
    _auto_width(ws2)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _esc(text: str) -> str:
    return html.escape(str(text or "")).replace("\n", "<br>")


_PRINT_CSS = """
@page { size: A4; margin: 18mm; }
body { font-family: 'Malgun Gothic', sans-serif; color: #222; font-size: 12pt; }
.header { text-align: center; border-bottom: 2px solid #2F5496; padding-bottom: 12px; margin-bottom: 20px; }
.header h1 { margin: 0; font-size: 20pt; color: #2F5496; }
.header p { margin: 6px 0 0; color: #666; }
.section { margin-bottom: 18px; page-break-inside: avoid; }
.section h2 { font-size: 13pt; color: #2F5496; border-left: 4px solid #2F5496; padding-left: 8px; margin-bottom: 8px; }
.box { border: 1px solid #ccc; padding: 12px; min-height: 60px; white-space: pre-wrap; line-height: 1.6; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th { background: #2F5496; color: white; padding: 8px; text-align: center; font-size: 10pt; }
td { border: 1px solid #ccc; padding: 8px; font-size: 10pt; vertical-align: top; }
.footer { margin-top: 30px; text-align: right; color: #888; font-size: 9pt; }
@media print { .no-print { display: none; } }
"""


def generate_daily_report_html(report_date: date) -> str:
    daily = db.get_daily_log(report_date)
    visits = db.get_visits_by_date(report_date)
    date_str = report_date.strftime("%Y년 %m월 %d일")

    visit_rows = ""
    for v in visits:
        visit_rows += f"""
        <tr>
            <td>{_esc(v['dong'])}동 {_esc(v['ho'])}호</td>
            <td>{_esc(v.get('visit_type', ''))}</td>
            <td>{_esc(v.get('content', ''))}</td>
            <td>{_esc(v.get('visitor_name', ''))}</td>
            <td>{_esc(v.get('notes', ''))}</td>
        </tr>"""

    if not visit_rows:
        visit_rows = '<tr><td colspan="5" style="text-align:center;color:#888;">방문 기록 없음</td></tr>'

    writer = daily.get("writer", "") if daily else ""
    common = daily.get("common_work", "") if daily else ""
    education = daily.get("staff_education", "") if daily else ""
    instructions = daily.get("director_instructions", "") if daily else ""

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>업무일지 {report_date.isoformat()}</title>
<style>{_PRINT_CSS}</style>
</head>
<body>
<div class="header">
    <h1>{_esc(APARTMENT_NAME)} 업무일지</h1>
    <p>{date_str} &nbsp;|&nbsp; 작성자: {_esc(writer) or '-'}</p>
</div>

<div class="section">
    <h2>금일 공용업무</h2>
    <div class="box">{_esc(common) or '(없음)'}</div>
</div>

<div class="section">
    <h2>직원 교육사항</h2>
    <div class="box">{_esc(education) or '(없음)'}</div>
</div>

<div class="section">
    <h2>관리소장 지시사항</h2>
    <div class="box">{_esc(instructions) or '(없음)'}</div>
</div>

<div class="section">
    <h2>세대방문일지 ({len(visits)}건)</h2>
    <table>
        <thead>
            <tr><th>세대</th><th>유형</th><th>방문내용</th><th>방문자</th><th>비고</th></tr>
        </thead>
        <tbody>{visit_rows}</tbody>
    </table>
</div>

<div class="footer">출력일시: {date.today().isoformat()}</div>

<p class="no-print" style="text-align:center;margin-top:30px;">
    <button onclick="window.print()" style="padding:10px 24px;font-size:14px;cursor:pointer;">
        🖨️ 인쇄하기
    </button>
</p>
</body>
</html>"""


def generate_household_report_html(dong: str, ho: str) -> str:
    visits = db.get_visits_by_household(dong, ho)
    household = f"{dong}동 {ho}호"

    rows = ""
    for v in visits:
        rows += f"""
        <tr>
            <td>{_esc(v['visit_date'])}</td>
            <td>{_esc(v.get('visit_type', ''))}</td>
            <td>{_esc(v.get('content', ''))}</td>
            <td>{_esc(v.get('visitor_name', ''))}</td>
            <td>{_esc(v.get('notes', ''))}</td>
        </tr>"""

    if not rows:
        rows = '<tr><td colspan="5" style="text-align:center;color:#888;">방문 기록 없음</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>세대방문이력 {household}</title>
<style>{_PRINT_CSS}</style>
</head>
<body>
<div class="header">
    <h1>세대방문 이력 보고서</h1>
    <p>{_esc(household)} &nbsp;|&nbsp; 총 {len(visits)}건</p>
</div>

<table>
    <thead>
        <tr><th>방문일</th><th>유형</th><th>방문내용</th><th>방문자</th><th>비고</th></tr>
    </thead>
    <tbody>{rows}</tbody>
</table>

<div class="footer">출력일시: {date.today().isoformat()}</div>

<p class="no-print" style="text-align:center;margin-top:30px;">
    <button onclick="window.print()" style="padding:10px 24px;font-size:14px;cursor:pointer;">
        🖨️ 인쇄하기
    </button>
</p>
</body>
</html>"""
