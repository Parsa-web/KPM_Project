import os
import sys
import tempfile
import subprocess
import platform
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font as tkfont
import json
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Iterable, Sequence, Set

missing = []
try:
    import pyodbc
except Exception:
    missing.append("pyodbc")

try:
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except Exception:
    missing.append("reportlab")

_have_reshaper = False
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _have_reshaper = True
except Exception:
    _have_reshaper = False

CONFIG_PATH = Path(__file__).with_name('db_config.json')


@dataclass(frozen=True)
class PrintConfig:
    table_name: str
    window_title: str
    remove_columns: Set[str] = field(default_factory=set)
    column_labels: Dict[str, str] = field(default_factory=dict)


def _load_db_config():
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
                cfg.setdefault('host', 'localhost')
                cfg.setdefault('user', 'root')
                cfg.setdefault('password', '')
                cfg.setdefault('port', 1433)
                cfg.setdefault('database', 'car_management')
                if isinstance(cfg.get('port'), str):
                    try:
                        cfg['port'] = int(cfg['port']) if cfg['port'] else 1433
                    except Exception:
                        cfg['port'] = 1433
                return cfg
    except Exception:
        pass
    return {
        'host': 'localhost',
        'user': 'root',
        'password': '',
        'port': 1433,
        'database': 'car_management',
    }


DB_CONFIG = _load_db_config()
RUNTIME_DB_CONFIG = None

PAGE_WIDTH = 595
PAGE_HEIGHT = 842

MARGIN_LEFT = 18
MARGIN_RIGHT = 18
MARGIN_TOP = 18
MARGIN_BOTTOM = 18

DEFAULT_FONT_FAMILY = "Tahoma"
DEFAULT_FONT_SIZE = 10

GRID_COLOR = "#333333"

ASCII_DIGITS = "0123456789"
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"

DIGIT_WORDS = {
    "0": "صفر",
    "1": "یک",
    "2": "دو",
    "3": "سه",
    "4": "چهار",
    "5": "پنج",
    "6": "شش",
    "7": "هفت",
    "8": "هشت",
    "9": "نه",
}

DIGIT_NORMALIZATION = {p: a for p, a in zip(PERSIAN_DIGITS, ASCII_DIGITS)}
DIGIT_NORMALIZATION.update({a: b for a, b in zip(ARABIC_DIGITS, ASCII_DIGITS)})
for d in ASCII_DIGITS:
    DIGIT_NORMALIZATION.setdefault(d, d)


def reshape_text_if_possible(s):
    if not s:
        return ""
    s = str(s)
    if _have_reshaper:
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


def convert_numbers_to_words(text: str) -> str:
    if not text:
        return ""

    def repl(match: re.Match) -> str:
        chunk = match.group(0)
        words = []
        for ch in chunk:
            normalized = DIGIT_NORMALIZATION.get(ch, ch)
            if normalized in DIGIT_WORDS:
                words.append(DIGIT_WORDS[normalized])
            else:
                words.append(ch)
        return " ".join(words)

    return re.sub(r"[0-9\u06F0-\u06F9\u0660-\u0669]+", repl, text)


def send_pdf_to_printer(pdf_path):
    system = platform.system()
    try:
        if system == "Windows":
            try:
                os.startfile(pdf_path, "print")
                return True, "فرآیند چاپ آغاز شد (ویندوز)."
            except Exception as e:
                return False, f"خطا در ارسال به چاپگر ویندوز: {e}"
        else:
            for cmd in (["lp", pdf_path], ["lpr", pdf_path]):
                try:
                    subprocess.run(cmd, check=True)
                    return True, "فرآیند چاپ آغاز شد (lp/lpr)."
                except Exception:
                    continue
            return False, "دستور چاپ lp/lpr یافت نشد یا اجرای آن ناموفق بود."
    except Exception as ex:
        return False, f"خطا در چاپ: {ex}"


