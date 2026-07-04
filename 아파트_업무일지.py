import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(BASE_DIR, "아파트_업무일지.xlsx")

WORK_HEADERS = ["번호", "날짜", "시간", "구분", "업무내용", "담당자", "비고"]
VISIT_HEADERS = ["번호", "날짜", "시간", "동", "호", "입주민명", "연락처", "방문목적", "처리내용", "담당자", "후속조치", "비고"]

WORK_CATEGORIES = ["일반", "민원", "점검", "회의", "시설", "경비", "청소", "기타"]
VISIT_PURPOSES = ["민원접수", "시설점검", "고지/안내", "수리확인", "입주/퇴거", "기타"]


def fmt_now_date():
    return datetime.now().strftime("%Y-%m-%d")


def fmt_now_time():
    return datetime.now().strftime("%H:%M")


def style_header_row(ws, headers):
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    header_font = Font(bold=True, color="FFFFFF")
    for col, title in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        width = max(10, min(40, len(title) * 2 + 6))
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A2"


def ensure_excel():
    if os.path.exists(EXCEL_FILE):
        return

    wb = Workbook()
    ws_work = wb.active
    ws_work.title = "업무일지"
    style_header_row(ws_work, WORK_HEADERS)

    ws_visit = wb.create_sheet("동호방문기록")
    style_header_row(ws_visit, VISIT_HEADERS)

    wb.save(EXCEL_FILE)


def read_sheet(sheet_name, headers):
    ensure_excel()
    wb = load_workbook(EXCEL_FILE)
    ws = wb[sheet_name]
    rows = []
    for row in ws.iter_rows(min_row=2, max_col=len(headers), values_only=True):
        if not any(row):
            continue
        record = {}
        for i, key in enumerate(headers):
            value = row[i] if i < len(row) else ""
            record[key] = "" if value is None else str(value)
        rows.append(record)
    wb.close()
    return rows


def append_row(sheet_name, headers, values):
    ensure_excel()
    wb = load_workbook(EXCEL_FILE)
    ws = wb[sheet_name]
    next_no = ws.max_row
    row_values = [next_no] + values
    ws.append(row_values)
    wb.save(EXCEL_FILE)
    wb.close()


def delete_row(sheet_name, row_no):
    ensure_excel()
    wb = load_workbook(EXCEL_FILE)
    ws = wb[sheet_name]
    if row_no < 2 or row_no > ws.max_row:
        wb.close()
        return False
    ws.delete_rows(row_no)
    for i, row in enumerate(ws.iter_rows(min_row=2, max_col=1), start=2):
        row[0].value = i - 1
    wb.save(EXCEL_FILE)
    wb.close()
    return True


