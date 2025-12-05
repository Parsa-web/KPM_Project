import os
import sys
import math
import tempfile
import subprocess
import platform
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font as tkfont
import json
from pathlib import Path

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

TABLENAME = "Machines"
CODE_COLUMN = "Ma_Code"

PAGE_WIDTH = 595
PAGE_HEIGHT = 842

MARGIN_LEFT = 18
MARGIN_RIGHT = 18
MARGIN_TOP = 18
MARGIN_BOTTOM = 18

DEFAULT_FONT_FAMILY = "Arial"
DEFAULT_FONT_SIZE = 8

GRID_COLOR = "#333333"
HEADER_BG = "#e6e6e6"

REMOVE_COLUMNS = {"Ma_RS1", "Ma_RS2", "Ma_RS3", "Ma_RN1", "Ma_RN2", "Ma_RN3"}

COLUMN_LABELS_PERSIAN = {
    "Ma_Code": "کد",
    "Ma_Name": "نام",
    "Ma_Usage": "کاربری",
    "Ma_Brand": "برند",
    "Ma_Model": "مدل",
    "Ma_Origin": "کشور سازنده",
    "Ma_WGP": "گروه کاری",
    "Ma_MYear": "سال ساخت",
    "Ma_DepFact": "ضریب استهلاک",
    "Ma_IPlace": "محل نصب",
    "Ma_IDate": "تاریخ نصب",
    "Ma_PKwH": "کیلووات مصرفی در حال کار",
    "Ma_PKwL": "کیلووات مصرفی در حالت توقف",
    "Ma_WM3H": "آب مصرفی در حالت کار",
    "Ma_WM3L": "آب مصرفی در حالت توقف",
    "Ma_GM3H": "گاز مصرفی در حالت کار",
    "Ma_GM3L": "گاز مصرفی در حالت توقف",
    "Ma_DocsPath": "مسیر نگهداری مستندات",
    "Ma_WkHour": "ساعت کارکرد",
    "Ma_WkCount": "کنتور کارکرد",
    "Ma_WkTag1": "شناسه یک",
    "Ma_WkTag2": "شناسه دو",
    "Ma_Note": "توضیحات",
}

def reshape_text_if_possible(s):
    if s is None:
        return ""
    s = str(s)
    if _have_reshaper:
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s

def send_pdf_to_printer(pdf_path):
    system = platform.system()
    try:
        if system == "Windows":
            try:
                os.startfile(pdf_path, "print")
                return True, "فرایند چاپ آغاز شد (ویندوز)."
            except Exception as e:
                return False, f"خطا در ارسال به چاپگر ویندوز: {e}"
        else:
            for cmd in (["lp", pdf_path], ["lpr", pdf_path]):
                try:
                    subprocess.run(cmd, check=True)
                    return True, "فرایند چاپ آغاز شد (lp/lpr)."
                except Exception:
                    continue
            return False, "دستور چاپ lp/lpr یافت نشد یا اجرای آن ناموفق بود."
    except Exception as ex:
        return False, f"خطا در چاپ: {ex}"