def fetch_table(table_name, db_config=None):
    cfg = db_config or RUNTIME_DB_CONFIG or _load_db_config()
    server = cfg.get('host', 'localhost')
    instance = cfg.get('instance', '')
    database = cfg.get('database', 'car_management')
    user = cfg.get('user', '')
    password = cfg.get('password', '')
    port = cfg.get('port', 1433)
    driver = cfg.get('driver', 'ODBC Driver 17 for SQL Server')
    try:
        server_str = f"{server}\\{instance}" if instance else f"{server},{port}"
        # ساخت connection string ساده و صحیح
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server_str};"
            f"DATABASE={database};"
            f"UID={user};"
            f"PWD={password};"
            "TrustServerCertificate=yes;"
            "Encrypt=no;"
        )
        # استفاده از timeout فقط در pyodbc.connect
        conn = pyodbc.connect(conn_str, timeout=60)
    except Exception as e:
        messagebox.showerror(
            "خطا در اتصال به دیتابیس",
            f"خطا در اتصال به دیتابیس:\n{e}\n\nاز مسیر فایل > تنظیمات دیتابیس، اطلاعات اتصال را بررسی کنید."
        )
        return [], []
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT * FROM {table_name}")
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description]
    except Exception as e:
        messagebox.showerror("خطا در خواندن جدول", f"خطا در خواندن جدول {table_name}:\n{e}")
        conn.close()
        return [], []
    conn.close()
    return cols, rows


def register_pdf_font(font_family):
    """ثبت فونت برای PDF با embed کردن فونت برای سازگاری در همه سیستم‌ها"""
    preferred_fonts = [
        "Tahoma.ttf",
        "IRANSans.ttf",
        "IRANSansWeb.ttf",
        "Vazirmatn-Regular.ttf",
        "DejaVuSans.ttf",
        "Arial.ttf",
        "arial.ttf",  # case-insensitive fallback
        "tahoma.ttf",
    ]
    cand = []
    sysname = platform.system()
    if sysname == "Windows":
        w = os.environ.get("WINDIR", "C:\\Windows")
        fonts_dir = os.path.join(w, "Fonts")
        for name in preferred_fonts:
            cand.append(os.path.join(fonts_dir, name))
    elif sysname == "Darwin":
        base_dirs = ["/Library/Fonts", "/System/Library/Fonts/Supplemental"]
        for directory in base_dirs:
            for name in preferred_fonts:
                cand.append(os.path.join(directory, name))
    else:
        base_dirs = [
            "/usr/share/fonts/truetype",
            "/usr/local/share/fonts",
            "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/truetype/freefont",
        ]
        for directory in base_dirs:
            for name in preferred_fonts:
                cand.append(os.path.join(directory, name))

    # تلاش برای ثبت فونت با embed کردن کامل
    for path in cand:
        if os.path.exists(path):
            try:
                font_name = f"PersianPDF_{os.path.splitext(os.path.basename(path))[0]}"
                # ثبت فونت با embed کردن کامل برای سازگاری در همه سیستم‌ها
                font_obj = TTFont(font_name, path)
                pdfmetrics.registerFont(font_obj)
                # بررسی اینکه فونت به درستی ثبت شده
                if pdfmetrics.getFont(font_name):
                    return font_name
            except Exception as e:
                # در صورت خطا، ادامه می‌دهیم
                continue
    
    # اگر هیچ فونتی پیدا نشد، از Helvetica استفاده می‌کنیم
    # اما سعی می‌کنیم یک فونت استاندارد را embed کنیم
    try:
        # تلاش برای استفاده از فونت استاندارد سیستم
        if sysname == "Windows":
            arial_path = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf")
            if os.path.exists(arial_path):
                font_obj = TTFont("PersianPDF_Arial", arial_path)
                pdfmetrics.registerFont(font_obj)
                return "PersianPDF_Arial"
    except Exception:
        pass
    
    return "Helvetica"