class ApartmentLogApp:
    def __init__(self, root):
        self.root = root
        self.root.title("아파트 업무일지")
        self.root.geometry("980x680")
        self.root.minsize(880, 600)
        self.root.configure(bg="#f0f2f5")

        ensure_excel()
        self._setup_styles()
        self._build_ui()
        self.refresh_all()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#f0f2f5")
        style.configure("TNotebook.Tab", padding=[16, 8], font=("Segoe UI", 10))
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("Card.TLabelframe", font=("Segoe UI", 11, "bold"))

    def _build_ui(self):
        header = tk.Frame(self.root, bg="#1e3a5f", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="🏢 아파트 업무일지",
            font=("Segoe UI", 16, "bold"), fg="#ffffff", bg="#1e3a5f",
        ).pack(side="left", padx=24, pady=14)

        tk.Button(
            header, text="📂 엑셀 파일 열기",
            command=self.open_excel, font=("Segoe UI", 10),
            bg="#2d5a8e", fg="#ffffff", relief="flat", padx=12, pady=4,
            cursor="hand2",
        ).pack(side="right", padx=24)

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=16, pady=16)

        self.tab_work = tk.Frame(notebook, bg="#f0f2f5")
        self.tab_visit = tk.Frame(notebook, bg="#f0f2f5")
        self.tab_search = tk.Frame(notebook, bg="#f0f2f5")

        notebook.add(self.tab_work, text="  업무일지  ")
        notebook.add(self.tab_visit, text="  동호 방문기록  ")
        notebook.add(self.tab_search, text="  동호별 조회  ")

        self._build_work_tab()
        self._build_visit_tab()
        self._build_search_tab()

    def _build_work_tab(self):
        form = ttk.LabelFrame(self.tab_work, text="업무 등록", style="Card.TLabelframe", padding=12)
        form.pack(fill="x", padx=8, pady=8)

        self.work_date = tk.StringVar(value=fmt_now_date())
        self.work_time = tk.StringVar(value=fmt_now_time())
        self.work_category = tk.StringVar(value=WORK_CATEGORIES[0])
        self.work_content = tk.StringVar()
        self.work_staff = tk.StringVar()
        self.work_note = tk.StringVar()

        fields = [
            ("날짜", self.work_date, "entry"),
            ("시간", self.work_time, "entry"),
            ("구분", self.work_category, "combo", WORK_CATEGORIES),
            ("업무내용", self.work_content, "entry_wide"),
            ("담당자", self.work_staff, "entry"),
            ("비고", self.work_note, "entry"),
        ]

        for i, field in enumerate(fields):
            label, var, kind = field[0], field[1], field[2]
            tk.Label(form, text=label, bg="#f0f2f5", font=("Segoe UI", 10)).grid(
                row=i // 2, column=(i % 2) * 2, sticky="e", padx=(8, 6), pady=4,
            )
            if kind == "entry":
                ttk.Entry(form, textvariable=var, width=22).grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=4, pady=4,
                )
            elif kind == "entry_wide":
                ttk.Entry(form, textvariable=var, width=52).grid(
                    row=i // 2, column=1, columnspan=3, sticky="we", padx=4, pady=4,
                )
            elif kind == "combo":
                ttk.Combobox(form, textvariable=var, values=field[3], width=20, state="readonly").grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=4, pady=4,
                )

        btn_frame = tk.Frame(form, bg="#f0f2f5")
        btn_frame.grid(row=3, column=2, columnspan=2, sticky="e", padx=8, pady=8)
        ttk.Button(btn_frame, text="등록", command=self.add_work).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="선택 삭제", command=self.delete_work).pack(side="left", padx=4)

        list_frame = ttk.LabelFrame(self.tab_work, text="업무 목록 (엑셀 '업무일지' 시트)", style="Card.TLabelframe", padding=8)
        list_frame.pack(fill="both", expand=True, padx=8, pady=8)

        cols = ("번호", "날짜", "시간", "구분", "업무내용", "담당자", "비고")
        self.work_tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=12)
        widths = [50, 90, 60, 70, 280, 80, 120]
        for col, w in zip(cols, widths):
            self.work_tree.heading(col, text=col)
            self.work_tree.column(col, width=w, anchor="center" if col != "업무내용" else "w")

        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.work_tree.yview)
        self.work_tree.configure(yscrollcommand=scroll.set)
        self.work_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _build_visit_tab(self):
        form = ttk.LabelFrame(self.tab_visit, text="방문 기록 등록", style="Card.TLabelframe", padding=12)
        form.pack(fill="x", padx=8, pady=8)

        self.visit_date = tk.StringVar(value=fmt_now_date())
        self.visit_time = tk.StringVar(value=fmt_now_time())
        self.visit_dong = tk.StringVar()
        self.visit_ho = tk.StringVar()
        self.visit_name = tk.StringVar()
        self.visit_phone = tk.StringVar()
        self.visit_purpose = tk.StringVar(value=VISIT_PURPOSES[0])
        self.visit_content = tk.StringVar()
        self.visit_staff = tk.StringVar()
        self.visit_followup = tk.StringVar()
        self.visit_note = tk.StringVar()

        row1 = tk.Frame(form, bg="#f0f2f5")
        row1.pack(fill="x", pady=2)
        for label, var, width in [
            ("날짜", self.visit_date, 12),
            ("시간", self.visit_time, 8),
            ("동", self.visit_dong, 6),
            ("호", self.visit_ho, 6),
            ("입주민명", self.visit_name, 12),
            ("연락처", self.visit_phone, 14),
        ]:
            tk.Label(row1, text=label, bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
            ttk.Entry(row1, textvariable=var, width=width).pack(side="left", padx=(0, 8))

        row2 = tk.Frame(form, bg="#f0f2f5")
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="방문목적", bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
        ttk.Combobox(row2, textvariable=self.visit_purpose, values=VISIT_PURPOSES, width=14, state="readonly").pack(side="left", padx=(0, 8))
        tk.Label(row2, text="처리내용", bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
        ttk.Entry(row2, textvariable=self.visit_content, width=40).pack(side="left", padx=(0, 8))

        row3 = tk.Frame(form, bg="#f0f2f5")
        row3.pack(fill="x", pady=2)
        for label, var, width in [
            ("담당자", self.visit_staff, 12),
            ("후속조치", self.visit_followup, 20),
            ("비고", self.visit_note, 20),
        ]:
            tk.Label(row3, text=label, bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
            ttk.Entry(row3, textvariable=var, width=width).pack(side="left", padx=(0, 8))

        btn_frame = tk.Frame(form, bg="#f0f2f5")
        btn_frame.pack(fill="x", pady=8)
        ttk.Button(btn_frame, text="방문 기록 등록", command=self.add_visit).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="선택 삭제", command=self.delete_visit).pack(side="left", padx=4)

        list_frame = ttk.LabelFrame(
            self.tab_visit, text="방문 기록 목록 (엑셀 '동호방문기록' 시트)", style="Card.TLabelframe", padding=8,
        )
        list_frame.pack(fill="both", expand=True, padx=8, pady=8)

        cols = ("번호", "날짜", "동", "호", "입주민명", "방문목적", "처리내용", "담당자")
        self.visit_tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=12)
        widths = [50, 90, 50, 50, 90, 90, 220, 80]
        for col, w in zip(cols, widths):
            self.visit_tree.heading(col, text=col)
            self.visit_tree.column(col, width=w, anchor="center" if col != "처리내용" else "w")

        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.visit_tree.yview)
        self.visit_tree.configure(yscrollcommand=scroll.set)
        self.visit_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _build_search_tab(self):
        search_frame = ttk.LabelFrame(self.tab_search, text="동·호별 방문 기록 조회", style="Card.TLabelframe", padding=12)
        search_frame.pack(fill="x", padx=8, pady=8)

        self.search_dong = tk.StringVar()
        self.search_ho = tk.StringVar()

        tk.Label(search_frame, text="동", bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
        ttk.Entry(search_frame, textvariable=self.search_dong, width=8).pack(side="left", padx=(0, 12))
        tk.Label(search_frame, text="호", bg="#f0f2f5", font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        ttk.Entry(search_frame, textvariable=self.search_ho, width=8).pack(side="left", padx=(0, 12))
        ttk.Button(search_frame, text="조회", command=self.search_visits).pack(side="left", padx=8)
        ttk.Button(search_frame, text="전체 보기", command=self.refresh_search).pack(side="left", padx=4)

        self.search_info = tk.Label(
            search_frame, text="", bg="#f0f2f5", fg="#555", font=("Segoe UI", 10),
        )
        self.search_info.pack(side="left", padx=16)

        list_frame = ttk.LabelFrame(self.tab_search, text="조회 결과", style="Card.TLabelframe", padding=8)
        list_frame.pack(fill="both", expand=True, padx=8, pady=8)

        cols = ("번호", "날짜", "시간", "동", "호", "입주민명", "방문목적", "처리내용", "후속조치")
        self.search_tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=14)
        widths = [50, 90, 60, 50, 50, 90, 90, 220, 120]
        for col, w in zip(cols, widths):
            self.search_tree.heading(col, text=col)
            self.search_tree.column(col, width=w, anchor="center" if col != "처리내용" else "w")

        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.search_tree.yview)
        self.search_tree.configure(yscrollcommand=scroll.set)
        self.search_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def open_excel(self):
        if not os.path.exists(EXCEL_FILE):
            ensure_excel()
        os.startfile(EXCEL_FILE)

    def refresh_work_list(self):
        for item in self.work_tree.get_children():
            self.work_tree.delete(item)
        for row in reversed(read_sheet("업무일지", WORK_HEADERS)):
            self.work_tree.insert("", "end", iid=row["번호"], values=(
                row["번호"], row["날짜"], row["시간"], row["구분"],
                row["업무내용"], row["담당자"], row["비고"],
            ))

    def refresh_visit_list(self):
        for item in self.visit_tree.get_children():
            self.visit_tree.delete(item)
        for row in reversed(read_sheet("동호방문기록", VISIT_HEADERS)):
            self.visit_tree.insert("", "end", iid=row["번호"], values=(
                row["번호"], row["날짜"], row["동"], row["호"],
                row["입주민명"], row["방문목적"], row["처리내용"], row["담당자"],
            ))

    def refresh_search(self, dong="", ho=""):
        for item in self.search_tree.get_children():
            self.search_tree.delete(item)
        rows = read_sheet("동호방문기록", VISIT_HEADERS)
        if dong:
            rows = [r for r in rows if r["동"] == dong]
        if ho:
            rows = [r for r in rows if r["호"] == ho]
        for row in reversed(rows):
            self.search_tree.insert("", "end", values=(
                row["번호"], row["날짜"], row["시간"], row["동"], row["호"],
                row["입주민명"], row["방문목적"], row["처리내용"], row["후속조치"],
            ))
        self.search_info.config(text=f"총 {len(rows)}건")

    def refresh_all(self):
        self.refresh_work_list()
        self.refresh_visit_list()
        self.refresh_search()

    def add_work(self):
        content = self.work_content.get().strip()
        if not content:
            messagebox.showwarning("입력 확인", "업무내용을 입력해 주세요.")
            return
        append_row("업무일지", WORK_HEADERS, [
            self.work_date.get().strip(),
            self.work_time.get().strip(),
            self.work_category.get(),
            content,
            self.work_staff.get().strip(),
            self.work_note.get().strip(),
        ])
        self.work_content.set("")
        self.work_note.set("")
        self.refresh_work_list()
        messagebox.showinfo("저장 완료", "업무일지가 엑셀 파일에 저장되었습니다.")

    def delete_work(self):
        selected = self.work_tree.selection()
        if not selected:
            messagebox.showwarning("선택 확인", "삭제할 항목을 선택해 주세요.")
            return
        row_no = int(selected[0]) + 1
        if messagebox.askyesno("삭제 확인", "선택한 업무 기록을 삭제할까요?"):
            delete_row("업무일지", row_no)
            self.refresh_all()

    def add_visit(self):
        dong = self.visit_dong.get().strip()
        ho = self.visit_ho.get().strip()
        content = self.visit_content.get().strip()
        if not dong or not ho:
            messagebox.showwarning("입력 확인", "동과 호를 입력해 주세요.")
            return
        if not content:
            messagebox.showwarning("입력 확인", "처리내용을 입력해 주세요.")
            return
        append_row("동호방문기록", VISIT_HEADERS, [
            self.visit_date.get().strip(),
            self.visit_time.get().strip(),
            dong,
            ho,
            self.visit_name.get().strip(),
            self.visit_phone.get().strip(),
            self.visit_purpose.get(),
            content,
            self.visit_staff.get().strip(),
            self.visit_followup.get().strip(),
            self.visit_note.get().strip(),
        ])
        self.visit_content.set("")
        self.visit_followup.set("")
        self.visit_note.set("")
        self.refresh_visit_list()
        self.refresh_search()
        messagebox.showinfo("저장 완료", f"{dong}동 {ho}호 방문 기록이 엑셀에 저장되었습니다.")

    def delete_visit(self):
        selected = self.visit_tree.selection()
        if not selected:
            messagebox.showwarning("선택 확인", "삭제할 항목을 선택해 주세요.")
            return
        row_no = int(selected[0]) + 1
        if messagebox.askyesno("삭제 확인", "선택한 방문 기록을 삭제할까요?"):
            delete_row("동호방문기록", row_no)
            self.refresh_all()

    def search_visits(self):
        dong = self.search_dong.get().strip()
        ho = self.search_ho.get().strip()
        if not dong and not ho:
            messagebox.showwarning("조회 확인", "동 또는 호를 입력해 주세요.")
            return
        self.refresh_search(dong=dong, ho=ho)


def main():
    root = tk.Tk()
    ApartmentLogApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
