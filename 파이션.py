import tkinter as tk


class Calculator:
    def __init__(self, root):
        self.root = root
        self.root.title("계산기")
        self.root.resizable(False, False)
        self.root.configure(bg="#1a1a2e")

        self.current = "0"
        self.previous = ""
        self.operator = None
        self.reset_next = False

        self._build_ui()
        self._bind_keys()

    def _build_ui(self):
        display_frame = tk.Frame(self.root, bg="#12121a", padx=12, pady=12)
        display_frame.pack(fill="x", padx=16, pady=(16, 8))

        self.expression_var = tk.StringVar(value="")
        self.result_var = tk.StringVar(value="0")

        tk.Label(
            display_frame,
            textvariable=self.expression_var,
            anchor="e",
            bg="#12121a",
            fg="#666666",
            font=("Segoe UI", 12),
        ).pack(fill="x")

        tk.Label(
            display_frame,
            textvariable=self.result_var,
            anchor="e",
            bg="#12121a",
            fg="#ffffff",
            font=("Segoe UI", 32),
        ).pack(fill="x")

        btn_frame = tk.Frame(self.root, bg="#1a1a2e")
        btn_frame.pack(padx=16, pady=(0, 16))

        layout = [
            [("AC", "func", self.clear), ("±", "func", self.toggle_sign), ("%", "func", self.percent), ("÷", "op", lambda: self.set_operator("/"))],
            [("7", "num", lambda: self.input_digit("7")), ("8", "num", lambda: self.input_digit("8")), ("9", "num", lambda: self.input_digit("9")), ("×", "op", lambda: self.set_operator("*"))],
            [("4", "num", lambda: self.input_digit("4")), ("5", "num", lambda: self.input_digit("5")), ("6", "num", lambda: self.input_digit("6")), ("−", "op", lambda: self.set_operator("-"))],
            [("1", "num", lambda: self.input_digit("1")), ("2", "num", lambda: self.input_digit("2")), ("3", "num", lambda: self.input_digit("3")), ("+", "op", lambda: self.set_operator("+"))],
            [("0", "num", lambda: self.input_digit("0"), 2), (".", "num", self.input_decimal), ("=", "eq", self.calculate, 1, 2)],
        ]

        colors = {
            "num": ("#2a2a3d", "#ffffff"),
            "op": ("#e94560", "#ffffff"),
            "func": ("#3a3a52", "#aaaaaa"),
            "eq": ("#0f3460", "#ffffff"),
        }

        for row, items in enumerate(layout):
            col = 0
            for item in items:
                text, kind, cmd = item[:3]
                colspan = item[3] if len(item) > 3 else 1
                rowspan = item[4] if len(item) > 4 else 1
                bg, fg = colors[kind]

                btn = tk.Button(
                    btn_frame,
                    text=text,
                    command=cmd,
                    bg=bg,
                    fg=fg,
                    activebackground=bg,
                    activeforeground=fg,
                    font=("Segoe UI", 16),
                    relief="flat",
                    width=5 * colspan,
                    height=2 * rowspan,
                )
                btn.grid(row=row, column=col, columnspan=colspan, rowspan=rowspan, padx=4, pady=4, sticky="nsew")
                col += colspan

        for i in range(4):
            btn_frame.columnconfigure(i, weight=1)

    def _bind_keys(self):
        for digit in "0123456789":
            self.root.bind(digit, lambda e, d=digit: self.input_digit(d))
        self.root.bind(".", lambda e: self.input_decimal())
        self.root.bind("+", lambda e: self.set_operator("+"))
        self.root.bind("-", lambda e: self.set_operator("-"))
        self.root.bind("*", lambda e: self.set_operator("*"))
        self.root.bind("/", lambda e: self.set_operator("/"))
        self.root.bind("<Return>", lambda e: self.calculate())
        self.root.bind("=", lambda e: self.calculate())
        self.root.bind("<Escape>", lambda e: self.clear())
        self.root.bind("<BackSpace>", lambda e: self.backspace())

    def _format(self, value):
        if value in ("", "-"):
            return value or "0"
        try:
            num = float(value)
        except ValueError:
            return "0"
        if "." in value and value.endswith("."):
            sign = "-" if num < 0 else ""
            int_part = str(abs(int(num)))
            return f"{sign}{int(int_part):,}."
        if float(value).is_integer() and "." not in value:
            return f"{int(float(value)):,}"
        return f"{num:,.10g}"

    def _update_display(self):
        self.result_var.set(self._format(self.current))
        if self.previous and self.operator:
            symbols = {"+": "+", "-": "−", "*": "×", "/": "÷"}
            self.expression_var.set(f"{self._format(self.previous)} {symbols[self.operator]}")
        else:
            self.expression_var.set("")

    def input_digit(self, digit):
        if self.reset_next:
            self.current = digit
            self.reset_next = False
        else:
            self.current = digit if self.current == "0" else self.current + digit
        self._update_display()

    def input_decimal(self):
        if self.reset_next:
            self.current = "0."
            self.reset_next = False
        elif "." not in self.current:
            self.current += "."
        self._update_display()

    def clear(self):
        self.current = "0"
        self.previous = ""
        self.operator = None
        self.reset_next = False
        self._update_display()

    def backspace(self):
        if self.reset_next:
            return
        self.current = self.current[:-1] if len(self.current) > 1 else "0"
        self._update_display()

    def toggle_sign(self):
        if self.current == "0":
            return
        if self.current.startswith("-"):
            self.current = self.current[1:]
        else:
            self.current = "-" + self.current
        self._update_display()

    def percent(self):
        self.current = str(float(self.current) / 100)
        self._update_display()

    def set_operator(self, op):
        if self.operator and not self.reset_next:
            self.calculate()
        self.previous = self.current
        self.operator = op
        self.reset_next = True
        self._update_display()

    def calculate(self):
        if not self.operator or self.previous == "":
            return

        prev = float(self.previous)
        curr = float(self.current)
        symbols = {"+": "+", "-": "−", "*": "×", "/": "÷"}

        if self.operator == "/" and curr == 0:
            self.result_var.set("오류")
            self.expression_var.set("0으로 나눌 수 없습니다")
            self.current = "0"
            self.previous = ""
            self.operator = None
            self.reset_next = True
            return

        result = {
            "+": prev + curr,
            "-": prev - curr,
            "*": prev * curr,
            "/": prev / curr,
        }[self.operator]

        self.expression_var.set(
            f"{self._format(self.previous)} {symbols[self.operator]} {self._format(self.current)} ="
        )
        self.current = str(float(f"{result:.12g}"))
        self.previous = ""
        self.operator = None
        self.reset_next = True
        self.result_var.set(self._format(self.current))


def main():
    root = tk.Tk()
    Calculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