class PairRecordPrinter:
    def __init__(self, orig_cols, rows, font_family, font_size, config: PrintConfig):
        self.orig_cols = orig_cols or []
        self.rows = rows or []
        self.font_family = font_family
        self.font_size = font_size
        self.config = config

        self.display_indices = [
            i for i, c in enumerate(self.orig_cols) if c not in self.config.remove_columns
        ]
        self.display_col_labels = [
            self.config.column_labels.get(self.orig_cols[i], self.orig_cols[i]) for i in self.display_indices
        ]

        self.inner_w = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT
        self.inner_h = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM
        self.page_count = max(1, len(self.rows))
        self.row_height = 24.0

    def _build_pairs(self, row):
        pairs = []
        for idx, label in zip(self.display_indices, self.display_col_labels):
            try:
                value = "" if row is None else row[idx]
            except Exception:
                value = ""
            value = "" if value is None else str(value)
            pairs.append((convert_numbers_to_words(label), value))
        return pairs

    def update_metrics_from_tkfont(self, tk_font):
        linespace = tk_font.metrics("linespace")
        suggested = max(16.0, linespace * 1.25)
        pair_count = max(1, len(self.display_col_labels))
        self.row_height = max(18.0, min(self.inner_h / float(pair_count), suggested * 1.5))
        self.page_count = max(1, len(self.rows))

    def _render(self, target, page_index):
        if not self.rows:
            msg = reshape_text_if_possible("رکوردی یافت نشد")
            target("message", msg)
            return
        row_index = min(max(0, page_index), len(self.rows) - 1)
        pairs = self._build_pairs(self.rows[row_index])
        if not pairs:
            msg = reshape_text_if_possible("ستونی برای نمایش وجود ندارد")
            target("message", msg)
            return
        target("pairs", pairs)

    def draw_page_on_tk(self, canvas, page_index, tk_font):
        self.update_metrics_from_tkfont(tk_font)

        def painter(mode, payload):
            canvas.delete("all")
            canvas.create_rectangle(0, 0, PAGE_WIDTH + 40, PAGE_HEIGHT + 80, fill="#aaaaaa", outline="")
            left = 10
            top = 10
            right = left + PAGE_WIDTH
            bottom = top + PAGE_HEIGHT
            canvas.create_rectangle(left, top, right, bottom, fill="white", outline="#000000")
            if mode == "message":
                canvas.create_text((left + right) / 2, (top + bottom) / 2,
                                   text=payload, font=(self.font_family, 14))
                return

            pairs = payload
            total_pairs = len(pairs)
            row_h = self.row_height
            label_w = self.inner_w * 0.36
            ix = left + MARGIN_LEFT
            iy = top + MARGIN_TOP
            x_label_right = ix + self.inner_w
            x_label_left = x_label_right - label_w
            x_value_right = x_label_left

            total_height = min(self.inner_h, row_h * total_pairs)
            canvas.create_line(x_label_left, iy, x_label_left, iy + total_height, fill=GRID_COLOR)

            for idx, (label, value) in enumerate(pairs):
                y0 = iy + idx * row_h
                y1 = y0 + row_h
                canvas.create_line(ix, y1, ix + self.inner_w, y1, fill=GRID_COLOR)

                lbl = reshape_text_if_possible(label)
                canvas.create_text(
                    x_label_right - 6,
                    y0 + (y1 - y0) / 2,
                    anchor="e",
                    width=label_w - 12,
                    justify="right",
                    text=lbl,
                    font=(self.font_family, self.font_size, "bold"),
                )

                val = reshape_text_if_possible(value)
                canvas.create_text(
                    x_value_right - 6,
                    y0 + (y1 - y0) / 2,
                    anchor="e",
                    width=(self.inner_w - label_w) - 12,
                    justify="right",
                    text=val,
                    font=(self.font_family, self.font_size),
                )

        self._render(lambda mode, payload: painter(mode, payload), page_index)

    def draw_page_on_pdf(self, pdf_canvas, page_index, pdf_font_name):
        def painter(mode, payload):
            if mode == "message":
                pdf_canvas.setFont(pdf_font_name, 14)
                pdf_canvas.drawString(MARGIN_LEFT, PAGE_HEIGHT / 2, payload)
                return

            pairs = payload
            total_pairs = len(pairs)
            row_h = self.row_height
            label_w = self.inner_w * 0.36
            x_label_right = MARGIN_LEFT + self.inner_w
            x_label_left = x_label_right - label_w
            x_value_right = x_label_left
            top_y = PAGE_HEIGHT - MARGIN_TOP
            bottom_y = MARGIN_BOTTOM

            pdf_canvas.setStrokeColor(colors.HexColor(GRID_COLOR))
            used_height = min(self.inner_h, row_h * total_pairs)
            data_bottom = top_y - used_height
            pdf_canvas.line(x_label_left, data_bottom, x_label_left, top_y)
            
            # استفاده از اندازه فونت ثابت برای سازگاری در همه سیستم‌ها
            fixed_font_size = max(8, min(12, self.font_size))
            pdf_canvas.setFont(pdf_font_name, fixed_font_size)

            for idx, (label, value) in enumerate(pairs):
                y_top = top_y - idx * row_h
                y_bottom = y_top - row_h
                pdf_canvas.line(MARGIN_LEFT, y_bottom, MARGIN_LEFT + self.inner_w, y_bottom)

                # محاسبه دقیق موقعیت متن برای جلوگیری از بهم ریختگی
                text_y = y_bottom + (row_h / 2) - (fixed_font_size / 3)  # تنظیم دقیق موقعیت عمودی
                
                lbl = reshape_text_if_possible(label)
                # استفاده از drawRightString با positioning دقیق
                pdf_canvas.drawRightString(x_label_right - 6, text_y, lbl)

                val = reshape_text_if_possible(value)
                pdf_canvas.drawRightString(x_value_right - 6, text_y, val)

        self._render(lambda mode, payload: painter(mode, payload), page_index)