def register_pdf_font(font_family):
    """ثبت فونت برای PDF با embed کردن فونت برای سازگاری در همه سیستم‌ها"""
    preferred_fonts = [
        "Tahoma.ttf",
        "tahoma.ttf",
        "Arial.ttf",
        "arial.ttf",
        "DejaVuSans.ttf",
        "dejavusans.ttf",
        "IRANSans.ttf",
        "IRANSansWeb.ttf",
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
            "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/truetype/freefont",
            "/usr/share/fonts/truetype/msttcorefonts",
            "/usr/share/fonts/truetype",
            "/usr/local/share/fonts",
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
            except Exception:
                continue
    
    # اگر هیچ فونتی پیدا نشد، از Helvetica استفاده می‌کنیم
    try:
        if sysname == "Windows":
            arial_path = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf")
            if os.path.exists(arial_path):
                font_obj = TTFont("PersianPDF_Arial", arial_path)
                pdfmetrics.registerFont(font_obj)
                return "PersianPDF_Arial"
    except Exception:
        pass
    
    return "Helvetica"

def fetch_record_by_code(code, db_config=None):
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
        messagebox.showerror("خطا در اتصال به دیتابیس", f"خطا در اتصال:\n{e}")
        return None, None
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT TOP 1 * FROM {TABLENAME} WHERE {CODE_COLUMN} = ?", (code,))
        row = cur.fetchone()
        cols = [c[0] for c in cur.description] if cur.description else []
    except Exception as e:
        messagebox.showerror("خطا در دریافت رکورد", f"خطا:\n{e}")
        conn.close()
        return None, None
    conn.close()
    return cols, row

class SingleRecordPrinter:
    def __init__(self, cols, row, font_family, font_size):
        self.orig_cols = cols or []
        self.row = row or []
        self.font_family = font_family
        self.font_size = font_size

        # filter columns and build pairs
        self.display_pairs = []
        for i, c in enumerate(self.orig_cols):
            if c in REMOVE_COLUMNS:
                continue
            label = COLUMN_LABELS_PERSIAN.get(c, c)
            try:
                value = "" if self.row is None else ("" if self.row[i] is None else str(self.row[i]))
            except Exception:
                value = ""
            self.display_pairs.append((c, label, value))

        self.inner_w = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT
        self.inner_h = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

    def draw_on_tk(self, canvas, tk_font):
        canvas.delete("all")
        # background + page rectangle
        canvas.create_rectangle(0, 0, PAGE_WIDTH + 40, PAGE_HEIGHT + 80, fill="#aaaaaa", outline="")
        left = 10
        top = 10
        right = left + PAGE_WIDTH
        bottom = top + PAGE_HEIGHT
        canvas.create_rectangle(left, top, right, bottom, fill="white", outline="#000000")

        ix = left + MARGIN_LEFT
        iy = top + MARGIN_TOP

        # layout: label at right, value at left of label
        label_w = self.inner_w * 0.38
        value_w = self.inner_w - label_w
        # coordinates
        x_label_right = ix + self.inner_w
        x_label_left = x_label_right - label_w
        x_value_left = ix
        x_value_right = x_label_left  # values end at separator

        n = len(self.display_pairs)
        if n == 0:
            canvas.create_text((left+right)/2, (top+bottom)/2,
                               text=reshape_text_if_possible("رکوردی یافت نشد"), font=(self.font_family, 12))
            return

        # row height float so table fills available vertical space
        row_h = max(14.0, self.inner_h / float(n))

        # compute last row bottom to limit vertical separator length
        last_row_bottom = iy + (n - 1) * row_h + (row_h if n > 0 else 0)
        # draw vertical separator (between value and label) spanning only used rows
        sep_x = x_label_left
        sep_y0 = iy
        sep_y1 = last_row_bottom
        canvas.create_line(sep_x, sep_y0, sep_x, sep_y1, fill=GRID_COLOR)

        # draw rows
        for idx, (orig_name, label, value) in enumerate(self.display_pairs):
            y0 = iy + idx * row_h
            # for last row snap to bottom (avoid tiny leftover)
            if idx == n - 1:
                y1 = top + PAGE_HEIGHT - MARGIN_BOTTOM
            else:
                y1 = y0 + row_h
            # horizontal separator only across inner content (ix .. ix+inner_w)
            canvas.create_line(ix, y1, ix + self.inner_w, y1, fill=GRID_COLOR)

            # label: RIGHT-aligned at x_label_right - 6
            label_text = reshape_text_if_possible(label)
            canvas.create_text(x_label_right - 6, y0 + (y1 - y0) / 2, anchor="e",
                               text=label_text, font=(self.font_family, self.font_size, "bold"))

            # value: RIGHT-aligned too (near separator)
            value_text = reshape_text_if_possible(value)
            canvas.create_text(x_value_right - 6, y0 + (y1 - y0) / 2, anchor="e",
                               text=value_text, font=(self.font_family, self.font_size))

    def draw_on_pdf(self, pdf_canvas, pdf_font_name):
        ix = MARGIN_LEFT
        label_w = self.inner_w * 0.38
        value_w = self.inner_w - label_w

        # coordinates: label at right, value left, separator at ix + value_w
        x_label_right = ix + self.inner_w
        x_label_left = x_label_right - label_w
        x_value_right = x_label_left
        x_value_left = ix

        n = len(self.display_pairs)
        if n == 0:
            pdf_canvas.setFont(pdf_font_name, 12)
            pdf_canvas.drawString(ix, PAGE_HEIGHT/2, reshape_text_if_possible("رکوردی یافت نشد"))
            return

        row_h = max(14.0, self.inner_h / float(n))

        pdf_canvas.setStrokeColor(colors.HexColor(GRID_COLOR))
        
        # استفاده از اندازه فونت ثابت برای سازگاری در همه سیستم‌ها
        fixed_font_size = max(8, min(12, self.font_size))
        pdf_canvas.setFont(pdf_font_name, fixed_font_size)

        # compute vertical span for separator
        top_y = PAGE_HEIGHT - MARGIN_TOP
        last_row_bottom = top_y - (n * row_h)
        if last_row_bottom < MARGIN_BOTTOM:
            last_row_bottom = MARGIN_BOTTOM

        sep_x = x_label_left
        # draw vertical separator between value and label (from top of first row to bottom of last)
        # PDF coords: y increases upward; top_y is top of first row
        pdf_canvas.line(sep_x, last_row_bottom, sep_x, top_y - row_h*0 + 0)

        for idx, (orig_name, label, value) in enumerate(self.display_pairs):
            # compute y_top and y_bottom for this row
            y_top = PAGE_HEIGHT - MARGIN_TOP - idx * row_h
            if idx == n - 1:
                y_bottom = MARGIN_BOTTOM
            else:
                y_bottom = y_top - row_h

            # horizontal line across inner content
            pdf_canvas.line(ix, y_bottom, ix + self.inner_w, y_bottom)

            # محاسبه دقیق موقعیت متن برای جلوگیری از بهم ریختگی
            text_y = y_bottom + (row_h / 2) - (fixed_font_size / 3)  # تنظیم دقیق موقعیت عمودی

            # label: drawRightString at x_label_right - 6
            pdf_label = reshape_text_if_possible(label)
            pdf_canvas.drawRightString(x_label_right - 6, text_y, pdf_label)

            # value: right-aligned near separator (x_value_right - 6)
            pdf_value = reshape_text_if_possible(value)
            pdf_canvas.drawRightString(x_value_right - 6, text_y, pdf_value)

class App:
    def __init__(self, root):
        self.root = root
        # Configure root window colors
        self.root.configure(bg="#0f172a")
        
        available = list(tkfont.families())
        self.font_family = DEFAULT_FONT_FAMILY if DEFAULT_FONT_FAMILY in available else "Helvetica"
        self.font_size = DEFAULT_FONT_SIZE
        self.tk_font = tkfont.Font(family=self.font_family, size=self.font_size)
        self.pdf_font_name = register_pdf_font(self.font_family)

        self._current_canvas_scale = 1.0
        self.current_printer = None

        self.build_ui()
        self._set_initial_geometry()

    def _set_initial_geometry(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        taskbar_margin = 80
        max_h = max(420, int(sh * 0.74))
        win_h = min(max_h, sh - taskbar_margin)
        win_w = min(int(sw * 0.78), 1100)
        x = max(0, (sw - win_w) // 2)
        y = max(0, (sh - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

    def build_ui(self):
        # Top control frame with dark background
        topctrl = tk.Frame(self.root, bg="#1e293b", height=60)
        topctrl.pack(fill="x")
        topctrl.pack_propagate(False)
        # subtle top/bottom separators
        sep_top = tk.Frame(topctrl, bg="#0f172a", height=1)
        sep_top.pack(fill="x", side="top")

        # Product code section
        code_frame = tk.Frame(topctrl, bg="#1e293b")
        code_frame.pack(side="right", padx=10, pady=10)

        code_label = tk.Label(code_frame, text="کد محصول:", font=("Tahoma", 10), 
                             bg="#1e293b", fg="#e2e8f0")
        code_label.pack(side="right", padx=(0, 8))

        # Label to display the product code
        self.code_label = tk.Label(code_frame, text="", font=("Tahoma", 10, "bold"),
                                   bg="#1e293b", fg="#3b82f6")
        self.code_label.pack(side="right", padx=(4, 8))

        # Buttons section
        button_frame = tk.Frame(topctrl, bg="#1e293b")
        button_frame.pack(side="left", padx=10, pady=10)

        # Save PDF button
        def _hoverize(btn, normal_bg, hover_bg):
            try:
                btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
                btn.bind("<Leave>", lambda e: btn.config(bg=normal_bg))
            except Exception:
                pass

        save_btn = tk.Button(button_frame, text="PDF ذخیره به عنوان", command=self.on_save_pdf,
                             font=("Tahoma", 10, "bold"), bg="#059669", fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=10, pady=4,
                             activebackground="#10b981", activeforeground="#ffffff")
        save_btn.pack(side="left", padx=(0, 6))
        _hoverize(save_btn, "#059669", "#10b981")

        # Print button
        print_btn = tk.Button(button_frame, text="چاپ", command=self.on_print,
                              font=("Tahoma", 10, "bold"), bg="#0891b2", fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=10, pady=4,
                              activebackground="#06b6d4", activeforeground="#ffffff")
        print_btn.pack(side="left", padx=(0, 6))
        _hoverize(print_btn, "#0891b2", "#06b6d4")

        sep_bottom = tk.Frame(topctrl, bg="#0f172a", height=1)
        sep_bottom.pack(fill="x", side="bottom")

        # Main content frame
        frame = tk.Frame(self.root, bg="#0f172a")
        frame.pack(fill="both", expand=True, padx=6, pady=6)

        # scrollbars with custom colors
        self.vbar = tk.Scrollbar(frame, orient="vertical", 
                                 bg="#3b82f6", activebackground="#60a5fa",
                                 troughcolor="#1e293b")
        self.vbar.pack(side="right", fill="y")
        self.hbar = tk.Scrollbar(frame, orient="horizontal",
                                 bg="#3b82f6", activebackground="#60a5fa",
                                 troughcolor="#1e293b")
        self.hbar.pack(side="bottom", fill="x")

        # Canvas for print preview (keep white background for paper simulation)
        self.canvas = tk.Canvas(frame, bg="#777777",
                                xscrollcommand=self.hbar.set,
                                yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.vbar.config(command=self.canvas.yview)
        self.hbar.config(command=self.canvas.xview)

    def fit_or_scroll_preview(self):
        self.canvas.update_idletasks()

        content_width = PAGE_WIDTH + 20
        content_height = PAGE_HEIGHT + 20

        view_w = max(1, self.canvas.winfo_width())
        view_h = max(1, self.canvas.winfo_height())

        scale_x = view_w / float(content_width)
        scale_y = view_h / float(content_height)
        safety_max = 0.86  # کمی کمتر تا از پنهان شدن پشت تسک‌بار جلوگیری شود
        target_scale = min(scale_x, scale_y, safety_max)
        if target_scale <= 0:
            target_scale = 1.0
        scale_factor = target_scale / getattr(self, "_current_canvas_scale", 1.0)
        if abs(scale_factor - 1.0) > 1e-6:
            self.canvas.scale("all", 0, 0, scale_factor, scale_factor)
            self._current_canvas_scale = target_scale

        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.config(scrollregion=bbox)
        else:
            self.canvas.config(scrollregion=(0, 0, content_width, content_height))

    def on_show(self, code=None):
        if code is None:
            code = self.code_label.cget("text").strip()
        if not code:
            messagebox.showinfo("ورود لازم است", "لطفاً کد محصول را وارد کنید.")
            return
        cols, row = fetch_record_by_code(code, db_config=RUNTIME_DB_CONFIG)
        if not cols or row is None:
            messagebox.showinfo("نتیجه", "رکوردی با این کد یافت نشد.")
            self.canvas.delete("all")
            self._current_canvas_scale = 1.0
            return

        self.current_printer = SingleRecordPrinter(cols, row, self.font_family, self.font_size)
        self.canvas.delete("all")
        self._current_canvas_scale = 1.0
        self.current_printer.draw_on_tk(self.canvas, self.tk_font)
        # run fit after a short delay to allow layout
        self.root.after(30, self.fit_or_scroll_preview)

    def on_save_pdf(self):
        if self.current_printer is None:
            code = self.code_label.cget("text").strip()
            if not code:
                messagebox.showinfo("ورود لازم است", "لطفاً کد محصول را وارد کنید.")
                return
            cols, row = fetch_record_by_code(code, db_config=RUNTIME_DB_CONFIG)
            if not cols or row is None:
                messagebox.showinfo("نتیجه", "رکوردی با این کد یافت نشد.")
                return
            self.current_printer = SingleRecordPrinter(cols, row, self.font_family, self.font_size)

        fn = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("فایل PDF", "*.pdf")])
        if not fn:
            return
        try:
            c = rl_canvas.Canvas(fn, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
            self.current_printer.draw_on_pdf(c, self.pdf_font_name)
            c.showPage()
            c.save()
            messagebox.showinfo("ذخیره شد", f"فایل PDF با موفقیت ذخیره شد:\n{fn}")
        except Exception as e:
            messagebox.showerror("خطا در ذخیره PDF", str(e))

    def on_print(self):
        if self.current_printer is None:
            code = self.code_label.cget("text").strip()
            if not code:
                messagebox.showinfo("ورود لازم است", "لطفاً کد محصول را وارد کنید.")
                return
            cols, row = fetch_record_by_code(code, db_config=RUNTIME_DB_CONFIG)
            if not cols or row is None:
                messagebox.showinfo("نتیجه", "رکوردی با این کد یافت نشد.")
                return
            self.current_printer = SingleRecordPrinter(cols, row, self.font_family, self.font_size)

        try:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            tmpname = tmp.name
            tmp.close()
            c = rl_canvas.Canvas(tmpname, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
            self.current_printer.draw_on_pdf(c, self.pdf_font_name)
            c.showPage()
            c.save()
            ok, msg = send_pdf_to_printer(tmpname)
            if ok:
                messagebox.showinfo("چاپ", msg)
            else:
                messagebox.showerror("خطا در چاپ", msg)
        except Exception as e:
            messagebox.showerror("خطا در چاپ", str(e))

# ---------- Main Function ----------
def run_print2(code=None, db_config=None):
    """تابع اصلی برای اجرای print2"""
    # بررسی ماژول‌های لازم
    if missing:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("ماژول‌های لازم موجود نیستند",
                             "برای اجرای برنامه به بسته‌های زیر نیاز دارید:\n\n" + ", ".join(missing) +
                             "\n\nنصب با pip:\n\npip install " + " ".join(missing) +
                             ("\n\nبرای شکل‌دهی بهتر فارسی (اختیاری): pip install arabic-reshaper python-bidi" if not _have_reshaper else ""))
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

        root = tk.Tk()
        root.title("چاپ مشخصات محصول")
        root.configure(bg="#0f172a")
        root.option_add("*Font", "Tahoma 10")
        
        # Set window icon and properties
        try:
            root.attributes('-fullscreen', False)
            root.state('zoomed')
        except Exception:
            pass
        
        app = App(root)
        
        if code:
            try:
                app.code_label.config(text=code)
                app.root.after(100, lambda: app.on_show(code))
            except Exception as e:
                print(f"Error setting code: {e}")
                try:
                    app.code_label.config(text=code)
                except:
                    pass
        
        root.mainloop()
    except Exception as e:
        messagebox.showerror("خطا", f"خطا در اجرای برنامه: {str(e)}")

# ---------- Main ----------
if __name__ == "__main__":
    code = None
    if len(sys.argv) > 1:
        code = sys.argv[1].strip()
    run_print2(code)