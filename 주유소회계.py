import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "주유소_데이터.json")

FUEL_TYPES = ["휘발유", "경유", "LPG", "고급휘발유"]
PAYMENT_TYPES = ["현금", "카드", "포인트"]
EXPENSE_CATEGORIES = ["인건비", "전기/수도", "유지보수", "재고매입", "세금", "기타"]


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"sales": [], "expenses": []}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fmt_money(value):
    return f"{int(value):,}원"


def fmt_date(iso_str):
    return datetime.fromisoformat(iso_str).strftime("%Y-%m-%d %H:%M")


class GasStationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("주유소 회계 프로그램")
        self.root.geometry("960x640")
        self.root.minsize(860, 580)
        self.root.configure(bg="#f0f2f5")

        self.data = load_data()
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
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), background="#f0f2f5")
        style.configure("Card.TLabelframe", font=("Segoe UI", 11, "bold"))
        style.configure("Stat.TLabel", font=("Segoe UI", 22, "bold"), background="#ffffff")
        style.configure("StatSub.TLabel", font=("Segoe UI", 10), foreground="#666", background="#ffffff")

    def _build_ui(self):
        header = tk.Frame(self.root, bg="#1e3a5f", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="⛽ 주유소 회계 프로그램",
            font=("Segoe UI", 16, "bold"), fg="#ffffff", bg="#1e3a5f",
        ).pack(side="left", padx=24, pady=14)

        self.date_label = tk.Label(
            header, text="", font=("Segoe UI", 10),
            fg="#a8c4e0", bg="#1e3a5f",
        )
        self.date_label.pack(side="right", padx=24)

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=16, pady=16)

        self.tab_dashboard = tk.Frame(notebook, bg="#f0f2f5")
        self.tab_sales = tk.Frame(notebook, bg="#f0f2f5")
        self.tab_expense = tk.Frame(notebook, bg="#f0f2f5")
        self.tab_history = tk.Frame(notebook, bg="#f0f2f5")

        notebook.add(self.tab_dashboard, text="  대시보드  ")
        notebook.add(self.tab_sales, text="  매출 등록  ")
        notebook.add(self.tab_expense, text="  지출 등록  ")
        notebook.add(self.tab_history, text="  거래 내역  ")

        self._build_dashboard()
        self._build_sales_tab()
        self._build_expense_tab()
        self._build_history_tab()

    def _card(self, parent, title):
        frame = ttk.LabelFrame(parent, text=f"  {title}  ", style="Card.TLabelframe", padding=16)
        return frame

    def _build_dashboard(self):
        top = tk.Frame(self.tab_dashboard, bg="#f0f2f5")
        top.pack(fill="x", pady=(0, 12))

        self.stat_cards = {}
        stats = [
            ("today_sales", "오늘 매출", "#1e3a5f"),
            ("today_expense", "오늘 지출", "#c0392b"),
            ("today_profit", "오늘 순이익", "#27ae60"),
            ("month_sales", "이번 달 매출", "#2980b9"),
        ]
        for key, label, color in stats:
            card = tk.Frame(top, bg="#ffffff", highlightbackground="#dde1e7", highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(card, text=label, font=("Segoe UI", 10), fg="#666", bg="#ffffff").pack(anchor="w", padx=16, pady=(14, 0))
            val = tk.Label(card, text="0원", font=("Segoe UI", 20, "bold"), fg=color, bg="#ffffff")
            val.pack(anchor="w", padx=16, pady=(4, 14))
            self.stat_cards[key] = val

        bottom = tk.Frame(self.tab_dashboard, bg="#f0f2f5")
        bottom.pack(fill="both", expand=True)

        fuel_frame = self._card(bottom, "유종별 오늘 매출")
        fuel_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.fuel_tree = ttk.Treeview(fuel_frame, columns=("qty", "amount"), show="headings", height=8)
        self.fuel_tree.heading("qty", text="판매량(L)")
        self.fuel_tree.heading("amount", text="매출액")
        self.fuel_tree.column("qty", width=120, anchor="e")
        self.fuel_tree.column("amount", width=140, anchor="e")
        self.fuel_tree.pack(fill="both", expand=True)

        recent_frame = self._card(bottom, "최근 거래")
        recent_frame.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.recent_tree = ttk.Treeview(
            recent_frame, columns=("datetime", "type", "desc", "amount"),
            show="headings", height=8,
        )
        for col, text, w in [
            ("datetime", "일시", 130), ("type", "구분", 60),
            ("desc", "내용", 140), ("amount", "금액", 110),
        ]:
            self.recent_tree.heading(col, text=text)
            self.recent_tree.column(col, width=w, anchor="center" if col == "type" else "w")
        self.recent_tree.pack(fill="both", expand=True)

    def _build_sales_tab(self):
        form = self._card(self.tab_sales, "주유 매출 등록")
        form.pack(fill="x", padx=8, pady=8)

        grid = tk.Frame(form, bg="#ffffff")
        grid.pack(fill="x")

        labels = ["유종", "수량(L)", "단가(원/L)", "결제수단", "비고"]
        self.sale_fuel = ttk.Combobox(grid, values=FUEL_TYPES, state="readonly", width=14)
        self.sale_fuel.set(FUEL_TYPES[0])
        self.sale_qty = tk.Entry(grid, width=16, font=("Segoe UI", 11))
        self.sale_price = tk.Entry(grid, width=16, font=("Segoe UI", 11))
        self.sale_price.insert(0, "1650")
        self.sale_payment = ttk.Combobox(grid, values=PAYMENT_TYPES, state="readonly", width=14)
        self.sale_payment.set(PAYMENT_TYPES[0])
        self.sale_note = tk.Entry(grid, width=30, font=("Segoe UI", 11))

        widgets = [self.sale_fuel, self.sale_qty, self.sale_price, self.sale_payment, self.sale_note]
        for i, (lbl, w) in enumerate(zip(labels, widgets)):
            tk.Label(grid, text=lbl, font=("Segoe UI", 10), bg="#ffffff").grid(row=0, column=i, padx=8, pady=4, sticky="w")
            w.grid(row=1, column=i, padx=8, pady=(0, 8), sticky="w")

        self.sale_total_label = tk.Label(
            form, text="예상 금액: 0원", font=("Segoe UI", 12, "bold"),
            fg="#1e3a5f", bg="#ffffff",
        )
        self.sale_total_label.pack(anchor="w", padx=8, pady=(0, 8))

        for entry in (self.sale_qty, self.sale_price):
            entry.bind("<KeyRelease>", self._update_sale_preview)

        btn_frame = tk.Frame(form, bg="#ffffff")
        btn_frame.pack(anchor="w", padx=8)
        tk.Button(
            btn_frame, text="매출 등록", font=("Segoe UI", 11, "bold"),
            bg="#1e3a5f", fg="#fff", relief="flat", padx=20, pady=8,
            command=self.register_sale,
        ).pack(side="left")

        list_frame = self._card(self.tab_sales, "오늘 매출 내역")
        list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.sales_tree = ttk.Treeview(
            list_frame,
            columns=("datetime", "fuel", "qty", "price", "payment", "amount", "note"),
            show="headings",
        )
        cols = [
            ("datetime", "일시", 130), ("fuel", "유종", 80), ("qty", "수량(L)", 80),
            ("price", "단가", 80), ("payment", "결제", 60), ("amount", "금액", 100), ("note", "비고", 120),
        ]
        for col, text, w in cols:
            self.sales_tree.heading(col, text=text)
            self.sales_tree.column(col, width=w, anchor="center")
        self.sales_tree.pack(fill="both", expand=True)

    def _build_expense_tab(self):
        form = self._card(self.tab_expense, "지출 등록")
        form.pack(fill="x", padx=8, pady=8)

        grid = tk.Frame(form, bg="#ffffff")
        grid.pack(fill="x")

        self.exp_category = ttk.Combobox(grid, values=EXPENSE_CATEGORIES, state="readonly", width=14)
        self.exp_category.set(EXPENSE_CATEGORIES[0])
        self.exp_amount = tk.Entry(grid, width=16, font=("Segoe UI", 11))
        self.exp_note = tk.Entry(grid, width=40, font=("Segoe UI", 11))

        for i, (lbl, w) in enumerate([
            ("분류", self.exp_category), ("금액(원)", self.exp_amount), ("내용", self.exp_note),
        ]):
            tk.Label(grid, text=lbl, font=("Segoe UI", 10), bg="#ffffff").grid(row=0, column=i, padx=8, sticky="w")
            w.grid(row=1, column=i, padx=8, pady=(0, 8), sticky="w")

        tk.Button(
            form, text="지출 등록", font=("Segoe UI", 11, "bold"),
            bg="#c0392b", fg="#fff", relief="flat", padx=20, pady=8,
            command=self.register_expense,
        ).pack(anchor="w", padx=8)

        list_frame = self._card(self.tab_expense, "오늘 지출 내역")
        list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.expense_tree = ttk.Treeview(
            list_frame, columns=("datetime", "category", "amount", "note"), show="headings",
        )
        for col, text, w in [
            ("datetime", "일시", 130), ("category", "분류", 100),
            ("amount", "금액", 120), ("note", "내용", 300),
        ]:
            self.expense_tree.heading(col, text=text)
            self.expense_tree.column(col, width=w, anchor="center" if col != "note" else "w")
        self.expense_tree.pack(fill="both", expand=True)

    def _build_history_tab(self):
        filter_frame = tk.Frame(self.tab_history, bg="#f0f2f5")
        filter_frame.pack(fill="x", padx=8, pady=8)

        tk.Label(filter_frame, text="조회 기간:", font=("Segoe UI", 10), bg="#f0f2f5").pack(side="left")
        self.filter_from = tk.Entry(filter_frame, width=12, font=("Segoe UI", 10))
        self.filter_from.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.filter_from.pack(side="left", padx=4)
        tk.Label(filter_frame, text="~", bg="#f0f2f5").pack(side="left")
        self.filter_to = tk.Entry(filter_frame, width=12, font=("Segoe UI", 10))
        self.filter_to.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.filter_to.pack(side="left", padx=4)

        self.filter_type = ttk.Combobox(
            filter_frame, values=["전체", "매출", "지출"], state="readonly", width=8,
        )
        self.filter_type.set("전체")
        self.filter_type.pack(side="left", padx=12)

        tk.Button(
            filter_frame, text="조회", font=("Segoe UI", 10),
            bg="#2980b9", fg="#fff", relief="flat", padx=14, pady=4,
            command=self.refresh_history,
        ).pack(side="left", padx=4)

        summary = tk.Frame(self.tab_history, bg="#f0f2f5")
        summary.pack(fill="x", padx=8)
        self.history_summary = tk.Label(
            summary, text="", font=("Segoe UI", 11, "bold"),
            fg="#1e3a5f", bg="#f0f2f5",
        )
        self.history_summary.pack(anchor="w", pady=(0, 8))

        list_frame = self._card(self.tab_history, "거래 내역")
        list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.history_tree = ttk.Treeview(
            list_frame, columns=("datetime", "type", "detail", "amount"), show="headings",
        )
        for col, text, w in [
            ("datetime", "일시", 140), ("type", "구분", 60),
            ("detail", "상세", 360), ("amount", "금액", 120),
        ]:
            self.history_tree.heading(col, text=text)
            self.history_tree.column(col, width=w, anchor="center" if col == "type" else "w")
        self.history_tree.pack(fill="both", expand=True, side="left")

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        tk.Button(
            self.tab_history, text="선택 항목 삭제", font=("Segoe UI", 10),
            bg="#7f8c8d", fg="#fff", relief="flat", padx=14, pady=6,
            command=self.delete_selected,
        ).pack(anchor="e", padx=8, pady=8)

    def _update_sale_preview(self, _event=None):
        try:
            qty = float(self.sale_qty.get())
            price = float(self.sale_price.get())
            self.sale_total_label.config(text=f"예상 금액: {fmt_money(qty * price)}")
        except ValueError:
            self.sale_total_label.config(text="예상 금액: 0원")

    def _today_records(self, records):
        today = datetime.now().date()
        return [r for r in records if datetime.fromisoformat(r["datetime"]).date() == today]

    def _month_records(self, records):
        now = datetime.now()
        return [
            r for r in records
            if datetime.fromisoformat(r["datetime"]).year == now.year
            and datetime.fromisoformat(r["datetime"]).month == now.month
        ]

    def register_sale(self):
        try:
            qty = float(self.sale_qty.get())
            price = float(self.sale_price.get())
            if qty <= 0 or price <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("입력 오류", "수량과 단가를 올바르게 입력해 주세요.")
            return

        record = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "datetime": datetime.now().isoformat(timespec="seconds"),
            "fuel": self.sale_fuel.get(),
            "qty": qty,
            "price": price,
            "payment": self.sale_payment.get(),
            "amount": round(qty * price),
            "note": self.sale_note.get().strip(),
        }
        self.data["sales"].append(record)
        save_data(self.data)

        self.sale_qty.delete(0, tk.END)
        self.sale_note.delete(0, tk.END)
        self._update_sale_preview()
        messagebox.showinfo("완료", f"매출 {fmt_money(record['amount'])} 등록되었습니다.")
        self.refresh_all()

    def register_expense(self):
        try:
            amount = int(self.exp_amount.get().replace(",", ""))
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("입력 오류", "금액을 올바르게 입력해 주세요.")
            return

        record = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "datetime": datetime.now().isoformat(timespec="seconds"),
            "category": self.exp_category.get(),
            "amount": amount,
            "note": self.exp_note.get().strip(),
        }
        self.data["expenses"].append(record)
        save_data(self.data)

        self.exp_amount.delete(0, tk.END)
        self.exp_note.delete(0, tk.END)
        messagebox.showinfo("완료", f"지출 {fmt_money(amount)} 등록되었습니다.")
        self.refresh_all()

    def refresh_all(self):
        self.date_label.config(text=datetime.now().strftime("%Y년 %m월 %d일 %A"))
        self.refresh_dashboard()
        self.refresh_sales_list()
        self.refresh_expense_list()
        self.refresh_history()

    def refresh_dashboard(self):
        today_sales = self._today_records(self.data["sales"])
        today_expenses = self._today_records(self.data["expenses"])
        month_sales = self._month_records(self.data["sales"])

        sales_sum = sum(r["amount"] for r in today_sales)
        expense_sum = sum(r["amount"] for r in today_expenses)
        month_sum = sum(r["amount"] for r in month_sales)

        self.stat_cards["today_sales"].config(text=fmt_money(sales_sum))
        self.stat_cards["today_expense"].config(text=fmt_money(expense_sum))
        self.stat_cards["today_profit"].config(text=fmt_money(sales_sum - expense_sum))
        self.stat_cards["month_sales"].config(text=fmt_money(month_sum))

        for item in self.fuel_tree.get_children():
            self.fuel_tree.delete(item)

        fuel_summary = {}
        for r in today_sales:
            f = r["fuel"]
            if f not in fuel_summary:
                fuel_summary[f] = {"qty": 0, "amount": 0}
            fuel_summary[f]["qty"] += r["qty"]
            fuel_summary[f]["amount"] += r["amount"]

        for fuel in FUEL_TYPES:
            if fuel in fuel_summary:
                s = fuel_summary[fuel]
                self.fuel_tree.insert("", "end", values=(fuel, f"{s['qty']:,.1f}", fmt_money(s["amount"])))

        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)

        all_records = []
        for r in self.data["sales"]:
            all_records.append((r["datetime"], "매출", f"{r['fuel']} {r['qty']}L", r["amount"], r["id"], "sales"))
        for r in self.data["expenses"]:
            all_records.append((r["datetime"], "지출", f"{r['category']} {r['note']}", r["amount"], r["id"], "expenses"))

        all_records.sort(key=lambda x: x[0], reverse=True)
        for dt, typ, desc, amt, _, _ in all_records[:10]:
            sign = "+" if typ == "매출" else "-"
            self.recent_tree.insert("", "end", values=(fmt_date(dt), typ, desc, f"{sign}{fmt_money(amt)}"))

    def refresh_sales_list(self):
        for item in self.sales_tree.get_children():
            self.sales_tree.delete(item)
        for r in reversed(self._today_records(self.data["sales"])):
            self.sales_tree.insert("", "end", values=(
                fmt_date(r["datetime"]), r["fuel"], f"{r['qty']:,.1f}",
                fmt_money(r["price"]), r["payment"], fmt_money(r["amount"]), r["note"],
            ))

    def refresh_expense_list(self):
        for item in self.expense_tree.get_children():
            self.expense_tree.delete(item)
        for r in reversed(self._today_records(self.data["expenses"])):
            self.expense_tree.insert("", "end", values=(
                fmt_date(r["datetime"]), r["category"], fmt_money(r["amount"]), r["note"],
            ))

    def refresh_history(self):
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        try:
            date_from = datetime.strptime(self.filter_from.get(), "%Y-%m-%d").date()
            date_to = datetime.strptime(self.filter_to.get(), "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror("입력 오류", "날짜 형식: YYYY-MM-DD")
            return

        filter_type = self.filter_type.get()
        records = []

        if filter_type in ("전체", "매출"):
            for r in self.data["sales"]:
                d = datetime.fromisoformat(r["datetime"]).date()
                if date_from <= d <= date_to:
                    detail = f"{r['fuel']} {r['qty']}L × {fmt_money(r['price'])} ({r['payment']})"
                    if r["note"]:
                        detail += f" - {r['note']}"
                    records.append((r["datetime"], "매출", detail, r["amount"], r["id"], "sales"))

        if filter_type in ("전체", "지출"):
            for r in self.data["expenses"]:
                d = datetime.fromisoformat(r["datetime"]).date()
                if date_from <= d <= date_to:
                    detail = f"{r['category']}"
                    if r["note"]:
                        detail += f" - {r['note']}"
                    records.append((r["datetime"], "지출", detail, r["amount"], r["id"], "expenses"))

        records.sort(key=lambda x: x[0], reverse=True)

        total_sales = sum(r[3] for r in records if r[1] == "매출")
        total_expense = sum(r[3] for r in records if r[1] == "지출")
        self.history_summary.config(
            text=f"매출 {fmt_money(total_sales)}  |  지출 {fmt_money(total_expense)}  |  "
                 f"순이익 {fmt_money(total_sales - total_expense)}  ({len(records)}건)"
        )

        for dt, typ, detail, amt, rid, src in records:
            sign = "+" if typ == "매출" else "-"
            self.history_tree.insert("", "end", values=(
                fmt_date(dt), typ, detail, f"{sign}{fmt_money(amt)}",
            ), tags=(f"{src}:{rid}",))

    def delete_selected(self):
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showwarning("알림", "삭제할 항목을 선택해 주세요.")
            return
        if not messagebox.askyesno("확인", f"선택한 {len(selected)}건을 삭제하시겠습니까?"):
            return

        for item in selected:
            tag = self.history_tree.item(item, "tags")[0]
            src, rid = tag.split(":")
            self.data[src] = [r for r in self.data[src] if r["id"] != rid]

        save_data(self.data)
        messagebox.showinfo("완료", "삭제되었습니다.")
        self.refresh_all()


def main():
    root = tk.Tk()
    GasStationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