class PrintApp:
    def __init__(self, root, orig_cols, rows, config: PrintConfig):
        self.root = root
        self.orig_cols = orig_cols
        self.rows = rows
        self.config = config

        available = list(tkfont.families())
        if DEFAULT_FONT_FAMILY in available:
            self.font_family = DEFAULT_FONT_FAMILY
        else:
            self.font_family = "Helvetica"
        self.font_size = DEFAULT_FONT_SIZE

        self.tk_font = tkfont.Font(family=self.font_family, size=self.font_size)

        self.tp = PairRecordPrinter(self.orig_cols, self.rows, self.font_family, self.font_size, self.config)
        self.tp.update_metrics_from_tkfont(self.tk_font)

        self.pdf_font_name = register_pdf_font(self.font_family)

        self.current_page = 0

        try:
            self.root.configure(bg="#0f172a")
        except Exception:
            pass

        self.build_ui()
        self.redraw()

    def build_ui(self):
        ctrl = tk.Frame(self.root, bg="#1e293b")
        ctrl.pack(fill="x")
        sep_top = tk.Frame(ctrl, bg="#0f172a", height=1)
        sep_top.pack(fill="x", side="top")

        title_label = tk.Label(ctrl, text=self.config.window_title, bg="#1e293b",
                               fg="#e2e8f0", font=("Tahoma", 12, "bold"))
        title_label.pack(side="right", padx=10)

        tk.Label(ctrl, text="اندازه فونت:", bg="#1e293b", fg="#e2e8f0", font=("Tahoma", 10)).pack(side="left")
        self.font_var = tk.IntVar(value=self.font_size)
        spin = tk.Spinbox(ctrl, from_=6, to=16, textvariable=self.font_var, width=4,
                          command=self.on_font_change,
                          bg="#1f2937", fg="#e5e7eb", insertbackground="#60a5fa",
                          relief=tk.SUNKEN, bd=1, font=("Tahoma", 10))
        spin.pack(side="left", padx=(4, 8))
        spin.bind("<Return>", lambda e: self.on_font_change())

        def _hoverize(btn, normal_bg, hover_bg):
            try:
                btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
                btn.bind("<Leave>", lambda e: btn.config(bg=normal_bg))
            except Exception:
                pass

        prev_btn = tk.Button(ctrl, text="صفحه قبل", command=self.prev_page,
                             font=("Tahoma", 10, "bold"), bg="#475569", fg="#ffffff",
                             activebackground="#60a5fa", activeforeground="#ffffff", bd=2, padx=10, pady=4)
        prev_btn.pack(side="left", padx=4)
        _hoverize(prev_btn, "#475569", "#64748b")
        next_btn = tk.Button(ctrl, text="صفحه بعد", command=self.next_page,
                             font=("Tahoma", 10, "bold"), bg="#475569", fg="#ffffff",
                             activebackground="#60a5fa", activeforeground="#ffffff", bd=2, padx=10, pady=4)
        next_btn.pack(side="left", padx=4)
        _hoverize(next_btn, "#475569", "#64748b")

        self.page_label = tk.Label(ctrl, text="صفحه 1/1", bg="#1e293b", fg="#e2e8f0", font=("Tahoma", 10))
        self.page_label.pack(side="left", padx=8)

        save_btn = tk.Button(ctrl, text="PDF ذخیره به عنوان", command=self.save_pdf,
                             font=("Tahoma", 10, "bold"), bg="#3b82f6", fg="#ffffff",
                             activebackground="#60a5fa", activeforeground="#ffffff", bd=2, padx=10, pady=4)
        save_btn.pack(side="right", padx=4)
        _hoverize(save_btn, "#3b82f6", "#60a5fa")
        print_btn = tk.Button(ctrl, text="چاپ", command=self.print_all,
                              font=("Tahoma", 10, "bold"), bg="#0891b2", fg="#ffffff",
                              activebackground="#06b6d4", activeforeground="#ffffff", bd=2, padx=10, pady=4)
        print_btn.pack(side="right", padx=4)
        _hoverize(print_btn, "#0891b2", "#06b6d4")

        sep_bottom = tk.Frame(ctrl, bg="#0f172a", height=1)
        sep_bottom.pack(fill="x", side="bottom")

        frame = tk.Frame(self.root, bg="#0f172a")
        frame.pack(fill="both", expand=True, padx=6, pady=6)

        vbar = tk.Scrollbar(frame, orient="vertical")
        vbar.pack(side="right", fill="y")

        self.canvas = tk.Canvas(frame, width=PAGE_WIDTH + 40, height=PAGE_HEIGHT + 100, bg="#777777",
                                yscrollcommand=vbar.set, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        vbar.config(command=self.canvas.yview)
        self.canvas.config(scrollregion=(0, 0, PAGE_WIDTH + 40, PAGE_HEIGHT + 160))
        try:
            vbar.configure(troughcolor="#1e293b", bg="#3b82f6", activebackground="#60a5fa")
        except Exception:
            pass

        self.root.bind("<Prior>", lambda e: self.prev_page())
        self.root.bind("<Next>", lambda e: self.next_page())

    def on_font_change(self):
        try:
            val = int(self.font_var.get())
            if val <= 0:
                return
            self.font_size = val
            self.tk_font.configure(size=self.font_size)
            self.tp.font_size = self.font_size
            self.tp.font_family = self.font_family
            self.tp.update_metrics_from_tkfont(self.tk_font)
            self.redraw()
        except Exception:
            pass

    def redraw(self):
        self.tp.update_metrics_from_tkfont(self.tk_font)
        if self.current_page >= self.tp.page_count:
            self.current_page = max(0, self.tp.page_count - 1)
        self.tp.draw_page_on_tk(self.canvas, self.current_page, self.tk_font)
        self.page_label.config(text=f"صفحه {self.current_page+1}/{self.tp.page_count}")

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.redraw()

    def next_page(self):
        if self.current_page < self.tp.page_count - 1:
            self.current_page += 1
            self.redraw()

    def save_pdf(self):
        self.tp.update_metrics_from_tkfont(self.tk_font)
        fn = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("فایل PDF", "*.pdf")])
        if not fn:
            return
        try:
            c = rl_canvas.Canvas(fn, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
            for p in range(self.tp.page_count):
                self.tp.draw_page_on_pdf(c, p, self.pdf_font_name)
                c.showPage()
            c.save()
            messagebox.showinfo("ذخیره شد", f"فایل PDF با موفقیت ذخیره شد:\n{fn}")
        except Exception as e:
            messagebox.showerror("خطا در ذخیره PDF", f"خطا در ذخیره PDF:\n{e}")

    def print_all(self):
        self.tp.update_metrics_from_tkfont(self.tk_font)
        try:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            tmpname = tmp.name
            tmp.close()
            c = rl_canvas.Canvas(tmpname, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
            for p in range(self.tp.page_count):
                self.tp.draw_page_on_pdf(c, p, self.pdf_font_name)
                c.showPage()
            c.save()
            ok, msg = send_pdf_to_printer(tmpname)
            if ok:
                messagebox.showinfo("چاپ", msg)
            else:
                messagebox.showerror("خطا در چاپ", msg)
        except Exception as e:
            messagebox.showerror("خطا در چاپ", str(e))


def run_print_app(config: PrintConfig, db_config=None):
    if missing:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "ماژول‌های لازم موجود نیستند",
            "برای اجرای برنامه به بسته‌های زیر نیاز دارید:\n\n" + ", ".join(missing) +
            "\n\nنصب با pip:\n\npip install " + " ".join(missing) +
            (("\n\nبرای نمایش درست فارسی در PDF/Canvas (اختیاری):\n"
              "pip install arabic-reshaper python-bidi") if not _have_reshaper else "")
        )
        print("Missing:", missing)
        return

    try:
        global RUNTIME_DB_CONFIG
        if db_config is not None:
            cfg = dict(db_config)
            cfg.setdefault('database', 'car_management')
            if isinstance(cfg.get('port'), str):
                try:
                    cfg['port'] = int(cfg['port']) if cfg['port'] else 3306
                except Exception:
                    cfg['port'] = 3306
            RUNTIME_DB_CONFIG = cfg
        else:
            RUNTIME_DB_CONFIG = _load_db_config()

        orig_cols, rows = fetch_table(config.table_name, db_config=RUNTIME_DB_CONFIG)
        root = tk.Tk()
        root.title(config.window_title)
        root.configure(bg="#0f172a")
        root.option_add("*Font", "Tahoma 10")
        app = PrintApp(root, orig_cols, rows, config)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("خطا", f"خطا در اجرای برنامه: {str(e)}")


__all__ = [
    "PrintConfig",
    "run_print_app",
    "DEFAULT_FONT_FAMILY",
    "DEFAULT_FONT_SIZE",
]

