import tkinter as tk
from tkinter import messagebox, ttk
import tkinter.font as tkfont
import pyodbc
import win32print
import win32api
import win32event
import win32con
import win32gui
import winerror
import tempfile
import os
import sys
import atexit
from datetime import datetime
import json
import hashlib
import hmac
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import pickle
import secrets

try:
    from PIL import Image, ImageTk
    _pil_logo_support = True
except Exception:
    Image = None  # type: ignore[assignment]
    ImageTk = None  # type: ignore[assignment]
    _pil_logo_support = False
import jdatetime
_rtl_support_enabled = False
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _rtl_support_enabled = True
except Exception:
    _rtl_support_enabled = False

try:
    from print1 import run_print1
    from print2 import run_print2
    from print_technicians import run_print_technicians
    from print_materials import run_print_materials
    from print_pservices import run_print_pservices
except ImportError:
    def run_print1(db_config=None):
        messagebox.showerror("خطا", "ماژول print1 در دسترس نیست")

    def run_print2(code=None, db_config=None):
        messagebox.showerror("خطا", "ماژول print2 در دسترس نیست")

    def run_print_technicians(db_config=None):
        messagebox.showerror("خطا", "ماژول چاپ تکنسین‌ها در دسترس نیست")

    def run_print_materials(db_config=None):
        messagebox.showerror("خطا", "ماژول چاپ مواد در دسترس نیست")

    def run_print_pservices(db_config=None):
        messagebox.showerror("خطا", "ماژول چاپ سرویس‌ها در دسترس نیست")

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "110110"
# APP_TITLE_TEXT = "                                                                                                                                                                                                                 مهندسی کیاگسترش صنعت"

# سیستم تم تاریک و روشن
THEME_FILE = "theme_config.json"
current_theme = "dark"  # پیش‌فرض: تاریک
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_FILE = os.path.join(BASE_DIR, "Logo.png")
_main_logo_image = None       # تصویر اصلی لوگو
_main_logo_scaled = None      # نسخه کوچک‌شده برای پس‌زمینه
_base_logo_rgba = None        # نسخه PIL لوگو برای اعمال شفافیت
_watermark_cache = {}         # کش برای نگهداری تصاویر واترمارک
_background_image_cache = None  # کش برای تصویر پس‌زمینه صفحه اصلی
INSTANCE_MUTEX = None
INSTANCE_MUTEX_NAME = "Global\\KGS_AUTOMATION_SINGLE_INSTANCE"
PDF_FONT_NAME = None

# تعریف رنگ‌های تم تاریک
DARK_THEME = {
    # رنگ‌های اصلی
    "bg_main": "#111827",           # پس‌زمینه اصلی
    "bg_secondary": "#1f2937",      # پس‌زمینه ثانویه (منو بار)
    "bg_tertiary": "#0f172a",       # پس‌زمینه سوم (کارت‌ها)
    "bg_card": "#1e293b",           # پس‌زمینه کارت
    "bg_input": "#243447",          # پس‌زمینه ورودی
    "bg_hover": "#334155",          # پس‌زمینه هاور
    "bg_selected": "#3b82f6",       # پس‌زمینه انتخاب شده
    "bg_header": "#1e293b",         # پس‌زمینه هدر پیش‌نمایش
    "bg_status": "#1f2937",         # پس‌زمینه تسک بار
    
    # رنگ‌های متن
    "fg_primary": "#e2e8f0",        # متن اصلی
    "fg_secondary": "#a1a1aa",      # متن ثانویه
    "fg_label": "#a5b4fc",          # متن برچسب
    "fg_input": "#e5e7eb",          # متن ورودی
    "fg_heading": "#ffffff",        # متن هدر
    "fg_success": "#10b981",        # متن موفقیت
    "fg_error": "#ef4444",          # متن خطا
    "fg_warning": "#f59e0b",        # متن هشدار
    "fg_info": "#22d3ee",           # متن اطلاعات
    
    # رنگ‌های جداکننده
    "border": "#475569",            # حاشیه
    "border_light": "#1f2937",      # حاشیه روشن
    "separator": "#1f2937",         # جداکننده
    
    # رنگ‌های دکمه
    "btn_primary": "#22c55e",       # دکمه اصلی
    "btn_primary_hover": "#16a34a", # دکمه اصلی هاور
    "btn_primary_text": "#0b1220",  # متن دکمه اصلی
    "btn_danger": "#dc2626",        # دکمه خطر
    "btn_danger_hover": "#b91c1c",  # دکمه خطر هاور
    "btn_secondary": "#6b7280",     # دکمه ثانویه
    "btn_success": "#059669",       # دکمه موفقیت
    "btn_back": "#475569",          # دکمه بازگشت
    
    # رنگ‌های Treeview
    "tree_bg": "#f5f7fb",           # پس‌زمینه درخت (روشن برای خوانایی)
    "tree_fg": "#111827",           # متن درخت
    "tree_heading_bg": "#e5e7eb",   # پس‌زمینه هدر درخت
    "tree_selected": "#dbeafe",     # انتخاب شده در درخت
    "tree_border": "#e5e7eb",       # حاشیه درخت
}

# تعریف رنگ‌های تم روشن (ترکیب رنگ جذاب و متنوع)
LIGHT_THEME = {
    # رنگ‌های اصلی - ترکیب رنگ جذاب و متنوع
    "bg_main": "#f0f4f8",           # پس‌زمینه اصلی (آبی-خاکستری ملایم)
    "bg_secondary": "#e8edf3",      # پس‌زمینه ثانویه (منو بار - آبی-خاکستری)
    "bg_tertiary": "#f5f7fa",       # پس‌زمینه سوم (کارت‌ها - خاکستری روشن)
    "bg_card": "#ffffff",           # پس‌زمینه کارت (سفید برای کارت‌ها)
    "bg_input": "#fafbfc",          # پس‌زمینه ورودی (خاکستری بسیار روشن)
    "bg_hover": "#e2e8f0",          # پس‌زمینه هاور (خاکستری ملایم)
    "bg_selected": "#3b82f6",       # پس‌زمینه انتخاب شده
    "bg_header": "#e8edf3",         # پس‌زمینه هدر پیش‌نمایش (آبی-خاکستری)
    "bg_status": "#e8edf3",         # پس‌زمینه تسک بار (آبی-خاکستری)
    
    # رنگ‌های متن - پررنگ و واضح
    "fg_primary": "#0a0a0a",        # متن اصلی (سیاه پررنگ)
    "fg_secondary": "#4b5563",      # متن ثانویه (خاکستری تیره)
    "fg_label": "#1f2937",          # متن برچسب (خاکستری خیلی تیره)
    "fg_input": "#0a0a0a",          # متن ورودی (سیاه پررنگ)
    "fg_heading": "#0a0a0a",        # متن هدر (سیاه پررنگ)
    "fg_success": "#047857",        # متن موفقیت (سبز تیره‌تر)
    "fg_error": "#b91c1c",          # متن خطا (قرمز تیره‌تر)
    "fg_warning": "#b45309",        # متن هشدار (نارنجی تیره‌تر)
    "fg_info": "#0369a1",           # متن اطلاعات (آبی تیره‌تر)
    
    # رنگ‌های جداکننده
    "border": "#cbd5e1",            # حاشیه (خاکستری)
    "border_light": "#e2e8f0",      # حاشیه روشن
    "separator": "#d1d5db",         # جداکننده (خاکستری)
    
    # رنگ‌های دکمه
    "btn_primary": "#22c55e",       # دکمه اصلی
    "btn_primary_hover": "#16a34a", # دکمه اصلی هاور
    "btn_primary_text": "#ffffff",  # متن دکمه اصلی
    "btn_danger": "#dc2626",        # دکمه خطر
    "btn_danger_hover": "#b91c1c",  # دکمه خطر هاور
    "btn_secondary": "#64748b",     # دکمه ثانویه
    "btn_success": "#059669",       # دکمه موفقیت
    "btn_back": "#64748b",          # دکمه بازگشت
    
    # رنگ‌های Treeview
    "tree_bg": "#ffffff",           # پس‌زمینه درخت (سفید)
    "tree_fg": "#0a0a0a",           # متن درخت (سیاه پررنگ)
    "tree_heading_bg": "#e8edf3",   # پس‌زمینه هدر درخت (آبی-خاکستری)
    "tree_selected": "#dbeafe",     # انتخاب شده در درخت
    "tree_border": "#cbd5e1",       # حاشیه درخت
}

def get_theme():
    """دریافت تم فعلی"""
    return DARK_THEME if current_theme == "dark" else LIGHT_THEME

def load_theme_preference():
    """بارگذاری تنظیمات تم از فایل - همیشه تم تاریک در شروع"""
    global current_theme
    # همیشه تم تاریک در شروع برنامه
    current_theme = "dark"
    try:
        # اگر فایل وجود دارد و کاربر قبلاً تم را تغییر داده، آن را بارگذاری می‌کنیم
        # اما در شروع برنامه همیشه dark است
        if os.path.exists(THEME_FILE):
            with open(THEME_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # در شروع برنامه همیشه dark - اگر می‌خواهید آخرین انتخاب کاربر را حفظ کنید، خط زیر را فعال کنید:
                # current_theme = config.get("theme", "dark")
    except Exception:
        current_theme = "dark"

def save_theme_preference():
    """ذخیره تنظیمات تم در فایل"""
    try:
        with open(THEME_FILE, 'w', encoding='utf-8') as f:
            json.dump({"theme": current_theme}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def format_persian_text(value):
    """اعمال شکل‌دهی حروف برای نمایش صحیح فارسی/عربی در PDF"""
    text = "" if value is None else str(value)
    if not text:
        return ""
    if _rtl_support_enabled:
        try:
            text = get_display(arabic_reshaper.reshape(text))
        except Exception:
            pass
    return text

def get_pdf_font_name():
    """ثبت و بازگرداندن فونت مناسب برای PDF با پشتیبانی فارسی"""
    global PDF_FONT_NAME
    if PDF_FONT_NAME:
        return PDF_FONT_NAME
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        font_candidates = []
        windir = os.environ.get("WINDIR", "C:\\Windows")
        font_candidates.extend([
            os.path.join(windir, "Fonts", "Tahoma.ttf"),
            os.path.join(windir, "Fonts", "IRANSans.ttf"),
            os.path.join(windir, "Fonts", "Arial.ttf"),
        ])
        font_candidates.extend([
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/Library/Fonts/Tahoma.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
        ])

        for path in font_candidates:
            if path and os.path.exists(path):
                try:
                    font_name = f"KGSFont_{os.path.splitext(os.path.basename(path))[0]}"
                    pdfmetrics.registerFont(TTFont(font_name, path))
                    PDF_FONT_NAME = font_name
                    return PDF_FONT_NAME
                except Exception:
                    continue
    except Exception:
        pass
    PDF_FONT_NAME = "Helvetica"
    return PDF_FONT_NAME

def ensure_single_instance():
    """جلوگیری از اجرای هم‌زمان برنامه"""
    global INSTANCE_MUTEX
    if INSTANCE_MUTEX is not None:
        return True
    try:
        INSTANCE_MUTEX = win32event.CreateMutex(None, True, INSTANCE_MUTEX_NAME)
        if INSTANCE_MUTEX and win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
            try:
                win32gui.MessageBox(
                    0,
                    "برنامه مدیریت ماشین‌آلات هم‌اکنون در حال اجراست.",
                    "اجرای هم‌زمان",
                    win32con.MB_ICONWARNING | win32con.MB_TOPMOST
                )
            except Exception:
                pass
            os._exit(0)
    except Exception:
        pass
    return True

def release_single_instance():
    """آزادسازی Mutex هنگام خروج"""
    global INSTANCE_MUTEX
    if INSTANCE_MUTEX:
        try:
            win32event.ReleaseMutex(INSTANCE_MUTEX)
            win32api.CloseHandle(INSTANCE_MUTEX)
        except Exception:
            pass
        INSTANCE_MUTEX = None

atexit.register(release_single_instance)

def get_main_logo_image(max_width=None, max_height=None):
    """
    بارگذاری لوگو و در صورت نیاز کوچک‌کردن آن بدون برش برای پس‌زمینه صفحه اصلی.
    اگر max_width / max_height داده شود و لوگو بزرگ‌تر باشد، با حفظ نسبت کوچک می‌شود.
    """
    global _main_logo_image, _main_logo_scaled

    # بارگذاری تنبل تصویر اصلی
    if _main_logo_image is None:
        if not os.path.exists(LOGO_FILE):
            _main_logo_image = None
            return None
        try:
            _main_logo_image = tk.PhotoImage(file=LOGO_FILE)
        except Exception:
            _main_logo_image = None
            return None

    if _main_logo_image is None:
        return None

    # اگر محدودیتی برای اندازه داده نشده، همان تصویر اصلی را برگردان
    if not max_width and not max_height:
        return _main_logo_image

    w, h = _main_logo_image.width(), _main_logo_image.height()

    # محاسبه نسبت کوچک‌سازی بر اساس حداکثر عرض/ارتفاع
    scale_x = (w / max_width) if max_width and w > max_width else 1
    scale_y = (h / max_height) if max_height and h > max_height else 1
    scale = max(scale_x, scale_y)

    # اگر نیاز به کوچک‌سازی نیست
    if scale <= 1:
        return _main_logo_image

    # PhotoImage فقط مقادیر صحیح برای subsample می‌پذیرد → رُند به بالا
    factor = int(scale) if int(scale) == scale else int(scale) + 1

    # اگر قبلاً با همین فاکتور کوچک شده، همان را استفاده کن
    if _main_logo_scaled is not None and getattr(_main_logo_scaled, "_scale_factor", None) == factor:
        return _main_logo_scaled

    try:
        scaled = _main_logo_image.subsample(factor, factor)
        # ذخیره فاکتور روی آبجکت برای استفاده مجدد
        scaled._scale_factor = factor  # type: ignore[attr-defined]
        _main_logo_scaled = scaled
        return _main_logo_scaled
    except Exception:
        # در صورت خطا، حداقل تصویر اصلی را نشان بده
        return _main_logo_image


def _strip_logo_background(img, tolerance=10):
    """
    حذف زمینه‌ی یک‌دست لوگو (مثلاً سفید) تا هنگام کاهش شفافیت مربع مشخص نشود.
    """
    try:
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        w, h = img.size
        if w == 0 or h == 0:
            return img
        sample_points = [
            (0, 0),
            (w - 1, 0),
            (0, h - 1),
            (w - 1, h - 1)
        ]
        samples = []
        for x, y in sample_points:
            try:
                samples.append(img.getpixel((x, y)))
            except Exception:
                pass
        if not samples:
            return img
        avg_r = sum(px[0] for px in samples) // len(samples)
        avg_g = sum(px[1] for px in samples) // len(samples)
        avg_b = sum(px[2] for px in samples) // len(samples)
        avg_a = sum(px[3] for px in samples) // len(samples)
        if avg_a == 0:
            return img

        def _is_background(pixel):
            r, g, b, _ = pixel
            return (
                abs(r - avg_r) <= tolerance and
                abs(g - avg_g) <= tolerance and
                abs(b - avg_b) <= tolerance
            )

        data = img.getdata()
        new_data = []
        changed = False
        for px in data:
            if _is_background(px):
                new_data.append((px[0], px[1], px[2], 0))
                if px[3] != 0:
                    changed = True
            else:
                new_data.append(px)

        if changed:
            img = Image.new("RGBA", img.size)  # type: ignore[misc]
            img.putdata(new_data)
        return img
    except Exception:
        return img


def _load_rgba_logo():
    """Load logo as RGBA image when PIL is available."""
    global _base_logo_rgba
    if _base_logo_rgba is not None:
        return _base_logo_rgba
    if not _pil_logo_support or not os.path.exists(LOGO_FILE):
        _base_logo_rgba = None
        return None
    try:
        raw_img = Image.open(LOGO_FILE).convert("RGBA")  # type: ignore[misc]
        _base_logo_rgba = _strip_logo_background(raw_img)
    except Exception:
        _base_logo_rgba = None
    return _base_logo_rgba


def get_watermark_logo_image(max_width=180, max_height=180, opacity=0.55):
    """
    Create a translucent version of the logo for the persistent watermark.
    Falls back to the regular logo if Pillow is unavailable.
    """
    opacity = max(0.05, min(opacity, 1.0))
    cache_key = (max_width or 0, max_height or 0, round(opacity, 2))
    cached = _watermark_cache.get(cache_key)
    if cached:
        return cached

    if _pil_logo_support:
        base_img = _load_rgba_logo()
        if base_img is not None:
            img = base_img.copy()
            w, h = img.size
            scale = 1.0
            if max_width and w > max_width:
                scale = min(scale, max_width / float(w))
            if max_height and h > max_height:
                scale = min(scale, max_height / float(h))
            if scale < 1.0:
                new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                resample_filter = getattr(Image, "LANCZOS", getattr(Image, "BICUBIC", Image.NEAREST))  # type: ignore[attr-defined]
                img = img.resize(new_size, resample_filter)  # type: ignore[misc]

            if opacity < 1.0:
                alpha = img.getchannel("A")
                alpha = alpha.point(lambda p: int(p * opacity))
                img.putalpha(alpha)

            try:
                photo = ImageTk.PhotoImage(img)  # type: ignore[misc]
                _watermark_cache[cache_key] = photo
                return photo
            except Exception:
                pass

    fallback = get_main_logo_image(max_width=max_width, max_height=max_height)
    if fallback:
        _watermark_cache[cache_key] = fallback
    return fallback

def get_background_db_manager_image(opacity=0.5, max_size=600):
    """
    بارگذاری تصویر KPM_DbManager.png به عنوان پس‌زمینه کمرنگ و مرکز صفحه اصلی.
    """
    global _background_image_cache
    opacity = max(0.05, min(opacity, 1.0))
    cache_key = (max_size or 0, round(opacity, 2))
    
    # بررسی کش
    if _background_image_cache and hasattr(_background_image_cache, 'cache_key'):
        if _background_image_cache.cache_key == cache_key:
            return _background_image_cache
    
    if _pil_logo_support:
        try:
            db_manager_file = os.path.join(BASE_DIR, "KPM_DbManager.png")
            if os.path.exists(db_manager_file):
                img = Image.open(db_manager_file)
                
                # تبدیل به RGBA اگر نیست
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')
                
                # تغییر اندازه اگر بزرگتر از max_size است
                w, h = img.size
                if max_size and (w > max_size or h > max_size):
                    scale = min(max_size / float(w), max_size / float(h))
                    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                    resample_filter = getattr(Image, "LANCZOS", getattr(Image, "BICUBIC", Image.NEAREST))
                    img = img.resize(new_size, resample_filter)
                
                # اعمال شفافیت
                if opacity < 1.0:
                    alpha = img.getchannel("A")
                    alpha = alpha.point(lambda p: int(p * opacity))
                    img.putalpha(alpha)
                
                try:
                    photo = ImageTk.PhotoImage(img)
                    photo.cache_key = cache_key
                    _background_image_cache = photo
                    return photo
                except Exception:
                    pass
        except Exception:
            pass
    
    return None

def toggle_theme():
    """تغییر تم بین تاریک و روشن"""
    global current_theme, file_menu
    current_theme = "light" if current_theme == "dark" else "dark"
    save_theme_preference()
    
    # به‌روزرسانی برچسب منو
    try:
        if 'file_menu' in globals():
            # پیدا کردن آیتم تغییر تم و حذف آن
            try:
                last_index = file_menu.index(tk.END)
                if last_index is not None:
                    for i in range(last_index, -1, -1):
                        try:
                            label = file_menu.entryconfig(i, 'label')
                            if label and len(label) > 0 and 'تغییر تم' in str(label[4]):
                                file_menu.delete(i)
                                break
                        except:
                            pass
            except:
                pass
            # اضافه کردن آیتم جدید در ابتدای منو
            file_menu.insert_command(
                0,
                label=f"تغییر تم به {'روشن' if current_theme == 'dark' else 'تاریک'}",
                command=toggle_theme
            )
    except:
        pass
    
    apply_theme_to_all()

def apply_theme_to_widget(widget, theme_colors):
    """اعمال تم به یک ویجت"""
    widget_type = widget.winfo_class()
    
    try:
        if widget_type in ["Frame", "Toplevel"]:
            if hasattr(widget, 'cget') and 'bg' in widget.configure():
                try:
                    current_bg = widget.cget('bg')
                    # تشخیص رنگ‌های تم تاریک و روشن و تغییر به تم فعلی
                    dark_colors = ["#111827", "#1f2937", "#0f172a", "#1e293b", "#0b1220", "#243447", "#334155"]
                    light_colors = ["#ffffff", "#f3f4f6", "#f9fafb", "#f0f4f8", "#e5e7eb", "#d1d5db"]
                    
                    # اگر رنگ فعلی از تم قبلی است، به تم جدید تغییر بده
                    if current_bg in dark_colors or current_bg in light_colors:
                        widget.config(bg=theme_colors["bg_main"])
                    # همچنین اگر رنگ سفید یا خیلی روشن است و تم تاریک است، تغییر بده
                    elif current_theme == "dark" and (current_bg == "#ffffff" or current_bg.startswith("#fff") or current_bg.startswith("#f")):
                        widget.config(bg=theme_colors["bg_main"])
                    # یا اگر رنگ تیره است و تم روشن است، تغییر بده
                    elif current_theme == "light" and (current_bg.startswith("#1") or current_bg.startswith("#0") or current_bg.startswith("#2")):
                        widget.config(bg=theme_colors["bg_main"])
                except:
                    pass
        elif widget_type == "Label":
            if hasattr(widget, 'cget'):
                try:
                    current_bg = widget.cget('bg')
                    current_fg = widget.cget('fg')
                    # تشخیص نوع برچسب بر اساس رنگ فعلی
                    dark_colors = ["#111827", "#1f2937", "#0f172a", "#1e293b", "#0b1220", "#243447", "#334155"]
                    light_colors = ["#ffffff", "#f3f4f6", "#f9fafb", "#f0f4f8", "#e5e7eb", "#d1d5db"]
                    
                    if current_bg in dark_colors or current_bg in light_colors:
                        widget.config(bg=theme_colors["bg_main"])
                    # همچنین اگر رنگ سفید است و تم تاریک است، تغییر بده
                    elif current_theme == "dark" and (current_bg == "#ffffff" or current_bg.startswith("#fff") or current_bg.startswith("#f")):
                        widget.config(bg=theme_colors["bg_main"])
                    # یا اگر رنگ تیره است و تم روشن است، تغییر بده
                    elif current_theme == "light" and (current_bg.startswith("#1") or current_bg.startswith("#0") or current_bg.startswith("#2")):
                        widget.config(bg=theme_colors["bg_main"])
                    
                    if current_fg in ["#e2e8f0", "#a1a1aa", "#a5b4fc", "#ffffff"]:
                        widget.config(fg=theme_colors["fg_primary"])
                    elif current_fg in ["#10b981", "#059669"]:
                        widget.config(fg=theme_colors["fg_success"])
                    elif current_fg in ["#ef4444", "#dc2626"]:
                        widget.config(fg=theme_colors["fg_error"])
                    elif current_fg in ["#22d3ee", "#0284c7"]:
                        widget.config(fg=theme_colors["fg_info"])
                except:
                    pass
        elif widget_type == "Entry":
            if hasattr(widget, 'cget'):
                try:
                    current_bg = widget.cget('bg')
                    if current_bg in ["#243447", "#1f2937", "#ffffff"]:
                        widget.config(bg=theme_colors["bg_input"], 
                                    fg=theme_colors["fg_input"],
                                    insertbackground=theme_colors["fg_info"])
                except:
                    pass
        elif widget_type == "Button":
            if hasattr(widget, 'cget'):
                try:
                    current_bg = widget.cget('bg')
                    if current_bg in ["#22c55e", "#16a34a", "#059669"]:
                        widget.config(bg=theme_colors["btn_primary"],
                                    fg=theme_colors["btn_primary_text"],
                                    activebackground=theme_colors["btn_primary_hover"])
                    elif current_bg in ["#dc2626", "#b91c1c"]:
                        widget.config(bg=theme_colors["btn_danger"],
                                    fg="#ffffff",
                                    activebackground=theme_colors["btn_danger_hover"])
                    elif current_bg in ["#6b7280"]:
                        widget.config(bg=theme_colors["btn_secondary"],
                                    fg="#ffffff")
                except:
                    pass
        elif widget_type == "Menubutton":
            if hasattr(widget, 'cget'):
                try:
                    widget.config(bg=theme_colors["bg_secondary"],
                                fg=theme_colors["fg_heading"],
                                activebackground=theme_colors["bg_selected"])
                except:
                    pass
    except Exception:
        pass
    
    # اعمال بازگشتی به فرزندان
    try:
        for child in widget.winfo_children():
            apply_theme_to_widget(child, theme_colors)
    except Exception:
        pass

def apply_theme_to_all():
    """اعمال تم به تمام ویجت‌های برنامه"""
    theme_colors = get_theme()
    
    # اعمال به root
    try:
        root.config(bg=theme_colors["bg_main"])
    except:
        pass
    
    # به‌روزرسانی topbar
    try:
        if 'topbar' in globals():
            topbar.config(bg=theme_colors["bg_secondary"])
        if 'rightbar' in globals():
            rightbar.config(bg=theme_colors["bg_secondary"])
        if 'app_title_label' in globals() and app_title_label:
            # پس‌زمینه شفاف - از رنگ topbar استفاده می‌کند
            app_title_label.config(bg=theme_colors["bg_secondary"])
            # رنگ متن بر اساس تم: تم روشن → مشکی، تم تاریک → سفید
            title_fg = "#000000" if current_theme == "light" else "#ffffff"
            app_title_label.config(fg=title_fg)
        # به‌روزرسانی title_label در topbar
        if 'title_label' in globals() and title_label:
            # پس‌زمینه شفاف - از رنگ topbar استفاده می‌کند
            title_label.config(bg=theme_colors["bg_secondary"])
            # رنگ متن بر اساس تم: تم روشن → مشکی، تم تاریک → سفید
            title_fg = "#000000" if current_theme == "light" else "#ffffff"
            title_label.config(fg=title_fg)
        if 'bottom_sep' in globals():
            bottom_sep.config(bg=theme_colors["border"])
        if 'content_root' in globals():
            content_root.config(bg=theme_colors["bg_main"])
    except:
        pass
    
    # به‌روزرسانی منو باتن‌ها
    try:
        if 'file_mb' in globals():
            file_mb.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                          activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
        if 'db_mb' in globals():
            db_mb.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                        activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
        if 'config_mb' in globals():
            config_mb.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                            activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
    except:
        pass
    
    # اعمال به تمام ویجت‌ها - با تاکید بر content_root و فرزندانش
    try:
        # ابتدا content_root را به‌روزرسانی کن
        if 'content_root' in globals() and content_root:
            content_root.config(bg=theme_colors["bg_main"])
            # به‌روزرسانی تمام فرزندان content_root
            for child in content_root.winfo_children():
                try:
                    if isinstance(child, tk.Frame):
                        child.config(bg=theme_colors["bg_main"])
                    apply_theme_to_widget(child, theme_colors)
                except:
                    pass
        # سپس root و تمام ویجت‌های دیگر
        apply_theme_to_widget(root, theme_colors)
    except:
        pass
    
    # به‌روزرسانی استایل‌های ttk
    try:
        style = ttk.Style()
        style.configure("Treeview",
                        background=theme_colors["tree_bg"],
                        fieldbackground=theme_colors["tree_bg"],
                        foreground=theme_colors["tree_fg"],
                        rowheight=26,
                        bordercolor=theme_colors["tree_border"],
                        lightcolor=theme_colors["tree_border"],
                        darkcolor=theme_colors["tree_border"],
                        troughcolor=theme_colors["tree_border"])
        style.configure("Treeview.Heading",
                        background=theme_colors["tree_heading_bg"],
                        foreground=theme_colors["tree_fg"],
                        relief=tk.FLAT,
                        font=("Tahoma", 10, "bold"))
        style.map("Treeview",
                   background=[('selected', theme_colors["tree_selected"])],
                   foreground=[('selected', theme_colors["tree_fg"])])
    except:
        pass
    
    # به‌روزرسانی منوها
    try:
        if 'file_menu' in globals():
            file_menu.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                           activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
        if 'db_menu' in globals():
            db_menu.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                         activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
        if 'config_menu' in globals():
            config_menu.config(bg=theme_colors["bg_secondary"], fg=theme_colors["fg_heading"],
                             activebackground=theme_colors["bg_selected"], activeforeground=theme_colors["fg_heading"])
    except:
        pass
    
    # به‌روزرسانی status bar
    try:
        if status_bar:
            status_bg = theme_colors.get("bg_status", theme_colors["bg_secondary"])
            status_bar.config(bg=status_bg)
            # به‌روزرسانی تمام فریم‌های داخلی
            for widget in status_bar.winfo_children():
                if isinstance(widget, tk.Frame):
                    widget.config(bg=status_bg)
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Frame):
                            child.config(bg=status_bg)
            update_status_bar()
    except:
        pass
    
    # به‌روزرسانی واترمارک
    try:
        update_watermark_overlay()
    except:
        pass
    
    # صفحه فعلی را حفظ می‌کنیم - فقط رنگ‌ها را به‌روزرسانی می‌کنیم
    # دیگر صفحه را دوباره نمایش نمی‌دهیم تا محتوا حفظ شود

# بارگذاری تنظیمات تم در شروع
load_theme_preference()
ensure_single_instance()

is_logged_in = False
current_user = None
current_user_role = None
login_time = None
status_bar = None
status_left = None
status_right = None
app_title_label = None
status_logo_visible = True   # برای کنترل نمایش واترمارک
watermark_label = None

def create_status_bar():
    """ایجاد تسک بار در پایین برنامه"""
    global status_bar, status_left, status_right
    theme_colors = get_theme()
    
    # استفاده از رنگ مخصوص تسک بار یا رنگ ثانویه
    status_bg = theme_colors.get("bg_status", theme_colors["bg_secondary"])
    
    # ایجاد فریم تسک بار با ارتفاع کمتر
    status_bar = tk.Frame(root, bg=status_bg, height=48, relief=tk.FLAT, bd=0)
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    status_bar.pack_propagate(False)  # حفظ ارتفاع
    
    # خط جداکننده بالا
    separator = tk.Frame(status_bar, bg=theme_colors["separator"], height=2)
    separator.pack(side=tk.TOP, fill=tk.X)
    
    # ردیف محتوا
    content_row = tk.Frame(status_bar, bg=status_bg)
    content_row.pack(side=tk.TOP, fill=tk.X, pady=4)
    
    # فریم سمت چپ (زمان و تاریخ)
    status_left = tk.Frame(content_row, bg=status_bg)
    status_left.pack(side=tk.LEFT, padx=16, pady=2)
    
    # فضای خالی در وسط
    spacer = tk.Frame(content_row, bg=status_bg)
    spacer.pack(side=tk.LEFT, expand=True, fill=tk.X)
    
    # فریم سمت راست (نام کاربر)
    status_right = tk.Frame(content_row, bg=status_bg)
    status_right.pack(side=tk.RIGHT, padx=16, pady=2)
    
    return status_bar

def setup_ttk_styles():
    """اعمال استایل برای Treeview و هِدِرها"""
    try:
        style = ttk.Style()
        # استفاده از clam برای کنترل رنگ‌ها
        try:
            style.theme_use('clam')
        except Exception:
            pass
        theme_colors = get_theme()
        style.configure("Treeview",
                        background=theme_colors["tree_bg"],
                        fieldbackground=theme_colors["tree_bg"],
                        foreground=theme_colors["tree_fg"],
                        rowheight=26,
                        bordercolor=theme_colors["tree_border"],
                        lightcolor=theme_colors["tree_border"],
                        darkcolor=theme_colors["tree_border"],
                        troughcolor=theme_colors["tree_border"])
        style.configure("Treeview.Heading",
                        background=theme_colors["tree_heading_bg"],
                        foreground=theme_colors["tree_fg"],
                        relief=tk.FLAT,
                        font=("Tahoma", 10, "bold"))
        style.map("Treeview",
                   background=[('selected', theme_colors["tree_selected"])],
                   foreground=[('selected', theme_colors["tree_fg"])])
    except Exception:
        pass

def update_status_bar():
    """به‌روزرسانی اطلاعات تسک بار"""
    global status_left, status_right, status_bar, current_user, login_time
    theme_colors = get_theme()
    
    # به‌روزرسانی رنگ پس‌زمینه تسک بار
    status_bg = theme_colors.get("bg_status", theme_colors["bg_secondary"])
    if status_bar:
        status_bar.config(bg=status_bg)
        # به‌روزرسانی رنگ تمام فریم‌های داخلی
        for widget in status_bar.winfo_children():
            if isinstance(widget, tk.Frame):
                widget.config(bg=status_bg)
                for child in widget.winfo_children():
                    if isinstance(child, tk.Frame):
                        child.config(bg=status_bg)
    if status_left and status_right:
        # به‌روزرسانی رنگ فریم‌ها
        status_left.config(bg=status_bg)
        status_right.config(bg=status_bg)
        
        # پاک کردن محتوای قبلی
        for widget in status_left.winfo_children():
            widget.destroy()
        for widget in status_right.winfo_children():
            widget.destroy()
        
        if is_logged_in and current_user:
            # نمایش نام کاربر در سمت راست
            user_label = tk.Label(status_right, text=f"👤 {current_user}", 
                                font=("Tahoma", 11, "bold"), bg=status_bg, fg=theme_colors["fg_success"])
            user_label.pack(side=tk.RIGHT)
            
            # نمایش زمان ورود ثابت در سمت چپ (بدون به‌روزرسانی)
            if login_time:
                try:
                    # تبدیل زمان ورود به تاریخ شمسی
                    jalali_login = jdatetime.datetime.fromgregorian(datetime=login_time)
                    login_date = jalali_login.strftime("%Y/%m/%d")
                    login_time_str = login_time.strftime("%H:%M:%S")
                    
                    time_text = f"🕐 ورود: {login_date} - {login_time_str}"
                    
                    time_label = tk.Label(status_left, 
                                        text=time_text, 
                                        font=("Tahoma", 11), bg=status_bg, fg=theme_colors["fg_secondary"])
                    time_label.pack(side=tk.LEFT)
                except Exception as e:
                    # در صورت خطا، زمان انگلیسی نمایش داده شود
                    time_text = f"🕐 ورود: {login_time.strftime('%Y/%m/%d %H:%M:%S')}"
                    time_label = tk.Label(status_left, 
                                        text=time_text, 
                                        font=("Tahoma", 11), bg=status_bg, fg=theme_colors["fg_secondary"])
                    time_label.pack(side=tk.LEFT)
            else:
                time_label = tk.Label(status_left, text="🕐 زمان ورود نامشخص", 
                                       font=("Tahoma", 11), bg=status_bg, fg=theme_colors["fg_error"])
                time_label.pack(side=tk.LEFT)
        else:
            # نمایش پیام خروج
            time_label = tk.Label(status_left, text="❌ خارج شده", 
                                 font=("Tahoma", 11), bg=status_bg, fg=theme_colors["fg_error"])
            time_label.pack(side=tk.LEFT)
            
            user_label = tk.Label(status_right, text="کاربر وارد نشده", 
                                 font=("Tahoma", 11), bg=status_bg, fg=theme_colors["fg_secondary"])
            user_label.pack(side=tk.RIGHT)

    update_watermark_overlay()

def set_status_logo_visibility(show_logo=True):
    """تنظیم نمایش لوگو روی تسک‌بار"""
    global status_logo_visible
    status_logo_visible = bool(show_logo)
    update_watermark_overlay()


def _compute_watermark_offset():
    """محاسبه فاصله واترمارک از پایین با درنظر گرفتن وضعیت تسک‌بار."""
    if status_bar and status_bar.winfo_manager():
        try:
            height = status_bar.winfo_height()
            if not height or height < 5:
                height = 70
        except Exception:
            height = 70
        return -(height + 20)
    return -20


def update_watermark_overlay(opacity=None):
    """نمایش لوگوی کمرنگ در گوشه پایین-چپ تمام صفحات."""
    global watermark_label
    if 'root' not in globals():
        return

    if not status_logo_visible:
        if watermark_label and watermark_label.winfo_exists():
            watermark_label.place_forget()
        return

    # استفاده از opacity سفارشی اگر ارائه شده باشد، در غیر این صورت از پیش‌فرض
    if opacity is not None:
        logo_img = get_watermark_logo_image(opacity=opacity)
    else:
        logo_img = get_watermark_logo_image()
    if not logo_img:
        if watermark_label and watermark_label.winfo_exists():
            watermark_label.destroy()
        watermark_label = None
        return

    y_offset = _compute_watermark_offset()

    def _resolve_underlay_color():
        try:
            if status_bar and status_bar.winfo_manager():
                return status_bar.cget("bg")
            if content_root and content_root.winfo_manager():
                return content_root.cget("bg")
            return root.cget("bg")
        except Exception:
            return ""

    bg_color = _resolve_underlay_color()

    if watermark_label is None or not watermark_label.winfo_exists():
        watermark_label = tk.Label(root, image=logo_img, bd=0, highlightthickness=0, borderwidth=0, bg=bg_color)
        watermark_label.image = logo_img
        watermark_label.place(relx=0.0, rely=1.0, x=16, y=y_offset, anchor='sw')
    else:
        watermark_label.configure(image=logo_img, bg=bg_color)
        watermark_label.image = logo_img
        watermark_label.place_configure(relx=0.0, rely=1.0, x=16, y=y_offset, anchor='sw')
    try:
        watermark_label.lift()
    except Exception:
        pass

def show_login_screen():
    """Show login form in the main window"""
    theme_colors = get_theme()
    
    # مخفی کردن تسک بار در صفحه ورود
    if status_bar:
        status_bar.pack_forget()
        # افزایش شفافیت لوگو در صفحه ورود
        update_watermark_overlay(opacity=0.65)
    
    # Clear content area
    for w in content_root.winfo_children():
        w.destroy()
    
    # Create login form in center of main window
    login_frame = tk.Frame(content_root, bg=theme_colors["bg_main"])
    login_frame.pack(expand=True, fill=tk.BOTH)
    
    # Center container
    center_frame = tk.Frame(login_frame, bg=theme_colors["bg_main"])
    center_frame.pack(expand=True)
    
    # Title
    title_label = tk.Label(center_frame, text="🔐 ورود به برنامه مهندسی کیاگسترش صنعت", 
                          font=("Tahoma", 20, "bold"), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"])
    title_label.pack(pady=(64, 8))
    subtitle_label = tk.Label(center_frame, text="برای ادامه، لطفاً وارد شوید", 
                              font=("Tahoma", 11), bg=theme_colors["bg_main"], fg=theme_colors["fg_secondary"])
    subtitle_label.pack(pady=(0, 24))
    
    # Login form container
    form_container = tk.Frame(center_frame, bg=theme_colors["bg_main"], relief=tk.RIDGE, bd=3)
    form_container.pack(padx=50, pady=20)
    
    # Form content
    form_frame = tk.Frame(form_container, bg=theme_colors["bg_main"])
    form_frame.pack(padx=44, pady=32)
    
    # Top icon
    icon_label = tk.Label(form_frame, text="🔒", font=("Tahoma", 28), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"])
    icon_label.pack(pady=(0, 10))
    
    # Username field
    username_label = tk.Label(form_frame, text="نام کاربری:", 
                             font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"])
    username_label.pack(pady=(0, 5))
    
    global username_entry
    username_entry = tk.Entry(form_frame, font=("Tahoma", 13), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                             insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=2,
                             justify="center", width=32)
    username_entry.pack(pady=(0, 16))
    
    def on_user_focus_in(_):
        try:
            username_entry.config(bg=theme_colors["bg_hover"])
        except Exception:
            pass
    def on_user_focus_out(_):
        try:
            username_entry.config(bg=theme_colors["bg_input"])
        except Exception:
            pass
    username_entry.bind("<FocusIn>", on_user_focus_in)
    username_entry.bind("<FocusOut>", on_user_focus_out)
    
    # Password field
    password_label = tk.Label(form_frame, text="رمز عبور:", 
                             font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"])
    password_label.pack(pady=(0, 5))
    
    # Password row (entry + toggle)
    password_row = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    password_row.pack(pady=(0, 16))
    
    global password_entry
    password_entry = tk.Entry(password_row, font=("Tahoma", 13), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                             insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=2,
                             justify="center", width=26, show="*")
    password_entry.pack(side=tk.LEFT)
    
    show_state = {"visible": False}
    def toggle_password():
        try:
            show_state["visible"] = not show_state["visible"]
            password_entry.config(show="" if show_state["visible"] else "*")
            toggle_btn.config(text=("🙈" if show_state["visible"] else "👁"))
        except Exception:
            pass
    toggle_btn = tk.Button(password_row, text="👁", command=toggle_password,
                           font=("Tahoma", 11), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"],
                           relief=tk.RAISED, bd=1, padx=8, pady=2,
                           activebackground=theme_colors["bg_hover"], activeforeground=theme_colors["fg_primary"])
    toggle_btn.pack(side=tk.LEFT, padx=(8, 0))
    
    def on_pass_focus_in(_):
        try:
            password_entry.config(bg=theme_colors["bg_hover"])
        except Exception:
            pass
    def on_pass_focus_out(_):
        try:
            password_entry.config(bg=theme_colors["bg_input"])
        except Exception:
            pass
    password_entry.bind("<FocusIn>", on_pass_focus_in)
    password_entry.bind("<FocusOut>", on_pass_focus_out)
    
    # Error label
    global error_label
    error_label = tk.Label(form_frame, text="", 
                          font=("Tahoma", 11), bg=theme_colors["bg_main"], fg=theme_colors["fg_error"])
    error_label.pack(pady=(0, 10))
    
    # Login button
    login_button = tk.Button(form_frame, text="ورود", command=validate_login,
                            font=("Tahoma", 14, "bold"), bg=theme_colors["btn_primary"], fg=theme_colors["btn_primary_text"],
                            relief=tk.RAISED, bd=2, padx=30, pady=10,
                            activebackground=theme_colors["btn_primary_hover"], activeforeground=theme_colors["btn_primary_text"])
    login_button.pack(pady=(4, 0))
    
    def on_btn_enter(_):
        try:
            login_button.config(bg=theme_colors["btn_primary_hover"])
        except Exception:
            pass
    def on_btn_leave(_):
        try:
            login_button.config(bg=theme_colors["btn_primary"])
        except Exception:
            pass
    login_button.bind("<Enter>", on_btn_enter)
    login_button.bind("<Leave>", on_btn_leave)
    
    # Helper note
    note_label = tk.Label(form_frame, text="اگر نام کاربری ندارید با مدیر سیستم تماس بگیرید.",
                          font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_secondary"])
    note_label.pack(pady=(12, 0))
    
    # Bind Enter key to both fields
    username_entry.bind('<Return>', lambda e: validate_login())
    password_entry.bind('<Return>', lambda e: validate_login())
    
    # Focus on username field
    username_entry.focus()

def validate_login():
    """Validate login credentials"""
    global is_logged_in, current_user, current_user_role, file_mb, db_mb, config_mb
    global username_entry, password_entry, error_label
    
    username = username_entry.get().strip()
    password = password_entry.get().strip()
    
    try:
        # Check if database connection exists
        if not mycursor or not mydb:
            error_label.config(text="خطا در اتصال به دیتابیس")
            return
            
        # Check credentials in database
        mycursor.execute("SELECT Username, Password, FullName, Role, IsActive FROM Users WHERE Username = %s", (username,))
        user_data = mycursor.fetchone()
        
        if user_data and user_data[1] == password and user_data[4]:  # Check password and active status
            global is_logged_in, current_user, current_user_role, login_time
            is_logged_in = True
            current_user = user_data[2]  # FullName
            current_user_role = user_data[3]  # Role
            login_time = datetime.now()  # Record login time
            
            # Enable menus
            file_mb.config(state=tk.NORMAL)
            db_mb.config(state=tk.NORMAL)
            
            # Enable config menu only for admin
            if current_user_role == 'admin':
                config_mb.config(state=tk.NORMAL)
            
            # Clear login form and show success message
            theme_colors = get_theme()
            for w in content_root.winfo_children():
                w.destroy()
            
            success_frame = tk.Frame(content_root, bg=theme_colors["bg_tertiary"])
            success_frame.pack(expand=True, fill=tk.BOTH)
            
            # Center container for success message
            center_container = tk.Frame(success_frame, bg=theme_colors["bg_tertiary"])
            center_container.pack(expand=True)
            
            # Main success card with shadow effect
            success_card = tk.Frame(center_container, bg=theme_colors["bg_card"], relief=tk.RAISED, bd=3)
            success_card.pack(pady=50, padx=100)
            
            # Inner card for better spacing
            inner_card = tk.Frame(success_card, bg=theme_colors["bg_card"])
            inner_card.pack(padx=40, pady=30)
            
            title_label = tk.Label(inner_card, text="ورود موفقیت‌آمیز!", 
                                 font=("Tahoma", 20, "bold"), bg=theme_colors["bg_card"], fg=theme_colors["fg_success"])
            title_label.pack(pady=(0, 15))
            
            # Welcome message
            welcome_text = f"خوش آمدید {user_data[2]}"  # FullName
            welcome_label = tk.Label(inner_card, text=welcome_text, 
                                   font=("Tahoma", 16), bg=theme_colors["bg_card"], fg=theme_colors["fg_primary"])
            welcome_label.pack(pady=(0, 10))
            
            # عناصر اضافی پس از خوش‌آمد حذف شدند (پیام مختصر بماند)
            
            # Auto-hide success message after 3 seconds
            def hide_success_message():
                """Hide success message and show home screen"""
                try:
                    for w in content_root.winfo_children():
                        w.destroy()
                    # نمایش تسک بار و به‌روزرسانی آن
                    if status_bar:
                        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
                    update_status_bar()
                    show_home()
                except Exception:
                    pass
            
            # Schedule the message to disappear after 3 seconds
            root.after(3000, hide_success_message)
        else:
            error_label.config(text="نام کاربری یا رمز عبور اشتباه است")
            password_entry.delete(0, tk.END)
            username_entry.focus()
            
    except Exception as e:
        error_label.config(text="خطا در اتصال به دیتابیس")
        password_entry.delete(0, tk.END)
        username_entry.focus()

def show_loading_screen():
    """نمایش صفحه لودینگ زیبا مثل فتوشاپ"""
    theme_colors = get_theme()
    
    # پاک کردن محتوای قبلی
    for w in content_root.winfo_children():
        w.destroy()
    
    # ایجاد فریم اصلی لودینگ
    loading_frame = tk.Frame(content_root, bg=theme_colors["bg_tertiary"])
    loading_frame.pack(expand=True, fill=tk.BOTH)
    
    # فریم مرکزی برای لودینگ
    center_frame = tk.Frame(loading_frame, bg=theme_colors["bg_tertiary"])
    center_frame.pack(expand=True)
    
    # کارت لودینگ با سایه
    loading_card = tk.Frame(center_frame, bg=theme_colors["bg_card"], relief=tk.RIDGE, bd=3)
    loading_card.pack(pady=50, padx=100)
    
    # فریم داخلی
    inner_frame = tk.Frame(loading_card, bg=theme_colors["bg_card"])
    inner_frame.pack(padx=48, pady=36)
    
    # هدر عنوان
    title_label = tk.Label(inner_frame, text="مهندسی کیاگسترش صنعت", 
                           font=("Tahoma", 18, "bold"), bg=theme_colors["bg_card"], fg=theme_colors["fg_primary"])
    title_label.pack(pady=(0, 8))
    subtitle_label = tk.Label(inner_frame, text="در حال بارگذاری محیط کار...", 
                              font=("Tahoma", 11), bg=theme_colors["bg_card"], fg=theme_colors["fg_secondary"])
    subtitle_label.pack(pady=(0, 16))

    # آیکون لودینگ (اسپینر روی Canvas)
    spinner_frame = tk.Frame(inner_frame, bg=theme_colors["bg_card"])
    spinner_frame.pack(pady=(0, 20))
    spinner_canvas = tk.Canvas(spinner_frame, width=86, height=86, bg=theme_colors["bg_card"], highlightthickness=0)
    spinner_canvas.pack()
    # آرک چرخان
    arc = spinner_canvas.create_arc(10, 10, 76, 76, start=0, extent=300, style=tk.ARC, outline=theme_colors["fg_info"], width=5)
    arc_trail = spinner_canvas.create_arc(16, 16, 70, 70, start=180, extent=270, style=tk.ARC, outline=theme_colors["fg_info"], width=2)

    # انیمیشن چرخش نرم
    rotation_state = {"angle": 0}
    def animate_spinner():
        try:
            rotation_state["angle"] = (rotation_state["angle"] + 6) % 360
            spinner_canvas.itemconfigure(arc, start=rotation_state["angle"])
            spinner_canvas.itemconfigure(arc_trail, start=(rotation_state["angle"] + 140) % 360)
            root.after(16, animate_spinner)
        except Exception:
            pass
    root.after(50, animate_spinner)
    
    # متن لودینگ
    loading_text = tk.Label(inner_frame, text="در حال بارگذاری...", 
                           font=("Tahoma", 13, "bold"), bg=theme_colors["bg_card"], fg=theme_colors["fg_info"])
    loading_text.pack(pady=(0, 12))
    
    # نوار پیشرفت
    progress_frame = tk.Frame(inner_frame, bg=theme_colors["bg_card"])
    progress_frame.pack(fill=tk.X, pady=(0, 10))
    
    # نوار پیشرفت
    progress_bar = tk.Frame(progress_frame, bg=theme_colors["bg_tertiary"], height=6)
    progress_bar.pack(fill=tk.X)
    
    # نوار پیشرفت داخلی (انیمیشن)
    progress_fill = tk.Frame(progress_bar, bg=theme_colors["fg_info"], height=6)
    progress_fill.pack(side=tk.LEFT, fill=tk.Y)
    # افکت شاین ساده
    shine = tk.Frame(progress_bar, bg=theme_colors["fg_info"], height=6, width=30)
    shine.place(x=-40, y=0)
    
    # متن وضعیت
    status_text = tk.Label(inner_frame, text="آماده‌سازی سیستم...", 
                          font=("Tahoma", 11), bg=theme_colors["bg_card"], fg=theme_colors["fg_secondary"])
    status_text.pack()
    
    # انیمیشن نوار پیشرفت
    def animate_progress():
        """انیمیشن نوار پیشرفت"""
        try:
            # تغییر عرض نوار پیشرفت
            bar_width = progress_bar.winfo_width() or 280
            target_width = int(min(360, max(220, bar_width * 0.85)))
            current_width = progress_fill.winfo_width()
            if current_width < target_width:
                progress_fill.config(width=current_width + 3)
                # افکت شاین در حال حرکت
                try:
                    current_x = shine.winfo_x()
                    new_x = current_x + 10 if current_x < target_width else -40
                    shine.place(x=new_x, y=0)
                except Exception:
                    pass
                # تغییر متن وضعیت بر اساس پیشرفت
                progress_percent = (current_width / max(1, target_width)) * 100
                if progress_percent < 25:
                    status_text.config(text="بارگذاری ماژول‌ها...")
                elif progress_percent < 50:
                    status_text.config(text="اتصال به دیتابیس...")
                elif progress_percent < 75:
                    status_text.config(text="آماده‌سازی رابط کاربری...")
                else:
                    status_text.config(text="تقریباً آماده...")
                root.after(30, animate_progress)
            else:
                # پس از تکمیل لودینگ، به صفحه اصلی برو
                status_text.config(text="✅ آماده!")
                root.after(500, show_home)
        except Exception:
            # در صورت خطا، مستقیماً به صفحه اصلی برو
            root.after(1000, show_home)
    
    # شروع انیمیشن
    root.after(120, animate_progress)

def show_home():
    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()
    
    global is_logged_in
    theme_colors = get_theme()
    if not is_logged_in:
        show_login_screen()
    else:
        # نمایش تسک بار در صفحه اصلی
        if status_bar:
            status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        update_watermark_overlay()
        # صفحه اصلی: محتوای خالی برای شروع کار
        empty = tk.Frame(content_root, bg=theme_colors["bg_main"])
        empty.pack(expand=True, fill=tk.BOTH)
        
        # افزودن تصویر پس‌زمینه کمرنگ در مرکز صفحه
        bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
        if bg_image:
            bg_label = tk.Label(empty, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
            bg_label.image = bg_image  # نگه داشتن رفرنس تصویر
            bg_label.place(relx=0.5, rely=0.5, anchor="center")

def generate_encryption_key():
    salt = b'farbod_ps_salt_2024'
    password = b'farbod_ps_machine_management'
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password))
    return key

def encrypt_data(data):
    """Encrypt data using Fernet encryption"""
    try:
        key = generate_encryption_key()
        f = Fernet(key)
        # Convert data to bytes if it's a string
        if isinstance(data, str):
            data_bytes = data.encode('utf-8')
        else:
            data_bytes = pickle.dumps(data)
        encrypted_data = f.encrypt(data_bytes)
        return encrypted_data
    except Exception as e:
        print(f"Encryption error: {e}")
        return None

def decrypt_data(encrypted_data):
    """Decrypt data using Fernet decryption"""
    try:
        key = generate_encryption_key()
        f = Fernet(key)
        decrypted_data = f.decrypt(encrypted_data)
        # Try to load as pickle first, then as string
        try:
            return pickle.loads(decrypted_data)
        except:
            return decrypted_data.decode('utf-8')
    except Exception as e:
        print(f"Decryption error: {e}")
        return None

def save_encrypted_config(config_data):
    """Save database configuration to encrypted binary file"""
    try:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db_config.bin')
        encrypted_data = encrypt_data(config_data)
        if encrypted_data:
            with open(config_path, 'wb') as f:
                f.write(encrypted_data)
            return True
    except Exception as e:
        print(f"Error saving encrypted config: {e}")
    return False

def load_encrypted_config():
    """Load database configuration from encrypted binary file"""
    try:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db_config.bin')
        if os.path.exists(config_path):
            with open(config_path, 'rb') as f:
                encrypted_data = f.read()
            decrypted_data = decrypt_data(encrypted_data)
            if decrypted_data:
                return decrypted_data
    except Exception as e:
        print(f"Error loading encrypted config: {e}")
    return None

def load_db_config():
    """Load DB config from encrypted binary file if available, otherwise from JSON, otherwise defaults."""
    # First try to load from encrypted binary file
    encrypted_config = load_encrypted_config()
    if encrypted_config:
        return encrypted_config
    
    # Fallback to JSON file if binary file doesn't exist
    try:
        cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db_config.json')
        if os.path.exists(cfg_path):
            with open(cfg_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Normalize and provide defaults
                host = data.get('host', 'localhost') or 'localhost'
                user = data.get('user', 'root') or 'root'
                password = data.get('password', '') or ''
                database = data.get('database', 'car_management') or 'car_management'
                port = data.get('port', 1433)
                try:
                    port = int(port) if port else 1433
                except Exception:
                    port = 1433
                config_data = {
                    'host': host,
                    'user': user,
                    'password': password,
                    'port': port,
                    'database': database,
                }
                # Save to encrypted binary file for future use
                save_encrypted_config(config_data)
                return config_data
    except Exception:
        pass
    
    # Default configuration
    return {
        'host': 'localhost',
        'user': 'sa',
        'password': '',
        'port': 1433,
        'database': 'car_management',
    }

def save_db_config(cfg):
    """Persist DB config to encrypted binary file and JSON backup."""
    try:
        to_save = {
            'host': cfg.get('host', 'localhost'),
            'user': cfg.get('user', 'root'),
            'password': cfg.get('password', ''),
            'port': int(cfg.get('port', 1433) or 1433),
            'database': cfg.get('database', 'car_management'),
        }
        
        # Save to encrypted binary file (primary storage)
        save_encrypted_config(to_save)
        
        # Also save to JSON as backup
        cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db_config.json')
        with open(cfg_path, 'w', encoding='utf-8') as f:
            json.dump(to_save, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

DB_CONFIG = load_db_config()

def _ensure_database_exists(cfg):
    """فقط برای دیتابیس محلی (localhost) سعی می‌کند دیتابیس را ایجاد کند"""
    try:
        server = cfg.get('host', 'localhost')
        # فقط برای localhost یا 127.0.0.1 سعی در ایجاد دیتابیس کنیم
        if server not in ('localhost', '127.0.0.1', '.', '(local)'):
            # برای دیتابیس خارجی، فقط اتصال را تست می‌کنیم
            return
        
        instance = cfg.get('instance', '')
        user = cfg.get('user', '')
        password = cfg.get('password', '')
        port = cfg.get('port', 1433)
        driver = cfg.get('driver', 'ODBC Driver 17 for SQL Server')
        # ساخت server string
        if instance:
            server_str = f"{server}\\{instance}"
        else:
            server_str = f"{server},{port}"
        # ساخت connection string ساده و صحیح (بدون فاصله اضافی)
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server_str};"
            f"DATABASE=master;"
            f"UID={user};"
            f"PWD={password};"
            "TrustServerCertificate=yes;"
            "Encrypt=no"
        )
        # استفاده از timeout فقط در pyodbc.connect (بدون semicolon اضافی)
        conn = pyodbc.connect(conn_str, timeout=60)
        cur = conn.cursor()
        db_name = cfg.get('database', 'car_management')
        cur.execute(
            "IF DB_ID(?) IS NULL EXEC('CREATE DATABASE [' + ? + ']')",
            (db_name, db_name)
        )
        conn.commit()
        try:
            cur.close()
        except Exception:
            pass
        conn.close()
    except Exception:
        # برای دیتابیس خارجی، خطا را نادیده می‌گیریم
        pass

def _ensure_tables_exist(active_cursor):
    try:
        # Machines
        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'Machines')
            BEGIN
                CREATE TABLE dbo.Machines (
                    Ma_Code INT NOT NULL DEFAULT 0,
                    Ma_Name VARCHAR(30) NOT NULL,
                    Ma_Usage VARCHAR(30) NOT NULL,
                    Ma_Brand VARCHAR(30) NOT NULL,
                    Ma_Model VARCHAR(20) NOT NULL,
                    Ma_Origin VARCHAR(20) NOT NULL,
                    Ma_WGP VARCHAR(20) NOT NULL,
                    Ma_MYear INT,
                    Ma_DepFact INT,
                    Ma_IPlace VARCHAR(30),
                    Ma_IDate VARCHAR(10),
                    Ma_PKwH REAL,
                    Ma_PKwL REAL,
                    Ma_WM3H REAL,
                    Ma_WM3L REAL,
                    Ma_GM3H REAL,
                    Ma_GM3L REAL,
                    Ma_DocsPath VARCHAR(60),
                    Ma_WkHour REAL,
                    Ma_WkCount REAL,
                    Ma_WkTag1 INT,
                    Ma_WkTag2 INT,
                    Ma_Note VARCHAR(60),
                    Ma_RS1 VARCHAR(30),
                    Ma_RS2 VARCHAR(30),
                    Ma_RS3 VARCHAR(30),
                    Ma_RN1 REAL,
                    Ma_RN2 REAL,
                    Ma_RN3 REAL
                )
            END
            """
        )
        # indexes for Machines
        active_cursor.execute(
            "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_machines_code' AND object_id=OBJECT_ID('dbo.Machines')) CREATE INDEX idx_machines_code ON dbo.Machines (Ma_Code)"
        )
        for col in ["Ma_Name", "Ma_Brand", "Ma_Origin", "Ma_WGP"]:
            idx_name = f"idx_machines_{col.lower()}"
            active_cursor.execute(
                f"IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='{idx_name}' AND object_id=OBJECT_ID('dbo.Machines')) CREATE INDEX {idx_name} ON dbo.Machines ({col})"
            )

        # Technicians
        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'Technicians')
            BEGIN
                CREATE TABLE dbo.Technicians (
                    Te_Code INT NOT NULL DEFAULT 0,
                    Te_Name VARCHAR(30) NOT NULL,
                    Te_Expertise VARCHAR(30) NOT NULL,
                    Te_Group VARCHAR(30) NOT NULL,
                    Te_EYear INT,
                    Te_Rank INT,
                    Te_SDone INT,
                    Te_Failed INT,
                    Te_Note VARCHAR(60),
                    Te_DocFolder VARCHAR(60),
                    Te_RS1 VARCHAR(30),
                    Te_RS2 VARCHAR(30),
                    Te_RN1 REAL,
                    Te_RN2 REAL
                )
            END
            """
        )
        active_cursor.execute(
            "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_technicians_code' AND object_id=OBJECT_ID('dbo.Technicians')) CREATE INDEX idx_technicians_code ON dbo.Technicians (Te_Code)"
        )
        for col in ["Te_Name", "Te_Expertise", "Te_Group", "Te_EYear"]:
            idx_name = f"idx_technicians_{col.lower()}"
            active_cursor.execute(
                f"IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='{idx_name}' AND object_id=OBJECT_ID('dbo.Technicians')) CREATE INDEX {idx_name} ON dbo.Technicians ({col})"
            )

        # Materials
        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'Materials')
            BEGIN
                CREATE TABLE dbo.Materials (
                    Mt_Code INT NOT NULL DEFAULT 0,
                    Mt_Name VARCHAR(30) NOT NULL,
                    Mt_Usage VARCHAR(30) NOT NULL,
                    Mt_Unit VARCHAR(30) NOT NULL,
                    Mt_InStack INT,
                    Mt_Limit INT,
                    Mt_Suplier VARCHAR(30),
                    Mt_LastPrice INT,
                    Mt_RS1 VARCHAR(30),
                    Mt_RS2 VARCHAR(30),
                    Mt_RN1 REAL,
                    Mt_RN2 REAL
                )
            END
            """
        )
        active_cursor.execute(
            "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_materials_code' AND object_id=OBJECT_ID('dbo.Materials')) CREATE INDEX idx_materials_code ON dbo.Materials (Mt_Code)"
        )
        for col in ["Mt_Name", "Mt_Usage", "Mt_Unit", "Mt_Suplier"]:
            idx_name = f"idx_materials_{col.lower()}"
            active_cursor.execute(
                f"IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='{idx_name}' AND object_id=OBJECT_ID('dbo.Materials')) CREATE INDEX {idx_name} ON dbo.Materials ({col})"
            )

        # PServices
        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PServices')
            BEGIN
                CREATE TABLE dbo.PServices (
                    Ps_Code INT NOT NULL DEFAULT 0,
                    Ps_MacCode VARCHAR(30) NOT NULL,
                    Ps_Desc VARCHAR(60) NOT NULL,
                    Ps_CCycle INT,
                    Ps_WCycle INT,
                    Ps_EsTime INT,
                    Ps_Mat1 INT,
                    Ps_MatQ1 INT,
                    Ps_Mat2 INT,
                    Ps_MatQ2 INT,
                    Ps_Mat3 INT,
                    Ps_MatQ3 INT,
                    Ps_Mat4 INT,
                    Ps_MatQ4 INT,
                    Ps_LastCycle BIGINT,
                    Ps_LastWork BIGINT,
                    Ps_CuCycle BIGINT,
                    Ps_CuWork BIGINT,
                    Ps_RS1 VARCHAR(30),
                    Ps_RS2 VARCHAR(30),
                    Ps_RN1 REAL,
                    Ps_RN2 REAL
                )
            END
            """
        )
        active_cursor.execute(
            "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_pservices_code' AND object_id=OBJECT_ID('dbo.PServices')) CREATE INDEX idx_pservices_code ON dbo.PServices (Ps_Code)"
        )

        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'Pause')
            BEGIN
                CREATE TABLE dbo.Pause (
                    Pa_Code INT NOT NULL DEFAULT 0,
                    Pa_MacCode INT,
                    Pa_Desc VARCHAR(60),
                    Pa_Importance INT
                )
            END
            """
        )
        active_cursor.execute(
            "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_pause_code' AND object_id=OBJECT_ID('dbo.Pause')) CREATE INDEX idx_pause_code ON dbo.Pause (Pa_Code)"
        )

        # Users
        active_cursor.execute(
            """
            IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'Users')
            BEGIN
                CREATE TABLE dbo.Users (
                    User_ID INT IDENTITY(1,1) PRIMARY KEY,
                    Username VARCHAR(50) NOT NULL UNIQUE,
                    Password VARCHAR(100) NOT NULL,
                    FullName VARCHAR(100) NOT NULL,
                    Role VARCHAR(20) NOT NULL DEFAULT 'user',
                    IsActive BIT DEFAULT 1,
                    CreatedDate DATETIME2 DEFAULT SYSUTCDATETIME(),
                    CreatedBy VARCHAR(50)
                )
            END
            """
        )
        # default admin
        active_cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE Username = 'admin'")
        row = active_cursor.fetchone()
        if row and row[0] == 0:
            active_cursor.execute(
                "INSERT INTO dbo.Users (Username, Password, FullName, Role, CreatedBy) VALUES (?, ?, ?, ?, ?)",
                ('admin', '110110', 'مدیر سیستم', 'admin', 'system')
            )
    except Exception:
        pass

def connect_db(cfg=None, show_messages=True):
    global mydb, mycursor
    try:
        if cfg is None:
            cfg = DB_CONFIG
        # ensure port is int
        if 'port' in cfg and isinstance(cfg['port'], str):
            try:
                cfg['port'] = int(cfg['port']) if cfg['port'] else 1433
            except Exception:
                cfg['port'] = 1433
        # Ensure database exists before connecting to it (only for local databases)
        # برای دیتابیس خارجی، این تابع کاری نمی‌کند
        _ensure_database_exists(cfg)
        # Connect to SQL Server
        server = cfg.get('host', 'localhost')
        instance = cfg.get('instance', '')
        user = cfg.get('user', '')
        password = cfg.get('password', '')
        port = cfg.get('port', 1433)
        database = cfg.get('database', 'car_management')
        driver = cfg.get('driver', 'ODBC Driver 17 for SQL Server')
        # ساخت server string
        if instance:
            server_str = f"{server}\\{instance}"
        else:
            server_str = f"{server},{port}"
        
        # ساخت connection string ساده و صحیح (بدون فاصله اضافی)
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server_str};"
            f"DATABASE={database};"
            f"UID={user};"
            f"PWD={password};"
            "TrustServerCertificate=yes;"
            "Encrypt=no"
        )
        # استفاده از timeout فقط در pyodbc.connect (بدون semicolon اضافی)
        mydb = pyodbc.connect(conn_str, timeout=60)
        base_cursor = mydb.cursor()

        # Wrap cursor to translate %s -> ? for existing code
        class _CompatCursor:
            def __init__(self, inner):
                self._inner = inner
            def execute(self, query, params=None):
                if isinstance(query, str):
                    q = query.replace('%s', '?')
                else:
                    q = query
                if params is not None:
                    return self._inner.execute(q, params)
                return self._inner.execute(q)
            def executemany(self, query, seq_of_params):
                q = query.replace('%s', '?') if isinstance(query, str) else query
                return self._inner.executemany(q, seq_of_params)
            def fetchone(self):
                return self._inner.fetchone()
            def fetchall(self):
                return self._inner.fetchall()
            def __getattr__(self, name):
                return getattr(self._inner, name)

        mycursor = _CompatCursor(base_cursor)
        # Ensure required tables exist (only if we have permissions)
        # برای دیتابیس خارجی، اگر مجوز نداشته باشیم، خطا را نادیده می‌گیریم
        try:
            _ensure_tables_exist(mycursor)
            mydb.commit()
        except Exception as table_error:
            # اگر خطا در ایجاد جداول رخ داد، فقط لاگ می‌کنیم اما اتصال را حفظ می‌کنیم
            # این برای دیتابیس‌های خارجی که جداول از قبل وجود دارند مفید است
            try:
                mydb.commit()
            except Exception:
                pass
        if show_messages:
            messagebox.showinfo("اتصال موفق", "اتصال به دیتابیس برقرار شد")
        return True
    except pyodbc.Error as e:
        mydb = None
        mycursor = None
        if show_messages:
            error_msg = str(e)
            # تشخیص نوع خطا و ارائه راهنمایی مناسب
            error_lower = error_msg.lower()
            tips = "\n\nراهنمایی:\n"
            
            if "timeout" in error_lower or "258" in error_msg:
                tips += "⚠️ مشکل Timeout:\n"
                tips += "1. بررسی کنید سرور دیتابیس در دسترس باشد (ping تست کنید)\n"
                tips += "2. بررسی کنید پورت 1433 باز باشد\n"
                tips += "3. بررسی کنید فایروال Windows پورت را مسدود نکرده باشد\n"
                tips += "4. اگر از VPN استفاده می‌کنید، اتصال را بررسی کنید\n"
            elif "login" in error_lower or "authentication" in error_lower:
                tips += "⚠️ مشکل احراز هویت:\n"
                tips += "1. بررسی کنید نام کاربری و رمز عبور صحیح باشد\n"
                tips += "2. بررسی کنید SQL Server Authentication فعال باشد\n"
            elif "invalid connection" in error_lower:
                tips += "⚠️ مشکل در تنظیمات اتصال:\n"
                tips += "1. بررسی کنید آدرس سرور صحیح باشد\n"
                tips += "2. بررسی کنید پورت صحیح باشد (معمولاً 1433)\n"
                tips += "3. اگر از instance استفاده می‌کنید، فرمت صحیح است\n"
            else:
                tips += "1. بررسی کنید SQL Server در حال اجرا باشد\n"
                tips += "2. بررسی کنید آدرس سرور و پورت صحیح باشد\n"
                tips += "3. بررسی کنید فایروال پورت 1433 را مسدود نکرده باشد\n"
                tips += "4. بررسی کنید SQL Server remote connections را فعال کرده باشد\n"
            
            tips += "\n5. از مسیر فایل > تنظیمات دیتابیس، اطلاعات اتصال را بررسی کنید"
            messagebox.showerror("خطا در اتصال به دیتابیس", f"اتصال به دیتابیس برقرار نشد:\n\n{error_msg}{tips}")
        return False
    except Exception as e:
        mydb = None
        mycursor = None
        if show_messages:
            error_msg = str(e)
            tips = "\n\nراهنمایی:\n"
            tips += "1. بررسی کنید SQL Server در حال اجرا باشد\n"
            tips += "2. بررسی کنید آدرس سرور و پورت صحیح باشد\n"
            tips += "3. بررسی کنید فایروال پورت 1433 را مسدود نکرده باشد\n"
            tips += "4. بررسی کنید SQL Server remote connections را فعال کرده باشد\n"
            tips += "5. از مسیر فایل > تنظیمات دیتابیس، اطلاعات اتصال را بررسی کنید"
            messagebox.showerror("خطا در اتصال به دیتابیس", f"اتصال به دیتابیس برقرار نشد:\n\n{error_msg}{tips}")
        return False

# Deprecated hardcoded connection removed; dynamic connection will be established at runtime
mydb = None
mycursor = None
# Keep last loaded config in memory
# db_config = load_db_config() # This line is removed as per the edit hint


def exit_program():
    if messagebox.askokcancel("خروج", "آیا مطمئن هستید که می‌خواهید از برنامه خارج شوید؟"):
        root.quit()

# Settings dialog for DB connection
# حذف شد: استفاده از DB_CONFIG ثابت برای اتصال دیتابیس


def print_to_printer(text_content, document_title="سند"):

    try:
        default_printer = win32print.GetDefaultPrinter()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as temp_file:
            temp_file.write(text_content)
            temp_file_path = temp_file.name
        
        try:
            win32api.ShellExecute(0, "print", temp_file_path, None, ".", 0)
            messagebox.showinfo("موفقیت", f"سند '{document_title}' برای چاپ ارسال شد")
        except Exception as e:
            try:
                os.startfile(temp_file_path, "print")
                messagebox.showinfo("موفقیت", f"سند '{document_title}' برای چاپ ارسال شد")
            except Exception as e2:
                try:
                    os.system(f'notepad /p "{temp_file_path}"')
                    messagebox.showinfo("موفقیت", f"سند '{document_title}' برای چاپ ارسال شد")
                except Exception as e3:
                    messagebox.showerror("خطا", f"خطا در چاپ: {str(e3)}")
        finally:
            try:
                os.unlink(temp_file_path)
            except:
                pass
                
    except Exception as e:
        messagebox.showerror("خطا", f"خطا در آماده‌سازی چاپ: {str(e)}")

def create_table_from_data(table_data):

    try:
        from reportlab.platypus import Table, TableStyle, Spacer
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        
        if not table_data or len(table_data) < 2:
            return Spacer(1, 10)
        
        shaped_data = []
        for row in table_data:
            shaped_row = [format_persian_text(cell) for cell in row]
            shaped_data.append(shaped_row)

        num_cols = max(len(row) for row in table_data)
        col_widths = []
        
        for col in range(num_cols):
            max_width = 0
            for row in table_data:
                if col < len(row):
                    cell_text = str(row[col]).strip()
                    estimated_width = len(cell_text) * 0.15 * inch
                    max_width = max(max_width, estimated_width)

            col_widths.append(max(1*inch, min(max_width, 3*inch)))
        
        table = Table(shaped_data, colWidths=col_widths, hAlign='RIGHT')
        font_name = get_pdf_font_name()
        
        table_style = [
            ('FONTNAME', (0, 0), (-1, -1), font_name),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5e7eb')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#94a3b8')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]
        
        for col in range(1, num_cols):
            table_style.append(('LINEBEFORE', (col, 0), (col, -1), 1, colors.HexColor('#cbd5e1')))
        
        table.setStyle(TableStyle(table_style))
        
        return table
        
    except Exception:
        from reportlab.platypus import Spacer
        return Spacer(1, 10)

def open_machine_preview():
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    global current_filters
    current_filters = {}
    theme_colors = get_theme()

    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="🗂️ پیش‌نمایش رکوردها", font=("Tahoma", 12), 
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), 
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def prompt_code_and_edit():
        top = tk.Toplevel(root)
        top.title("ویرایش رکورد")
        top.geometry("260x120")
        top.configure(bg=theme_colors["bg_main"])
        tk.Label(top, text="کد رکورد:", font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(pady=(10, 4))
        code_entry = tk.Entry(top, font=("Tahoma", 10), justify="right", bg=theme_colors["bg_input"], fg=theme_colors["fg_input"])
        code_entry.pack(pady=4)
        def go():
            code = code_entry.get().strip()
            top.destroy()
            open_machine_database()
            try:
                entries_ref = entries_ref # در این scope نداریم؛ فقط فرم را باز می‌کنیم و کاربر خودش وارد کند
            except Exception:
                pass
        tk.Button(top, text="تأیید", command=go, font=("Tahoma", 9, "bold"), 
                 bg=theme_colors["btn_success"], fg="#ffffff").pack(pady=6)

    def prompt_code_and_delete():
        top = tk.Toplevel(root)
        top.title("حذف رکورد")
        top.geometry("260x120")
        top.configure(bg=theme_colors["bg_main"])
        tk.Label(top, text="کد رکورد:", font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(pady=(10, 4))
        code_entry = tk.Entry(top, font=("Tahoma", 10), justify="right", bg=theme_colors["bg_input"], fg=theme_colors["fg_input"])
        code_entry.pack(pady=4)
        def go():
            code = code_entry.get().strip()
            top.destroy()
            try:
                mycursor.execute("SELECT Ma_Name FROM Machines WHERE Ma_Code=%s", (code,))
                r = mycursor.fetchone()
                if not r:
                    messagebox.showwarning("هشدار", "رکوردی با این کد یافت نشد")
                    return
                name = r[0] or "نامشخص"
                if messagebox.askyesno("تأیید حذف", f"حذف رکورد '{name}' با کد {code}؟"):
                    mycursor.execute("DELETE FROM Machines WHERE Ma_Code=%s", (code,))
                    mydb.commit()
                    messagebox.showinfo("موفقیت", "حذف شد")
                    open_machine_preview()
            except Exception as e:
                messagebox.showerror("خطا", str(e))
        tk.Button(top, text="حذف", fg="#ffffff", bg=theme_colors["btn_danger"], command=go, font=("Tahoma", 9, "bold")).pack(pady=6)

    add_btn = tk.Button(right_group, text="➕ اضافه کردن", command=open_machine_database,
                        font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=10, pady=4,
                        activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    add_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def edit_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک رکورد را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Ma_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد رکورد نامعتبر است")
                return
            open_machine_database(prefill_code=code, is_edit=True)
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def delete_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک رکورد را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Ma_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد رکورد نامعتبر است")
                return
            try:
                mycursor.execute("SELECT Ma_Name FROM Machines WHERE Ma_Code=%s", (code,))
                r = mycursor.fetchone()
                machine_name = r[0] if r and r[0] else "نامشخص"
            except Exception:
                machine_name = "نامشخص"
            if messagebox.askyesno("تأیید حذف", f"حذف رکورد '{machine_name}' با کد {code}؟"):
                mycursor.execute("DELETE FROM Machines WHERE Ma_Code=%s", (code,))
                mydb.commit()
                messagebox.showinfo("موفقیت", "حذف شد")
                load_data()
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def show_filter_dialog():
        filter_window = tk.Toplevel(root)
        filter_window.title("فیلتر رکوردها")
        filter_window.geometry("400x300")
        filter_window.configure(bg=theme_colors["bg_main"])
        filter_window.resizable(False, False)
        
        filter_window.transient(root)
        filter_window.grab_set()
        
        title_label = tk.Label(filter_window, text="🔍 فیلتر رکوردها", 
                              font=("Tahoma", 12), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"], padx=10, pady=4)
        title_label.pack()
        
        fields_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        fields_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        
        filter_entries = {}
        filter_fields = [
            ("Ma_Name", "نام"),
            ("Ma_Brand", "برند"), 
            ("Ma_WGP", "گروه کاری"),
            ("Ma_Origin", "کشور سازنده")
        ]
        
        for field_name, persian_label in filter_fields:
            field_frame = tk.Frame(fields_frame, bg=theme_colors["bg_main"])
            field_frame.pack(fill=tk.X, pady=8)
            
            label = tk.Label(field_frame, text=persian_label, font=("Tahoma", 10), 
                           bg=theme_colors["bg_main"], fg=theme_colors["fg_label"], anchor="e", width=12)
            label.pack(side=tk.RIGHT, padx=(0, 8))
            
            entry = tk.Entry(field_frame, font=("Tahoma", 10), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                           insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                           justify="right", highlightthickness=1, highlightbackground=theme_colors["border"])
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            
            filter_entries[field_name] = entry
        
        buttons_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        buttons_frame.pack(fill=tk.X, padx=20, pady=20)
        
        def apply_filter():
            filters = {}
            for field_name, entry in filter_entries.items():
                value = entry.get().strip()
                if value:
                    normalized_value = normalize_filter_value(value)
                    filters[field_name] = normalized_value
            
            global current_filters
            current_filters = filters
            
            load_data()
            filter_window.destroy()
            
            if filters:
                messagebox.showinfo("فیلتر", f"فیلتر اعمال شد. {len(filters)} فیلد فعال است.")
            else:
                messagebox.showinfo("فیلتر", "هیچ فیلتری وارد نشده است.")
        
        def clear_filter():
            for entry in filter_entries.values():
                entry.delete(0, tk.END)
            
            global current_filters
            current_filters = {}
            
            load_data()
            filter_window.destroy()
            messagebox.showinfo("فیلتر", "فیلتر پاک شد.")
        
        apply_btn = tk.Button(buttons_frame, text="اعمال فیلتر", command=apply_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
        apply_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        clear_btn = tk.Button(buttons_frame, text="پاک کردن", command=clear_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        clear_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        cancel_btn = tk.Button(buttons_frame, text="انصراف", command=filter_window.destroy,
                              font=("Tahoma", 10, "bold"), bg=theme_colors["btn_secondary"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=12, pady=4,
                              activebackground="#9ca3af", activeforeground="#ffffff")
        cancel_btn.pack(side=tk.LEFT)


    filter_btn = tk.Button(right_group, text="🔍 فیلتر", command=show_filter_dialog,
                           font=("Tahoma", 10, "bold"), bg="#7c3aed", fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=4,
                           activebackground="#8b5cf6", activeforeground="#ffffff")
    filter_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def run_print_preview():
        try:
            run_print1(db_config=DB_CONFIG)
        except Exception as e:
            messagebox.showerror("خطا", f"اجرا نشد:\n{str(e)}")

    print_btn = tk.Button(right_group, text="🖨️ چاپ لیست", command=run_print_preview,
                          font=("Tahoma", 10, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=10, pady=4,
                          activebackground="#06b6d4", activeforeground="#ffffff")
    print_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # افزودن تصویر پس‌زمینه کمرنگ در مرکز صفحه
    bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
    if bg_image:
        bg_label = tk.Label(container, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
        bg_label.image = bg_image  # نگه داشتن رفرنس تصویر
        bg_label.place(relx=0.5, rely=0.5, anchor="center")
        bg_label.lower()  # قرار دادن در پشت سایر ویجت‌ها

    style = ttk.Style(root)
    try:
        style.theme_use(style.theme_use())
    except Exception:
        pass
    style.configure('Treeview', font=('Tahoma', 10))
    style.configure('Treeview.Heading', font=('Tahoma', 10), padding=(4, 8))
    style.layout('NoHead.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    columns_db = [
        'Ma_Code','Ma_Name','Ma_Usage','Ma_Brand','Ma_Model','Ma_Origin',
        'Ma_WGP','Ma_MYear','Ma_DepFact','Ma_IPlace','Ma_IDate',
        'Ma_PKwH','Ma_PKwL','Ma_WM3H','Ma_WM3L','Ma_GM3H','Ma_GM3L',
        'Ma_DocsPath','Ma_WkHour','Ma_WkCount','Ma_WkTag1','Ma_WkTag2','Ma_Note'
    ]

    columns_fa = [
        'کد','نام','کاربری','برند','مدل','کشور سازنده',
        'گروه کاری','سال ساخت','ضریب استهلاک','محل نصب','تاریخ نصب',
        'کیلووات مصرفی\nدر حال کار','کیلووات مصرفی\nدر حال توقف','آب مصرفی\nدر حالت کار','آب مصرفی\nدر حالت توقف','گاز مصرفی\nدر حال کار','گاز مصرفی\nدر حالت توقف',
        'مسیر نگهداری\nمستندات','ساعت کارکرد','کنتور کارکرد','شناسه یک','شناسه دو','توضیحات'
    ]

    columns_db_display = list(reversed(columns_db))
    columns_fa_display = list(reversed(columns_fa))

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    xscroll = tk.Scrollbar(tree_frame, orient="horizontal")

    header_canvas = tk.Canvas(tree_frame, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=46, highlightthickness=0)
    header_canvas.pack(fill=tk.X, side=tk.TOP)

    tree = ttk.Treeview(tree_frame, columns=columns_db_display, show='tree', height=18, style='NoHead.Treeview')
    tree.configure(yscrollcommand=yscroll.set)
    tree.column('#0', width=0, stretch=False)

    def tree_xscroll(first, last):
        xscroll.set(first, last)
        header_canvas.xview_moveto(first)
    tree.configure(xscrollcommand=tree_xscroll)

    yscroll.config(command=tree.yview)

    def on_xscroll(*args):
        tree.xview(*args)
        header_canvas.xview(*args)
    xscroll.config(command=on_xscroll)

    # headings
    for db_col, fa_col in zip(columns_db_display, columns_fa_display):
        tree.heading(db_col, text=fa_col, anchor='e')
        # widen specific columns
        if db_col == 'Ma_Note':
            col_w = 260
        elif db_col == 'Ma_DocsPath':
            col_w = 240
        else:
            col_w = 110
        tree.column(db_col, anchor='e', stretch=False, width=col_w)

    tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)
    xscroll.pack(side=tk.BOTTOM, fill=tk.X)

    def draw_header():
        header_canvas.delete("all")
        x = 0
        pad = 6
        header_bg = theme_colors.get("bg_header", theme_colors["bg_secondary"])
        header_outline = theme_colors["border"]
        header_text = theme_colors["fg_primary"]
        for db_col, fa_col in zip(columns_db_display, columns_fa_display):
            w = tree.column(db_col, 'width')
            header_canvas.create_rectangle(x, 0, x + w, 46, fill=header_bg, outline=header_outline)
            header_canvas.create_text(x + w - pad, 23, text=fa_col, font=('Tahoma', 10),
                                      anchor='e', fill=header_text, width=w - 2*pad, justify='right')
            x += w
        header_canvas.configure(scrollregion=(0, 0, x, 46))
        # پس از رسم، اسکرول به راست‌ترین نقطه برود
        header_canvas.xview_moveto(1.0)
        tree.xview_moveto(1.0)

    tree.bind("<Configure>", lambda e: draw_header())
    draw_header()

    # Double-click on a row opens edit for that record
    def on_tree_double_click(event):
        try:
            item_id = tree.identify_row(event.y)
            if item_id:
                tree.selection_set(item_id)
                edit_selected_record()
        except Exception:
            pass
    tree.bind("<Double-1>", on_tree_double_click)

    def load_data():
        try:
            tree.delete(*tree.get_children())
            
            # Build SQL query with filters
            sql = f"SELECT {', '.join(columns_db)} FROM Machines"
            params = []
            
            # Add WHERE clause if filters exist
            if current_filters:
                where_conditions = []
                for field_name, filter_value in current_filters.items():
                    # Normalize the filter value (handle Persian/Arabic digits and case)
                    normalized_value = normalize_filter_value(filter_value)
                    
                    # More robust search with multiple variations
                    where_conditions.append(f"""(
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR 
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s)
                    )""")
                    
                    # Add multiple search variations
                    params.extend([
                        f"%{normalized_value}%",      # Normalized value
                        f"%{filter_value}%",          # Original value
                        f"%{normalized_value}",       # Starts with normalized
                        f"{normalized_value}%"        # Ends with normalized
                    ])
                
                if where_conditions:
                    sql += " WHERE " + " AND ".join(where_conditions)
            
            sql += " ORDER BY Ma_Code"
            
            # Debug logs removed for performance
            
            try:
                mycursor.execute(sql, params)
                rows = mycursor.fetchall()
            except Exception as sql_error:
                # Keep silent; fallback will be used
                # Fallback to simpler search if complex query fails
                if current_filters:
                    fallback_sql = f"SELECT {', '.join(columns_db)} FROM Machines WHERE "
                    fallback_params = []
                    fallback_conditions = []
                    
                    for field_name, filter_value in current_filters.items():
                        fallback_conditions.append(f"COALESCE({field_name}, '') LIKE %s")
                        fallback_params.append(f"%{filter_value}%")
                    
                    fallback_sql += " AND ".join(fallback_conditions) + " ORDER BY Ma_Code"
                    # Silent fallback
                    
                    mycursor.execute(fallback_sql, fallback_params)
                    rows = mycursor.fetchall()
                else:
                    # No filters, just get all records
                    mycursor.execute(f"SELECT {', '.join(columns_db)} FROM Machines ORDER BY Ma_Code")
                    rows = mycursor.fetchall()
            
            for row in rows:
                coerced = []
                for v in row:
                    if isinstance(v, (int, float)):
                        coerced.append(v)
                    else:
                        coerced.append("") if v is None else coerced.append(str(v))
                # نمایش راست به چپ
                values_display = list(reversed(coerced))
                tree.insert('', 'end', values=values_display)
            
            # Auto-resize columns based on maximum content
            def auto_resize_columns():
                try:
                    font = tkfont.Font(family="Tahoma", size=10)
                    min_width = 80
                    max_width = 500
                    padding = 30  # افزایش padding برای خوانایی بهتر
                    
                    for idx, db_col in enumerate(columns_db_display):
                        max_content_width = 0
                        # Check header width (با در نظر گیری خطوط جدید)
                        fa_col = columns_fa_display[idx]
                        # اگر هدر چند خطی است، عرض بیشتری در نظر بگیر
                        header_lines = fa_col.split('\n')
                        header_width = max(font.measure(line) for line in header_lines) + padding
                        max_content_width = max(max_content_width, header_width)
                        
                        # Check all data in this column - پیدا کردن ماکزیمم
                        for item in tree.get_children():
                            value = tree.set(item, db_col)
                            if value:
                                # تبدیل به رشته و محاسبه عرض
                                value_str = str(value)
                                # برای اعداد بزرگ، عرض بیشتری در نظر بگیر
                                if value_str.replace('.', '').replace('-', '').isdigit():
                                    # اعداد ممکن است طولانی باشند
                                    content_width = font.measure(value_str) + padding + 15
                                else:
                                    content_width = font.measure(value_str) + padding
                                max_content_width = max(max_content_width, content_width)
                        
                        # Set column width - حداقل عرض بیشتر برای خوانایی
                        final_width = max(min_width, min(max_content_width, max_width))
                        tree.column(db_col, width=int(final_width), stretch=False)
                    
                    # Update header after resize
                    draw_header()
                except Exception as e:
                    # در صورت خطا، فقط لاگ می‌کنیم
                    pass
            
            # Auto-resize after a short delay to ensure tree is rendered
            root.after(150, auto_resize_columns)
                
            # Show filter status in title if filters are active
            if current_filters:
                filter_count = len(rows)
                title.config(text=f"🗂️ پیش‌نمایش رکوردها (فیلتر شده: {filter_count} رکورد)")
            else:
                title.config(text="🗂️ پیش‌نمایش رکوردها")
                
        except Exception as e:
            # Silent error; user gets messagebox
            messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات: {str(e)}")
    
    def normalize_filter_value(value):
        """Normalize filter value for better matching"""
        if not value:
            return value
        
        # Convert Persian/Arabic digits to Latin
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        
        # Create translation tables
        persian_to_latin = str.maketrans(persian_digits, latin_digits)
        arabic_to_latin = str.maketrans(arabic_digits, latin_digits)
        
        # Apply translations
        normalized = value.translate(persian_to_latin)
        normalized = normalized.translate(arabic_to_latin)
        
        # Remove extra whitespace
        normalized = ' '.join(normalized.split())
        
        return normalized

    toolbar = tk.Frame(container, bg=theme_colors["bg_main"])
    toolbar.pack(fill=tk.X, pady=(8, 0))
    
    def clear_all_filters():
        global current_filters
        current_filters = {}
        load_data()
        messagebox.showinfo("فیلتر", "تمام فیلترها پاک شدند.")
    
    clear_filter_btn = tk.Button(toolbar, text="پاک کردن فیلترها", command=clear_all_filters,
                                 font=("Tahoma", 10, "bold"), bg=theme_colors["fg_warning"], fg="#ffffff",
                                 activebackground="#f59e0b", activeforeground="#ffffff", bd=2, padx=10, pady=4)
    clear_filter_btn.pack(side=tk.RIGHT, padx=(0, 8))
    
    refresh_btn = tk.Button(toolbar, text="به‌روزرسانی", command=load_data,
                            font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                            activebackground=theme_colors["bg_selected"], activeforeground="#ffffff", bd=2, padx=10, pady=4)
    refresh_btn.pack(side=tk.RIGHT)

    load_data()


def open_technician_preview():
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    global current_filters
    current_filters = {}
    theme_colors = get_theme()

    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="🗂️ پیش‌نمایش تکنسین‌ها", font=("Tahoma", 12), 
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), 
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def prompt_code_and_edit():
        top = tk.Toplevel(root)
        top.title("ویرایش تکنسین")
        top.geometry("260x120")
        top.configure(bg=theme_colors["bg_main"])
        tk.Label(top, text="کد تکنسین:", font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(pady=(10, 4))
        code_entry = tk.Entry(top, font=("Tahoma", 10), justify="right", bg=theme_colors["bg_input"], fg=theme_colors["fg_input"])
        code_entry.pack(pady=4)
        def go():
            code = code_entry.get().strip()
            top.destroy()
            open_technician_database()
            try:
                entries_ref = entries_ref # در این scope نداریم؛ فقط فرم را باز می‌کنیم و کاربر خودش وارد کند
            except Exception:
                pass
        tk.Button(top, text="تأیید", command=go, font=("Tahoma", 9, "bold"), 
                 bg=theme_colors["btn_success"], fg="#ffffff").pack(pady=6)

    def prompt_code_and_delete():
        top = tk.Toplevel(root)
        top.title("حذف تکنسین")
        top.geometry("260x120")
        top.configure(bg=theme_colors["bg_main"])
        tk.Label(top, text="کد تکنسین:", font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(pady=(10, 4))
        code_entry = tk.Entry(top, font=("Tahoma", 10), justify="right", bg=theme_colors["bg_input"], fg=theme_colors["fg_input"])
        code_entry.pack(pady=4)
        def go():
            code = code_entry.get().strip()
            top.destroy()
            try:
                mycursor.execute("SELECT Te_Name FROM Technicians WHERE Te_Code=%s", (code,))
                r = mycursor.fetchone()
                if not r:
                    messagebox.showwarning("هشدار", "تکنسینی با این کد یافت نشد")
                    return
                name = r[0] or "نامشخص"
                if messagebox.askyesno("تأیید حذف", f"حذف تکنسین '{name}' با کد {code}؟"):
                    mycursor.execute("DELETE FROM Technicians WHERE Te_Code=%s", (code,))
                    mydb.commit()
                    messagebox.showinfo("موفقیت", "حذف شد")
                    open_technician_preview()
            except Exception as e:
                messagebox.showerror("خطا", str(e))
        tk.Button(top, text="حذف", fg="#ffffff", bg=theme_colors["btn_danger"], command=go, font=("Tahoma", 9, "bold")).pack(pady=6)

    add_btn = tk.Button(right_group, text="➕ اضافه کردن", command=open_technician_database,
                        font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=10, pady=4,
                        activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    add_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def edit_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک تکنسین را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Te_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد تکنسین نامعتبر است")
                return
            open_technician_database(prefill_code=code, is_edit=True)
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def delete_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک تکنسین را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Te_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد تکنسین نامعتبر است")
                return
            try:
                mycursor.execute("SELECT Te_Name FROM Technicians WHERE Te_Code=%s", (code,))
                r = mycursor.fetchone()
                technician_name = r[0] if r and r[0] else "نامشخص"
            except Exception:
                technician_name = "نامشخص"
            if messagebox.askyesno("تأیید حذف", f"حذف تکنسین '{technician_name}' با کد {code}؟"):
                mycursor.execute("DELETE FROM Technicians WHERE Te_Code=%s", (code,))
                mydb.commit()
                messagebox.showinfo("موفقیت", "حذف شد")
                load_data()
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def show_filter_dialog():
        filter_window = tk.Toplevel(root)
        filter_window.title("فیلتر تکنسین‌ها")
        filter_window.geometry("400x300")
        filter_window.configure(bg=theme_colors["bg_main"])
        filter_window.resizable(False, False)
        
        filter_window.transient(root)
        filter_window.grab_set()
        
        title_label = tk.Label(filter_window, text="🔍 فیلتر تکنسین‌ها", 
                              font=("Tahoma", 12), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"] , padx=10, pady=4)
        title_label.pack()
        
        fields_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        fields_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        
        filter_entries = {}
        filter_fields = [
            ("Te_Name", "نام"),
            ("Te_Expertise", "تخصص"), 
            ("Te_Group", "گروه کاری"),
            ("Te_EYear", "سال استخدام")
        ]
        
        for field_name, persian_label in filter_fields:
            field_frame = tk.Frame(fields_frame, bg=theme_colors["bg_main"])
            field_frame.pack(fill=tk.X, pady=8)
            
            label = tk.Label(field_frame, text=persian_label, font=("Tahoma", 10), 
                           bg=theme_colors["bg_main"], fg=theme_colors["fg_label"], anchor="e", width=12)
            label.pack(side=tk.RIGHT, padx=(0, 8))
            
            entry = tk.Entry(field_frame, font=("Tahoma", 10), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                           insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                           justify="right", highlightthickness=1, highlightbackground=theme_colors["border"])
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            
            filter_entries[field_name] = entry
        
        buttons_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        buttons_frame.pack(fill=tk.X, padx=20, pady=20)
        
        def apply_filter():
            filters = {}
            for field_name, entry in filter_entries.items():
                value = entry.get().strip()
                if value:
                    normalized_value = normalize_filter_value(value)
                    filters[field_name] = normalized_value
            
            global current_filters
            current_filters = filters
            
            load_data()
            filter_window.destroy()
            
            if filters:
                messagebox.showinfo("فیلتر", f"فیلتر اعمال شد. {len(filters)} فیلد فعال است.")
            else:
                messagebox.showinfo("فیلتر", "هیچ فیلتری وارد نشده است.")
        
        def clear_filter():
            for entry in filter_entries.values():
                entry.delete(0, tk.END)
            
            global current_filters
            current_filters = {}
            
            load_data()
            filter_window.destroy()
            messagebox.showinfo("فیلتر", "فیلتر پاک شد.")
        
        apply_btn = tk.Button(buttons_frame, text="اعمال فیلتر", command=apply_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
        apply_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        clear_btn = tk.Button(buttons_frame, text="پاک کردن", command=clear_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        clear_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        cancel_btn = tk.Button(buttons_frame, text="انصراف", command=filter_window.destroy,
                              font=("Tahoma", 10, "bold"), bg=theme_colors["btn_secondary"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=12, pady=4,
                              activebackground="#9ca3af", activeforeground="#ffffff")
        cancel_btn.pack(side=tk.LEFT)


    filter_btn = tk.Button(right_group, text="🔍 فیلتر", command=show_filter_dialog,
                           font=("Tahoma", 10, "bold"), bg="#7c3aed", fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=4,
                           activebackground="#8b5cf6", activeforeground="#ffffff")
    filter_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def run_print_preview():
        try:
            run_print_technicians(db_config=DB_CONFIG)
        except Exception as e:
            messagebox.showerror("خطا", f"اجرا نشد:\n{str(e)}")

    print_btn = tk.Button(right_group, text="🖨️ چاپ لیست", command=run_print_preview,
                          font=("Tahoma", 10, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=10, pady=4,
                          activebackground="#06b6d4", activeforeground="#ffffff")
    print_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # افزودن تصویر پس‌زمینه کمرنگ در مرکز صفحه
    bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
    if bg_image:
        bg_label = tk.Label(container, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
        bg_label.image = bg_image  # نگه داشتن رفرنس تصویر
        bg_label.place(relx=0.5, rely=0.5, anchor="center")
        bg_label.lower()  # قرار دادن در پشت سایر ویجت‌ها

    style = ttk.Style(root)
    try:
        style.theme_use(style.theme_use())
    except Exception:
        pass
    style.configure('Treeview', font=('Tahoma', 10))
    style.configure('Treeview.Heading', font=('Tahoma', 10), padding=(4, 8))
    style.layout('NoHead.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    columns_db = [
        'Te_Code','Te_Name','Te_Expertise','Te_Group','Te_EYear','Te_Rank',
        'Te_SDone','Te_Failed','Te_Note','Te_DocFolder'
    ]

    columns_fa = [
        'کد','نام','تخصص','گروه کاری','سال استخدام','رتبه',
        'انجام کار موفق','انجام کار ناموفق','توضیحات','مسیر مستندات'
    ]

    columns_db_display = list(reversed(columns_db))
    columns_fa_display = list(reversed(columns_fa))

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    xscroll = tk.Scrollbar(tree_frame, orient="horizontal")

    header_canvas = tk.Canvas(tree_frame, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=46, highlightthickness=0)
    header_canvas.pack(fill=tk.X, side=tk.TOP)

    tree = ttk.Treeview(tree_frame, columns=columns_db_display, show='tree', height=18, style='NoHead.Treeview')
    tree.configure(yscrollcommand=yscroll.set)
    tree.column('#0', width=0, stretch=False)

    def tree_xscroll(first, last):
        xscroll.set(first, last)
        header_canvas.xview_moveto(first)
    tree.configure(xscrollcommand=tree_xscroll)

    yscroll.config(command=tree.yview)

    def on_xscroll(*args):
        tree.xview(*args)
        header_canvas.xview(*args)
    xscroll.config(command=on_xscroll)

    # headings - الگو گرفته از بانک مواد: کش آمدن ستون‌ها برای پرکردن عرض
    for db_col, fa_col in zip(columns_db_display, columns_fa_display):
        tree.heading(db_col, text=fa_col, anchor='e')
        # widen specific columns
        if db_col == 'Te_Note':
            col_w = 260
        elif db_col == 'Te_DocFolder':
            col_w = 240
        elif db_col == 'Te_Name':
            col_w = 180
        elif db_col == 'Te_Expertise':
            col_w = 160
        elif db_col == 'Te_Group':
            col_w = 150
        else:
            col_w = 130
        tree.column(db_col, anchor='e', stretch=True, width=col_w)

    tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)
    xscroll.pack(side=tk.BOTTOM, fill=tk.X)

    def draw_header():
        header_canvas.delete("all")
        x = 0
        pad = 6
        header_bg = theme_colors.get("bg_header", theme_colors["bg_secondary"])
        header_outline = theme_colors["border"]
        header_text = theme_colors["fg_primary"]

        tree_frame.update_idletasks()
        tree_width = tree.winfo_width()
        if tree_width <= 1:
            tree_width = tree_frame.winfo_width() - yscroll.winfo_width() if yscroll.winfo_ismapped() else tree_frame.winfo_width()

        total_columns_width = sum(tree.column(db_col, 'width') for db_col in columns_db_display)

        if total_columns_width < tree_width and tree_width > 1:
            stretch_factor = tree_width / total_columns_width if total_columns_width > 0 else 1
        else:
            stretch_factor = 1

        for db_col, fa_col in zip(columns_db_display, columns_fa_display):
            w = tree.column(db_col, 'width')
            stretched_w = int(w * stretch_factor) if stretch_factor > 1 else w
            header_canvas.create_rectangle(x, 0, x + stretched_w, 46, fill=header_bg, outline=header_outline)
            header_canvas.create_text(x + stretched_w - pad, 23, text=fa_col, font=('Tahoma', 10),
                                      anchor='e', fill=header_text, width=stretched_w - 2*pad, justify='right')
            x += stretched_w

        header_canvas.configure(scrollregion=(0, 0, max(x, tree_width), 46))

    tree.bind("<Configure>", lambda e: draw_header())
    draw_header()

    # Double-click on a row opens edit for that record
    def on_tree_double_click(event):
        try:
            item_id = tree.identify_row(event.y)
            if item_id:
                tree.selection_set(item_id)
                edit_selected_record()
        except Exception:
            pass
    tree.bind("<Double-1>", on_tree_double_click)

    def load_data():
        try:
            tree.delete(*tree.get_children())
            
            # Build SQL query with filters
            sql = f"SELECT {', '.join(columns_db)} FROM Technicians"
            params = []
            
            # Add WHERE clause if filters exist
            if current_filters:
                where_conditions = []
                for field_name, filter_value in current_filters.items():
                    # Normalize the filter value (handle Persian/Arabic digits and case)
                    normalized_value = normalize_filter_value(filter_value)
                    
                    # More robust search with multiple variations
                    where_conditions.append(f"""(
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR 
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s)
                    )""")
                    
                    # Add multiple search variations
                    params.extend([
                        f"%{normalized_value}%",      # Normalized value
                        f"%{filter_value}%",          # Original value
                        f"%{normalized_value}",       # Starts with normalized
                        f"{normalized_value}%"        # Ends with normalized
                    ])
                
                if where_conditions:
                    sql += " WHERE " + " AND ".join(where_conditions)
            
            sql += " ORDER BY Te_Code"
            
            # Debug logs removed for performance
            
            try:
                mycursor.execute(sql, params)
                rows = mycursor.fetchall()
            except Exception as sql_error:
                # Keep silent; fallback will be used
                # Fallback to simpler search if complex query fails
                if current_filters:
                    fallback_sql = f"SELECT {', '.join(columns_db)} FROM Technicians WHERE "
                    fallback_params = []
                    fallback_conditions = []
                    
                    for field_name, filter_value in current_filters.items():
                        fallback_conditions.append(f"COALESCE({field_name}, '') LIKE %s")
                        fallback_params.append(f"%{filter_value}%")
                    
                    fallback_sql += " AND ".join(fallback_conditions) + " ORDER BY Te_Code"
                    # Silent fallback
                    
                    mycursor.execute(fallback_sql, fallback_params)
                    rows = mycursor.fetchall()
                else:
                    # No filters, just get all records
                    mycursor.execute(f"SELECT {', '.join(columns_db)} FROM Technicians ORDER BY Te_Code")
                    rows = mycursor.fetchall()
            
            for row in rows:
                coerced = []
                for v in row:
                    if isinstance(v, (int, float)):
                        coerced.append(v)
                    else:
                        coerced.append("") if v is None else coerced.append(str(v))
                # نمایش راست به چپ
                values_display = list(reversed(coerced))
                tree.insert('', 'end', values=values_display)
            
            # Auto-resize columns based on maximum content
            def auto_resize_columns():
                try:
                    font = tkfont.Font(family="Tahoma", size=10)
                    min_width = 80
                    max_width = 500
                    padding = 30  # افزایش padding برای خوانایی بهتر
                    
                    for idx, db_col in enumerate(columns_db_display):
                        max_content_width = 0
                        # Check header width (با در نظر گیری خطوط جدید)
                        fa_col = columns_fa_display[idx]
                        # اگر هدر چند خطی است، عرض بیشتری در نظر بگیر
                        header_lines = fa_col.split('\n')
                        header_width = max(font.measure(line) for line in header_lines) + padding
                        max_content_width = max(max_content_width, header_width)
                        
                        # Check all data in this column - پیدا کردن ماکزیمم
                        for item in tree.get_children():
                            value = tree.set(item, db_col)
                            if value:
                                # تبدیل به رشته و محاسبه عرض
                                value_str = str(value)
                                # برای اعداد بزرگ، عرض بیشتری در نظر بگیر
                                if value_str.replace('.', '').replace('-', '').isdigit():
                                    # اعداد ممکن است طولانی باشند
                                    content_width = font.measure(value_str) + padding + 15
                                else:
                                    content_width = font.measure(value_str) + padding
                                max_content_width = max(max_content_width, content_width)
                        
                        # Set column width - حداقل عرض بیشتر برای خوانایی
                        # برای تکنسین‌ها stretch=True تا کل عرض را پر کند
                        final_width = max(min_width, min(max_content_width, max_width))
                        tree.column(db_col, width=int(final_width), stretch=True)
                    
                    # Update header after resize
                    draw_header()
                except Exception as e:
                    # در صورت خطا، فقط لاگ می‌کنیم
                    pass
            
            # Auto-resize after a short delay to ensure tree is rendered
            root.after(150, auto_resize_columns)
                
            # Show filter status in title if filters are active
            if current_filters:
                filter_count = len(rows)
                title.config(text=f"🗂️ پیش‌نمایش تکنسین‌ها (فیلتر شده: {filter_count} رکورد)")
            else:
                title.config(text="🗂️ پیش‌نمایش تکنسین‌ها")
                
        except Exception as e:
            # Silent error; user gets messagebox
            messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات: {str(e)}")
    
    def normalize_filter_value(value):
        """Normalize filter value for better matching"""
        if not value:
            return value
        
        # Convert Persian/Arabic digits to Latin
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        
        # Create translation tables
        persian_to_latin = str.maketrans(persian_digits, latin_digits)
        arabic_to_latin = str.maketrans(arabic_digits, latin_digits)
        
        # Apply translations
        normalized = value.translate(persian_to_latin)
        normalized = normalized.translate(arabic_to_latin)
        
        # Remove extra whitespace
        normalized = ' '.join(normalized.split())
        
        return normalized

    toolbar = tk.Frame(container, bg=theme_colors["bg_main"])
    toolbar.pack(fill=tk.X, pady=(8, 0))
    
    def clear_all_filters():
        global current_filters
        current_filters = {}
        load_data()
        messagebox.showinfo("فیلتر", "تمام فیلترها پاک شدند.")
    
    clear_filter_btn = tk.Button(toolbar, text="پاک کردن فیلترها", command=clear_all_filters,
                                 font=("Tahoma", 10, "bold"), bg=theme_colors["fg_warning"], fg="#ffffff",
                                 activebackground="#f59e0b", activeforeground="#ffffff", bd=2, padx=10, pady=4)
    clear_filter_btn.pack(side=tk.RIGHT, padx=(0, 8))
    
    refresh_btn = tk.Button(toolbar, text="به‌روزرسانی", command=load_data,
                            font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                            activebackground=theme_colors["bg_selected"], activeforeground="#ffffff", bd=2, padx=10, pady=4)
    refresh_btn.pack(side=tk.RIGHT)

    load_data()


def open_material_preview():
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    global current_filters
    current_filters = {}
    theme_colors = get_theme()

    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="🗂️ پیش‌نمایش مواد", font=("Tahoma", 12), 
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), 
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    add_btn = tk.Button(right_group, text="➕ اضافه کردن", command=open_material_database,
                        font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=10, pady=4,
                        activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    add_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def edit_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک ماده را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Mt_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد ماده نامعتبر است")
                return
            open_material_database(prefill_code=code, is_edit=True)
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def delete_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک ماده را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Mt_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد ماده نامعتبر است")
                return
            try:
                mycursor.execute("SELECT Mt_Name FROM Materials WHERE Mt_Code=%s", (code,))
                r = mycursor.fetchone()
                material_name = r[0] if r and r[0] else "نامشخص"
            except Exception:
                material_name = "نامشخص"
            if messagebox.askyesno("تأیید حذف", f"حذف ماده '{material_name}' با کد {code}؟"):
                mycursor.execute("DELETE FROM Materials WHERE Mt_Code=%s", (code,))
                mydb.commit()
                messagebox.showinfo("موفقیت", "حذف شد")
                load_data()
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def show_filter_dialog():
        filter_window = tk.Toplevel(root)
        filter_window.title("فیلتر مواد")
        filter_window.geometry("400x300")
        filter_window.configure(bg=theme_colors["bg_main"])
        filter_window.resizable(False, False)
        
        filter_window.transient(root)
        filter_window.grab_set()
        
        title_label = tk.Label(filter_window, text="🔍 فیلتر مواد", 
                              font=("Tahoma", 12), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"] , padx=10, pady=4)
        title_label.pack()
        
        fields_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        fields_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        
        filter_entries = {}
        filter_fields = [
            ("Mt_Name", "نام"),
            ("Mt_Usage", "نوع مصرف"), 
            ("Mt_Unit", "واحد"),
            ("Mt_Suplier", "تامین کننده")
        ]
        
        for field_name, persian_label in filter_fields:
            field_frame = tk.Frame(fields_frame, bg=theme_colors["bg_main"])
            field_frame.pack(fill=tk.X, pady=8)
            
            label = tk.Label(field_frame, text=persian_label, font=("Tahoma", 10), 
                           bg=theme_colors["bg_main"], fg=theme_colors["fg_label"], anchor="e", width=12)
            label.pack(side=tk.RIGHT, padx=(0, 8))
            
            entry = tk.Entry(field_frame, font=("Tahoma", 10), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                           insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                           justify="right", highlightthickness=1, highlightbackground=theme_colors["border"])
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            
            filter_entries[field_name] = entry
        
        buttons_frame = tk.Frame(filter_window, bg=theme_colors["bg_main"])
        buttons_frame.pack(fill=tk.X, padx=20, pady=20)
        
        def apply_filter():
            filters = {}
            for field_name, entry in filter_entries.items():
                value = entry.get().strip()
                if value:
                    normalized_value = normalize_filter_value(value)
                    filters[field_name] = normalized_value
            
            global current_filters
            current_filters = filters
            
            load_data()
            filter_window.destroy()
            
            if filters:
                messagebox.showinfo("فیلتر", f"فیلتر اعمال شد. {len(filters)} فیلد فعال است.")
            else:
                messagebox.showinfo("فیلتر", "هیچ فیلتری وارد نشده است.")
        
        def clear_filter():
            for entry in filter_entries.values():
                entry.delete(0, tk.END)
            
            global current_filters
            current_filters = {}
            
            load_data()
            filter_window.destroy()
            messagebox.showinfo("فیلتر", "فیلتر پاک شد.")
        
        apply_btn = tk.Button(buttons_frame, text="اعمال فیلتر", command=apply_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
        apply_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        clear_btn = tk.Button(buttons_frame, text="پاک کردن", command=clear_filter,
                             font=("Tahoma", 10, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                             relief=tk.RAISED, bd=2, padx=12, pady=4,
                             activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        clear_btn.pack(side=tk.RIGHT, padx=(0, 8))
        
        cancel_btn = tk.Button(buttons_frame, text="انصراف", command=filter_window.destroy,
                              font=("Tahoma", 10, "bold"), bg=theme_colors["btn_secondary"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=12, pady=4,
                              activebackground="#9ca3af", activeforeground="#ffffff")
        cancel_btn.pack(side=tk.LEFT)

    filter_btn = tk.Button(right_group, text="🔍 فیلتر", command=show_filter_dialog,
                           font=("Tahoma", 10, "bold"), bg="#7c3aed", fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=4,
                           activebackground="#8b5cf6", activeforeground="#ffffff")
    filter_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def run_print_preview():
        try:
            run_print_materials(db_config=DB_CONFIG)
        except Exception as e:
            messagebox.showerror("خطا", f"اجرا نشد:\n{str(e)}")

    print_btn = tk.Button(right_group, text="🖨️ چاپ لیست", command=run_print_preview,
                          font=("Tahoma", 10, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=10, pady=4,
                          activebackground="#06b6d4", activeforeground="#ffffff")
    print_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # افزودن تصویر پس‌زمینه کمرنگ در مرکز صفحه
    bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
    if bg_image:
        bg_label = tk.Label(container, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
        bg_label.image = bg_image  # نگه داشتن رفرنس تصویر
        bg_label.place(relx=0.5, rely=0.5, anchor="center")
        bg_label.lower()  # قرار دادن در پشت سایر ویجت‌ها

    style = ttk.Style(root)
    try:
        style.theme_use(style.theme_use())
    except Exception:
        pass
    style.configure('Treeview', font=('Tahoma', 10))
    style.configure('Treeview.Heading', font=('Tahoma', 10), padding=(4, 8))
    style.layout('NoHead.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    columns_db = [
        'Mt_Code','Mt_Name','Mt_Usage','Mt_Unit','Mt_InStack','Mt_Limit','Mt_Suplier','Mt_LastPrice'
    ]

    columns_fa = [
        'کد','نام','نوع مصرف','واحد','موجودی','حد سفارش','تامین کننده','آخرین قیمت'
    ]

    columns_db_display = list(reversed(columns_db))
    columns_fa_display = list(reversed(columns_fa))

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    xscroll = tk.Scrollbar(tree_frame, orient="horizontal")

    header_canvas = tk.Canvas(tree_frame, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=46, highlightthickness=0)
    header_canvas.pack(fill=tk.X, side=tk.TOP)

    tree = ttk.Treeview(tree_frame, columns=columns_db_display, show='tree', height=18, style='NoHead.Treeview')
    tree.configure(yscrollcommand=yscroll.set)
    tree.column('#0', width=0, stretch=False)

    def tree_xscroll(first, last):
        xscroll.set(first, last)
        header_canvas.xview_moveto(first)
    tree.configure(xscrollcommand=tree_xscroll)

    yscroll.config(command=tree.yview)

    def on_xscroll(*args):
        tree.xview(*args)
        header_canvas.xview(*args)
    xscroll.config(command=on_xscroll)

    # headings - برای مواد، stretch=True تا کل عرض را پر کند
    for db_col, fa_col in zip(columns_db_display, columns_fa_display):
        tree.heading(db_col, text=fa_col, anchor='e')
        # widen specific columns
        if db_col == 'Mt_Name':
            col_w = 250
        elif db_col == 'Mt_Suplier':
            col_w = 220
        elif db_col == 'Mt_Usage':
            col_w = 200
        else:
            col_w = 180
        tree.column(db_col, anchor='e', stretch=True, width=col_w)

    tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)
    xscroll.pack(side=tk.BOTTOM, fill=tk.X)

    def draw_header():
        header_canvas.delete("all")
        x = 0
        pad = 6
        header_bg = theme_colors.get("bg_header", theme_colors["bg_secondary"])
        header_outline = theme_colors["border"]
        header_text = theme_colors["fg_primary"]
        
        # محاسبه کل عرض tree برای هم‌راستایی header با محتوا
        tree_frame.update_idletasks()
        tree_width = tree.winfo_width()
        if tree_width <= 1:  # اگر tree هنوز رندر نشده
            tree_width = tree_frame.winfo_width() - yscroll.winfo_width() if yscroll.winfo_ismapped() else tree_frame.winfo_width()
        
        # محاسبه مجموع عرض ستون‌ها
        total_columns_width = sum(tree.column(db_col, 'width') for db_col in columns_db_display)
        
        # اگر stretch=True است و عرض tree بیشتر از مجموع ستون‌هاست، باید ستون‌ها را متناسب کش دهیم
        if total_columns_width < tree_width and tree_width > 1:
            # محاسبه ضریب کش
            stretch_factor = tree_width / total_columns_width if total_columns_width > 0 else 1
        else:
            stretch_factor = 1
        
        for db_col, fa_col in zip(columns_db_display, columns_fa_display):
            w = tree.column(db_col, 'width')
            # اعمال ضریب کش برای هم‌راستایی با عرض tree
            stretched_w = int(w * stretch_factor) if stretch_factor > 1 else w
            header_canvas.create_rectangle(x, 0, x + stretched_w, 46, fill=header_bg, outline=header_outline)
            header_canvas.create_text(x + stretched_w - pad, 23, text=fa_col, font=('Tahoma', 10),
                                      anchor='e', fill=header_text, width=stretched_w - 2*pad, justify='right')
            x += stretched_w
        
        # تنظیم scrollregion بر اساس کل عرض header
        header_canvas.configure(scrollregion=(0, 0, max(x, tree_width), 46))

    tree.bind("<Configure>", lambda e: draw_header())
    draw_header()

    # Double-click on a row opens edit for that record
    def on_tree_double_click(event):
        try:
            item_id = tree.identify_row(event.y)
            if item_id:
                tree.selection_set(item_id)
                edit_selected_record()
        except Exception:
            pass
    tree.bind("<Double-1>", on_tree_double_click)

    def load_data():
        try:
            tree.delete(*tree.get_children())
            
            # Build SQL query with filters
            sql = f"SELECT {', '.join(columns_db)} FROM Materials"
            params = []
            
            # Add WHERE clause if filters exist
            if current_filters:
                where_conditions = []
                for field_name, filter_value in current_filters.items():
                    normalized_value = normalize_filter_value(filter_value)
                    
                    where_conditions.append(f"""(
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR 
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s) OR
                        LOWER(COALESCE({field_name}, '')) LIKE LOWER(%s)
                    )""")
                    
                    params.extend([
                        f"%{normalized_value}%",
                        f"%{filter_value}%",
                        f"%{normalized_value}",
                        f"{normalized_value}%"
                    ])
                
                if where_conditions:
                    sql += " WHERE " + " AND ".join(where_conditions)
            
            sql += " ORDER BY Mt_Code"
            
            try:
                mycursor.execute(sql, params)
                rows = mycursor.fetchall()
            except Exception as sql_error:
                if current_filters:
                    fallback_sql = f"SELECT {', '.join(columns_db)} FROM Materials WHERE "
                    fallback_params = []
                    fallback_conditions = []
                    
                    for field_name, filter_value in current_filters.items():
                        fallback_conditions.append(f"COALESCE({field_name}, '') LIKE %s")
                        fallback_params.append(f"%{filter_value}%")
                    
                    fallback_sql += " AND ".join(fallback_conditions) + " ORDER BY Mt_Code"
                    mycursor.execute(fallback_sql, fallback_params)
                    rows = mycursor.fetchall()
                else:
                    mycursor.execute(f"SELECT {', '.join(columns_db)} FROM Materials ORDER BY Mt_Code")
                    rows = mycursor.fetchall()
            
            for row in rows:
                coerced = []
                for v in row:
                    if isinstance(v, (int, float)):
                        coerced.append(v)
                    else:
                        coerced.append("") if v is None else coerced.append(str(v))
                # نمایش راست به چپ
                values_display = list(reversed(coerced))
                tree.insert('', 'end', values=values_display)
            
            # Auto-resize columns based on content
            def auto_resize_columns():
                try:
                    font = tkfont.Font(family="Tahoma", size=10)
                    min_width = 60
                    max_width = 400
                    padding = 20
                    
                    for idx, db_col in enumerate(columns_db_display):
                        max_content_width = 0
                        # Check header width
                        fa_col = columns_fa_display[idx]
                        header_width = font.measure(fa_col) + padding
                        max_content_width = max(max_content_width, header_width)
                        
                        # Check all data in this column
                        for item in tree.get_children():
                            value = tree.set(item, db_col)
                            if value:
                                content_width = font.measure(str(value)) + padding
                                max_content_width = max(max_content_width, content_width)
                        
                        # Set column width - برای مواد stretch=True تا کل عرض را پر کند
                        final_width = max(min_width, min(max_content_width, max_width))
                        tree.column(db_col, width=int(final_width), stretch=True)
                    
                    # Update header after resize
                    draw_header()
                except Exception:
                    pass
            
            # Auto-resize after a short delay to ensure tree is rendered
            root.after(100, auto_resize_columns)
                
            if current_filters:
                filter_count = len(rows)
                title.config(text=f"🗂️ پیش‌نمایش مواد (فیلتر شده: {filter_count} رکورد)")
            else:
                title.config(text="🗂️ پیش‌نمایش مواد")
                
            # Force scroll to right after data is loaded
            root.after(100, lambda: (header_canvas.xview_moveto(1.0), tree.xview_moveto(1.0)))
                
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات: {str(e)}")
    
    def normalize_filter_value(value):
        if not value:
            return value
        
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        
        persian_to_latin = str.maketrans(persian_digits, latin_digits)
        arabic_to_latin = str.maketrans(arabic_digits, latin_digits)
        
        normalized = value.translate(persian_to_latin)
        normalized = normalized.translate(arabic_to_latin)
        normalized = ' '.join(normalized.split())
        
        return normalized

    toolbar = tk.Frame(container, bg=theme_colors["bg_main"])
    toolbar.pack(fill=tk.X, pady=(8, 0))
    
    def clear_all_filters():
        global current_filters
        current_filters = {}
        load_data()
        messagebox.showinfo("فیلتر", "تمام فیلترها پاک شدند.")
    
    clear_filter_btn = tk.Button(toolbar, text="پاک کردن فیلترها", command=clear_all_filters,
                                 font=("Tahoma", 10, "bold"), bg=theme_colors["fg_warning"], fg="#ffffff",
                                 activebackground="#f59e0b", activeforeground="#ffffff", bd=2, padx=10, pady=4)
    clear_filter_btn.pack(side=tk.RIGHT, padx=(0, 8))
    
    refresh_btn = tk.Button(toolbar, text="به‌روزرسانی", command=load_data,
                            font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                            activebackground=theme_colors["bg_selected"], activeforeground="#ffffff", bd=2, padx=10, pady=4)
    refresh_btn.pack(side=tk.RIGHT)

    load_data()


def open_pause_preview():
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    theme_colors = get_theme()

    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="🗂️ پیش‌نمایش علت‌های توقف", font=("Tahoma", 12),
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]),
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
    if bg_image:
        bg_label = tk.Label(container, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
        bg_label.image = bg_image
        bg_label.place(relx=0.5, rely=0.5, anchor="center")
        bg_label.lower()

    style = ttk.Style(root)
    try:
        style.theme_use(style.theme_use())
    except Exception:
        pass
    style.configure('Treeview', font=('Tahoma', 10))
    style.configure('Treeview.Heading', font=('Tahoma', 10), padding=(4, 8))
    style.layout('NoHead.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    columns_db = [
        'Pa_MacCode', 'Pa_Code', 'Pa_Desc', 'Pa_Importance'
    ]

    columns_fa = [
        'کد ماشین', 'کد توقف', 'شرح توقف', 'درجه اهمیت'
    ]

    columns_db_display = columns_db
    columns_fa_display = columns_fa

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    xscroll = tk.Scrollbar(tree_frame, orient="horizontal")

    header_canvas = tk.Canvas(tree_frame, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=46, highlightthickness=0)
    header_canvas.pack(fill=tk.X, side=tk.TOP)

    tree = ttk.Treeview(tree_frame, columns=columns_db_display, show='tree', height=18, style='NoHead.Treeview')
    tree.configure(yscrollcommand=yscroll.set)
    tree.column('#0', width=0, stretch=False)

    def tree_xscroll(first, last):
        xscroll.set(first, last)
        header_canvas.xview_moveto(first)
    tree.configure(xscrollcommand=tree_xscroll)

    yscroll.config(command=tree.yview)

    def on_xscroll(*args):
        tree.xview(*args)
        header_canvas.xview(*args)
    xscroll.config(command=on_xscroll)

    for db_col, fa_col in zip(columns_db_display, columns_fa_display):
        tree.heading(db_col, text=fa_col, anchor='e')
        if db_col == 'Pa_Desc':
            col_w = 280
        elif db_col in ('Pa_MacCode', 'Pa_Code'):
            col_w = 140
        else:
            col_w = 160
        tree.column(db_col, anchor='e', stretch=True, width=col_w)

    tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)
    xscroll.pack(side=tk.BOTTOM, fill=tk.X)

    def draw_header():
        header_canvas.delete("all")
        x = 0
        pad = 6
        header_bg = theme_colors.get("bg_header", theme_colors["bg_secondary"])
        header_outline = theme_colors["border"]
        header_text = theme_colors["fg_primary"]

        tree_frame.update_idletasks()
        tree_width = tree.winfo_width()
        if tree_width <= 1:
            tree_width = tree_frame.winfo_width() - yscroll.winfo_width() if yscroll.winfo_ismapped() else tree_frame.winfo_width()

        total_columns_width = sum(tree.column(db_col, 'width') for db_col in columns_db_display)

        if total_columns_width < tree_width and tree_width > 1:
            stretch_factor = tree_width / total_columns_width if total_columns_width > 0 else 1
        else:
            stretch_factor = 1

        for db_col, fa_col in zip(columns_db_display, columns_fa_display):
            w = tree.column(db_col, 'width')
            stretched_w = int(w * stretch_factor) if stretch_factor > 1 else w
            header_canvas.create_rectangle(x, 0, x + stretched_w, 46, fill=header_bg, outline=header_outline)
            header_canvas.create_text(x + stretched_w - pad, 23, text=fa_col, font=('Tahoma', 10),
                                      anchor='e', fill=header_text, width=stretched_w - 2*pad, justify='right')
            x += stretched_w

        header_canvas.configure(scrollregion=(0, 0, max(x, tree_width), 46))

    tree.bind("<Configure>", lambda e: draw_header())
    draw_header()

    def load_data():
        try:
            tree.delete(*tree.get_children())
            mycursor.execute("SELECT Ma_Code FROM Machines ORDER BY Ma_Code")
            machines = mycursor.fetchall()

            mycursor.execute("SELECT Pa_Code, Pa_MacCode, Pa_Desc, Pa_Importance FROM Pause")
            pauses = mycursor.fetchall()

            pauses_by_machine = {}
            for row in pauses:
                pa_code = row[0]
                mac_code = row[1]
                if mac_code not in pauses_by_machine:
                    pauses_by_machine[mac_code] = []
                pauses_by_machine[mac_code].append(row)

            for m in machines:
                ma_code = m[0]
                if ma_code in pauses_by_machine:
                    for row in pauses_by_machine[ma_code]:
                        values = [row[1], row[0], row[2], row[3]]
                        tree.insert('', 'end', values=values)
                else:
                    pa_mac = ma_code
                    pa_code = ""
                    pa_desc = "توقـف ثبت نشده"
                    pa_importance = ""
                    values = [pa_mac, pa_code, pa_desc, pa_importance]
                    tree.insert('', 'end', values=values)
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات: {str(e)}")

    load_data()


def open_machine_database(prefill_code=None, is_edit=False):
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass

    theme_colors = get_theme()
    for widget in content_root.winfo_children():
        widget.destroy()
    
    header_frame = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=80)
    header_frame.pack(fill=tk.X, padx=0, pady=0)
    header_frame.pack_propagate(False)
    
    header_title = tk.Label(header_frame, text="📋 اطلاعات ماشین", 
                           font=("Tahoma", 12), 
                           bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_info"],
                           justify="center")
    header_title.pack(expand=True)
    
    back_button = tk.Button(header_frame, text="◀بازگشت", command=open_machine_preview,
                           font=("Tahoma", 10),
                           bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                           relief=tk.RAISED, bd=2,
                           padx=14, pady=6,
                           activebackground=theme_colors["bg_selected"],
                           activeforeground="#ffffff")
    back_button.pack(side=tk.LEFT, padx=10)
    
    content_frame = tk.Frame(content_root, bg=theme_colors["bg_main"])
    content_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 0), pady=(10, 20))
    
    canvas = tk.Canvas(content_frame, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    fields = [
        ("Ma_Code", "کد", "entry"),
        ("Ma_Name", "نام", "entry"),
        ("Ma_Usage", "کاربری", "entry"),
        ("Ma_Brand", "برند", "entry"),
        ("Ma_Model", "مدل", "entry"),
        ("Ma_Origin", "کشور سازنده", "entry"),
        ("Ma_WGP", "گروه کاری", "entry"),
        ("Ma_MYear", "سال ساخت", "entry"),
        ("Ma_DepFact", "ضریب استهلاک", "entry"),
        ("Ma_IPlace", "محل نصب", "entry"),
        ("Ma_IDate", "تاریخ نصب", "entry"),
        ("Ma_PKwH", "کیلووات مصرفی\nدر حال کار", "entry"),
        ("Ma_PKwL", "کیلووات مصرفی\nدر حال توقف", "entry"),
        ("Ma_WM3H", "آب مصرفی\nدر حالت کار", "entry"),
        ("Ma_WM3L", "آب مصرفی\nدر حالت توقف", "entry"),
        ("Ma_GM3H", "گاز مصرفی\nدر حال کار", "entry"),
        ("Ma_GM3L", "گاز مصرفی\nدر حالت توقف", "entry"),
        ("Ma_DocsPath", "مسیر نگهداری\nمستندات", "entry"),
        ("Ma_WkHour", "ساعت کارکرد", "entry"),
        ("Ma_WkCount", "کنتور کارکرد", "entry"),
        ("Ma_WkTag1", "شناسه یک", "entry"),
        ("Ma_WkTag2", "شناسه دو", "entry"),
        ("Ma_Note", "توضیحات", "text")
    ]
    
    # فعال‌سازی کپی/پیست برای تمام ورودی‌ها و متن‌ها
    def _attach_clipboard_bindings(widget, is_text=False):
        def _copy(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
            return "break"
        def _cut(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
            return "break"
        def _paste(event=None):
            try:
                data = root.clipboard_get()
            except Exception:
                data = ""
            try:
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
                widget.insert(tk.INSERT, data)
            except Exception:
                pass
            return "break"
        def _select_all(event=None):
            try:
                if is_text:
                    widget.tag_add("sel", "1.0", "end-1c")
                    widget.mark_set("insert", "end-1c")
                else:
                    widget.select_range(0, tk.END)
                    widget.icursor(tk.END)
            except Exception:
                pass
            return "break"
        # کلیدهای پرکاربرد (ممکن است روی برخی چیدمان‌ها کار نکنند، اما حفظ می‌شوند)
        widget.bind("<Control-c>", _copy)
        widget.bind("<Control-C>", _copy)
        widget.bind("<Control-x>", _cut)
        widget.bind("<Control-X>", _cut)
        widget.bind("<Control-v>", _paste)
        widget.bind("<Control-V>", _paste)
        widget.bind("<Control-a>", _select_all)
        widget.bind("<Control-A>", _select_all)
        widget.bind("<Control-Insert>", _copy)
        widget.bind("<Shift-Insert>", _paste)
        widget.bind("<Shift-Delete>", _cut)
        # هندل‌کننده مستقل از چیدمان صفحه کلید (کلیدهای مجازی ویندوز)
        def _ctrl_keypress(event):
            try:
                # VK codes on Windows: A=65, C=67, V=86, X=88
                if event.state & 0x4:  # Control is pressed
                    if event.keycode == 67:  # C
                        return _copy()
                    if event.keycode == 86:  # V
                        return _paste()
                    if event.keycode == 88:  # X
                        return _cut()
                    if event.keycode == 65:  # A
                        return _select_all()
            except Exception:
                pass
            return None
        widget.bind("<Control-KeyPress>", _ctrl_keypress)
    
    entries = {}
    form = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)
    form.grid_columnconfigure(0, weight=1)
    form.grid_columnconfigure(1, weight=1)
    form.grid_columnconfigure(2, weight=1)

    initial_cols = 3
    cells = []
    cells_meta = []
    for idx, (field_name, persian_label, field_type) in enumerate(fields):
        col = (initial_cols - 1) - (idx % initial_cols)
        row = idx // initial_cols
        cell = tk.Frame(form, bg=theme_colors["bg_main"], highlightbackground=theme_colors["border"], highlightthickness=1)
        cell.grid(row=row, column=col, sticky="nsew", padx=12, pady=8)
        cell.grid_columnconfigure(0, weight=1)
        cell.grid_columnconfigure(1, weight=0)
        cell.grid_rowconfigure(0, weight=1)
        cells.append(cell)

        label = tk.Label(cell, text=persian_label, font=("Tahoma", 12),
                         bg=theme_colors["bg_main"], fg=theme_colors["fg_label"],
                         anchor="e", width=18)
        label.grid(row=0, column=1, sticky="e", padx=(0, 8))
        
        if field_type == "entry":
            # برای فیلدهای متنی طولانی از Text widget استفاده می‌کنیم
            long_text_fields = ["Ma_DocsPath", "Te_DocFolder"]
            
            if field_name in long_text_fields:
                # استفاده از Text widget برای فیلدهای متنی طولانی
                text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                      insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                      height=3, wrap="word", highlightthickness=1, 
                                      highlightbackground=theme_colors["border"], highlightcolor=theme_colors["fg_info"])
                text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
                text_widget.tag_add("rtl", "1.0", "end")
                def _reapply_rtl_tag(event=None, w=text_widget):
                    try:
                        w.tag_add("rtl", "1.0", "end-1c")
                        w.edit_modified(False)
                    except Exception:
                        pass
                text_widget.bind("<<Modified>>", _reapply_rtl_tag)
                text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(text_widget, is_text=True)
                entries[field_name] = text_widget
                cells_meta.append({"col": col, "label": label, "widget": text_widget})
            else:
                entry = tk.Entry(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                 insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                 justify="right", highlightthickness=1, highlightbackground=theme_colors["border"],
                                 highlightcolor=theme_colors["fg_info"])
                entry.grid(row=0, column=0, sticky="ew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(entry, is_text=False)
                entries[field_name] = entry
                cells_meta.append({"col": col, "label": label, "widget": entry})
        else:
            text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                   insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=2,
                                   height=4, wrap="word")
            text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
            text_widget.tag_add("rtl", "1.0", "end")
            def _reapply_rtl_tag(event=None, w=text_widget):
                try:
                    w.tag_add("rtl", "1.0", "end-1c")
                    w.edit_modified(False)
                except Exception:
                    pass
            text_widget.bind("<<Modified>>", _reapply_rtl_tag)
            text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=6)
            _attach_clipboard_bindings(text_widget, is_text=True)
            entries[field_name] = text_widget
            cells_meta.append({"col": col, "label": label, "widget": text_widget})
    
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="right", fill="both", expand=True)
    
    scrollbar.configure(troughcolor=theme_colors.get("bg_header", theme_colors["bg_secondary"]), 
                       bg=theme_colors["bg_selected"], 
                       activebackground=theme_colors["fg_info"])
    
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    # اتصال سراسری برای چرخ‌ماوس (و لغوشدن در تغییر نما)
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    action_row = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    action_row.pack(fill=tk.X, pady=10)
    submit_btn = tk.Button(action_row, text="✅ ثبت", command=lambda: add_record(entries),
                           font=("Tahoma", 12, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=6,
                           activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    submit_btn.pack(side=tk.RIGHT, padx=(0, 6))
 
    if is_edit:
        def print_record_specifications():
            """Launch print2.py with current record code"""
            try:
                # Get the current record code from the form
                code = entries['Ma_Code'].get().strip()
                if not code:
                    messagebox.showwarning("هشدار", "کد محصول در دسترس نیست")
                    return
                
                # Validate that the code exists in database
                try:
                    mycursor.execute("SELECT Ma_Name FROM Machines WHERE Ma_Code = %s", (to_int(code),))
                    result = mycursor.fetchone()
                    if not result:
                        messagebox.showwarning("هشدار", "رکوردی با این کد در دیتابیس یافت نشد")
                        return
                except Exception as db_error:
                    messagebox.showerror("خطا", f"خطا در بررسی دیتابیس: {str(db_error)}")
                    return
                
                # استفاده از تابع import شده به جای subprocess
                run_print2(code, db_config=DB_CONFIG)
                
            except Exception as e:
                messagebox.showerror("خطا", f"خطا در اجرای پیش‌نمایش: {str(e)}")
        

        
        print_btn = tk.Button(action_row, text="🖨️ چاپ مشخصات", command=print_record_specifications,
                              font=("Tahoma", 12, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=10, pady=6,
                              activebackground="#06b6d4", activeforeground="#ffffff")
        print_btn.pack(side=tk.RIGHT, padx=(0, 6))
        
        del_btn = tk.Button(action_row, text="🗑️ حذف", command=lambda: delete_record(entries),
                            font=("Tahoma", 12, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                            relief=tk.RAISED, bd=2, padx=10, pady=6,
                            activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        del_btn.pack(side=tk.RIGHT)

    # Dynamic alignment: make label+input tails align per column
    pad_between = 8
    measure_font = tkfont.Font(family="Tahoma", size=12)

    def adjust_columns(event=None):
        try:
            form.update_idletasks()
            available = max(1, form.winfo_width())
            per_col_available = max(180, int((available - (initial_cols - 1) * 24) / initial_cols))
            for col in range(initial_cols):
                metas = [m for m in cells_meta if m["col"] == col]
                if not metas:
                    continue
                max_combined = 0
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    ew = m["widget"].winfo_reqwidth()
                    combined = lw + pad_between + ew
                    if combined > max_combined:
                        max_combined = combined
                # همیشه به قدری فضا در نظر بگیر که متن لیبل زیر باکس نرود
                target = max(per_col_available, max_combined)
                # Boost leftmost visual column (RTL → col==initial_cols-1 is rightmost, col==0 is leftmost in grid; we mapped col as (initial_cols-1)-(idx%initial_cols))
                # Therefore the visual leftmost corresponds to grid col==0 → original col value 0
                if col == 0:
                    target = min(per_col_available + 30, max_combined + 30)
                char_px = max(1, measure_font.measure("0"))
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    desired_pixels = max(60, target - pad_between - lw - 24)
                    new_chars = max(8, int(desired_pixels / char_px))
                    try:
                        m["widget"].config(width=new_chars)
                    except Exception:
                        pass
        except Exception:
            pass

    form.bind("<Configure>", adjust_columns)
    root.after(0, adjust_columns)
    
    # Helpers for numeric normalization (shared between add and edit)
    def normalize_number_str(s: str) -> str:
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        trans = {}
        for p, l in zip(persian_digits, latin_digits):
            trans[p] = l
        for a, l in zip(arabic_digits, latin_digits):
            trans[a] = l
        return s.translate(str.maketrans(trans))

    def to_int(value_str: str) -> int:
        try:
            v = normalize_number_str(value_str)
            if not v:
                return 0
            # محدوده INT در SQL Server: -2,147,483,648 تا 2,147,483,647
            int_value = int(v)
            INT_MIN = -2147483648
            INT_MAX = 2147483647
            if int_value < INT_MIN:
                raise ValueError(f"مقدار {int_value} از حداقل مجاز ({INT_MIN}) کمتر است")
            if int_value > INT_MAX:
                raise ValueError(f"مقدار {int_value} از حداکثر مجاز ({INT_MAX}) بیشتر است")
            return int_value
        except ValueError as ve:
            # اگر خطای validation باشد، آن را دوباره raise می‌کنیم
            raise ve
        except Exception:
            return 0

    def to_float(value_str: str) -> float:
        try:
            v = normalize_number_str(value_str).replace('/', '.').replace('\u066b', '.')
            return float(v) if v else 0.0
        except Exception:
            return 0.0

    original_code_for_update = None
    
    
    def add_record(entries):
        try:
            
            # normalize digits for numeric fields (handles Persian/Arabic digits)
            def normalize_number_str(s: str) -> str:
                persian_digits = "۰۱۲۳۴۵۶۷۸۹"
                arabic_digits = "٠١٢٣٤٥٦٧٨٩"
                latin_digits = "0123456789"
                trans = {}
                for p, l in zip(persian_digits, latin_digits):
                    trans[p] = l
                for a, l in zip(arabic_digits, latin_digits):
                    trans[a] = l
                return s.translate(str.maketrans(trans))

            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):

                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:

                    values[field_name] = widget.get().strip()
            

            sql = """INSERT INTO Machines (
                Ma_Code, Ma_Name, Ma_Usage, Ma_Brand, Ma_Model, Ma_Origin, 
                Ma_WGP, Ma_MYear, Ma_DepFact, Ma_IPlace, Ma_IDate, 
                Ma_PKwH, Ma_PKwL, Ma_WM3H, Ma_WM3L, Ma_GM3H, Ma_GM3L, 
                Ma_DocsPath, Ma_WkHour, Ma_WkCount, Ma_WkTag1, Ma_WkTag2, Ma_Note
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )"""
            

            data = []
            for field_name in [
                'Ma_Code', 'Ma_Name', 'Ma_Usage', 'Ma_Brand', 'Ma_Model', 'Ma_Origin',
                'Ma_WGP', 'Ma_MYear', 'Ma_DepFact', 'Ma_IPlace', 'Ma_IDate',
                'Ma_PKwH', 'Ma_PKwL', 'Ma_WM3H', 'Ma_WM3L', 'Ma_GM3H', 'Ma_GM3L',
                'Ma_DocsPath', 'Ma_WkHour', 'Ma_WkCount', 'Ma_WkTag1', 'Ma_WkTag2', 'Ma_Note'
            ]:
                value = values.get(field_name, '')
                

                if field_name in ['Ma_Code', 'Ma_MYear', 'Ma_DepFact', 'Ma_WkTag1', 'Ma_WkTag2']:
                    try:
                        v = normalize_number_str(value)
                        data.append(int(v) if v else 0)
                    except ValueError:
                        data.append(0)
                elif field_name in ['Ma_PKwH', 'Ma_PKwL', 'Ma_WM3H', 'Ma_WM3L', 'Ma_GM3H', 'Ma_GM3L', 'Ma_WkHour', 'Ma_WkCount']:
                    try:
                        v = normalize_number_str(value).replace('/', '.').replace('\u066b', '.')
                        data.append(float(v) if v else 0.0)
                    except ValueError:
                        data.append(0.0)
                else:
                    data.append(value if value else '')
            

            mycursor.execute(sql, data)
            mydb.commit()
            

            for widget in entries.values():
                if isinstance(widget, tk.Text):
                    widget.delete("1.0", tk.END)
                else:
                    widget.delete(0, tk.END)
            
            messagebox.showinfo("موفقیت", "رکورد با موفقیت به دیتابیس اضافه شد")
            # پس از ثبت موفق، برگشت به پیش‌نمایش و نمایش رکوردها
            open_machine_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در ذخیره اطلاعات: {str(e)}")
        
    def edit_record(entries):
        try:

            code_text = entries['Ma_Code'].get().strip()
            if not code_text:
                messagebox.showwarning("هشدار", "لطفاً کد ماشین را وارد کنید")
                return

            # Gather values from form
            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):
                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:
                    values[field_name] = widget.get().strip()

            # Build update including Ma_Code change
            sql = """UPDATE Machines SET 
                Ma_Code=%s, Ma_Name=%s, Ma_Usage=%s, Ma_Brand=%s, Ma_Model=%s, Ma_Origin=%s,
                Ma_WGP=%s, Ma_MYear=%s, Ma_DepFact=%s, Ma_IPlace=%s, Ma_IDate=%s,
                Ma_PKwH=%s, Ma_PKwL=%s, Ma_WM3H=%s, Ma_WM3L=%s, Ma_GM3H=%s, Ma_GM3L=%s,
                Ma_DocsPath=%s, Ma_WkHour=%s, Ma_WkCount=%s, Ma_WkTag1=%s, Ma_WkTag2=%s, Ma_Note=%s
                WHERE Ma_Code=%s"""

            data = []
            # Ma_Code (new value)
            data.append(to_int(values.get('Ma_Code', '')))
            # Rest of fields in defined order
            for field_name in [
                'Ma_Name', 'Ma_Usage', 'Ma_Brand', 'Ma_Model', 'Ma_Origin',
                'Ma_WGP', 'Ma_MYear', 'Ma_DepFact', 'Ma_IPlace', 'Ma_IDate',
                'Ma_PKwH', 'Ma_PKwL', 'Ma_WM3H', 'Ma_WM3L', 'Ma_GM3H', 'Ma_GM3L',
                'Ma_DocsPath', 'Ma_WkHour', 'Ma_WkCount', 'Ma_WkTag1', 'Ma_WkTag2', 'Ma_Note'
            ]:
                value = values.get(field_name, '')
                if field_name in ['Ma_MYear', 'Ma_DepFact', 'Ma_WkTag1', 'Ma_WkTag2']:
                    data.append(to_int(value))
                elif field_name in ['Ma_PKwH', 'Ma_PKwL', 'Ma_WM3H', 'Ma_WM3L', 'Ma_GM3H', 'Ma_GM3L', 'Ma_WkHour', 'Ma_WkCount']:
                    data.append(to_float(value))
                else:
                    data.append(value if value else '')

            where_code = original_code_for_update if original_code_for_update is not None else to_int(code_text)
            data.append(where_code)

            mycursor.execute(sql, data)
            mydb.commit()

            messagebox.showinfo("موفقیت", "اطلاعات رکورد با موفقیت به‌روزرسانی شد")
            # Return to preview page immediately after successful edit
            open_machine_preview()

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در عملیات ویرایش: {str(e)}")
        
    def delete_record(entries):
        try:

            code = entries['Ma_Code'].get().strip()
            
            if not code:
                messagebox.showwarning("هشدار", "لطفاً کد ماشین را وارد کنید")
                return
            

            check_sql = "SELECT Ma_Name FROM Machines WHERE Ma_Code = %s"
            mycursor.execute(check_sql, (to_int(code),))
            result = mycursor.fetchone()
            
            if not result:
                messagebox.showwarning("هشدار", "رکوردی با این کد یافت نشد")
                return
            

            machine_name = result[0] if result[0] else "نامشخص"
            confirm = messagebox.askyesno("تأیید حذف", 
                                        f"آیا مطمئن هستید که می‌خواهید ماشین '{machine_name}' با کد {code} را حذف کنید؟")
            
            if confirm:

                delete_sql = "DELETE FROM Machines WHERE Ma_Code = %s"
                mycursor.execute(delete_sql, (to_int(code),))
                mydb.commit()
                
                messagebox.showinfo("موفقیت", f"رکورد با کد {code} با موفقیت حذف شد")
                # Return to preview page immediately after successful deletion
                open_machine_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف رکورد: {str(e)}")

    # If called in edit mode with a selected code, prefill fields and switch submit to update
    if is_edit and prefill_code is not None:
        try:
            submit_btn.config(text="ویرایش", command=lambda: edit_record(entries))
            original_code_for_update = to_int(str(prefill_code))
            # Set code
            if 'Ma_Code' in entries:
                entries['Ma_Code'].delete(0, tk.END)
                entries['Ma_Code'].insert(0, str(prefill_code))
            # Load data silently
            sql = """SELECT Ma_Code, Ma_Name, Ma_Usage, Ma_Brand, Ma_Model, Ma_Origin,
                     Ma_WGP, Ma_MYear, Ma_DepFact, Ma_IPlace, Ma_IDate,
                     Ma_PKwH, Ma_PKwL, Ma_WM3H, Ma_WM3L, Ma_GM3H, Ma_GM3L,
                     Ma_DocsPath, Ma_WkHour, Ma_WkCount, Ma_WkTag1, Ma_WkTag2, Ma_Note
                     FROM Machines WHERE Ma_Code = %s"""
            mycursor.execute(sql, (to_int(str(prefill_code)),))
            result = mycursor.fetchone()
            if result:
                field_names = [
                    'Ma_Code', 'Ma_Name', 'Ma_Usage', 'Ma_Brand', 'Ma_Model', 'Ma_Origin',
                    'Ma_WGP', 'Ma_MYear', 'Ma_DepFact', 'Ma_IPlace', 'Ma_IDate',
                    'Ma_PKwH', 'Ma_PKwL', 'Ma_WM3H', 'Ma_WM3L', 'Ma_GM3H', 'Ma_GM3L',
                    'Ma_DocsPath', 'Ma_WkHour', 'Ma_WkCount', 'Ma_WkTag1', 'Ma_WkTag2', 'Ma_Note'
                ]
                for i, field_name in enumerate(field_names):
                    widget = entries[field_name]
                    value = "" if result[i] is None else str(result[i])
                    if isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                        widget.insert("1.0", value)
                        try:
                            widget.tag_add("rtl", "1.0", "end-1c")
                        except Exception:
                            pass
                    else:
                        widget.delete(0, tk.END)
                        widget.insert(0, value)
        except Exception:
            pass


def open_technician_database(prefill_code=None, is_edit=False):
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass

    theme_colors = get_theme()
    for widget in content_root.winfo_children():
        widget.destroy()
    
    header_frame = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=80)
    header_frame.pack(fill=tk.X, padx=0, pady=0)
    header_frame.pack_propagate(False)
    
    header_title = tk.Label(header_frame, text="📋 اطلاعات تکنسین", 
                           font=("Tahoma", 12), 
                           bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_info"],
                           justify="center")
    header_title.pack(expand=True)
    
    back_button = tk.Button(header_frame, text="◀بازگشت", command=open_technician_preview,
                           font=("Tahoma", 10),
                           bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                           relief=tk.RAISED, bd=2,
                           padx=14, pady=6,
                           activebackground=theme_colors["bg_selected"],
                           activeforeground="#ffffff")
    back_button.pack(side=tk.LEFT, padx=10)
    
    content_frame = tk.Frame(content_root, bg=theme_colors["bg_main"])
    content_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 0), pady=(10, 20))
    
    canvas = tk.Canvas(content_frame, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    fields = [
        ("Te_Code", "کد", "entry"),
        ("Te_Name", "نام", "entry"),
        ("Te_Expertise", "تخصص", "entry"),
        ("Te_Group", "گروه کاری", "entry"),
        ("Te_EYear", "سال استخدام", "entry"),
        ("Te_Rank", "رتبه", "entry"),
        ("Te_SDone", "انجام کار\nموفق", "entry"),
        ("Te_Failed", "انجام کار\nناموفق", "entry"),
        ("Te_Note", "توضیحات", "text"),
        ("Te_DocFolder", "مسیر نگهداری\nمستندات", "entry")
    ]
    
    # فعال‌سازی کپی/پیست برای تمام ورودی‌ها و متن‌ها
    def _attach_clipboard_bindings(widget, is_text=False):
        def _copy(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
            return "break"
        def _cut(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
            return "break"
        def _paste(event=None):
            try:
                data = root.clipboard_get()
            except Exception:
                data = ""
            try:
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
                widget.insert(tk.INSERT, data)
            except Exception:
                pass
            return "break"
        def _select_all(event=None):
            try:
                if is_text:
                    widget.tag_add("sel", "1.0", "end-1c")
                    widget.mark_set("insert", "end-1c")
                else:
                    widget.select_range(0, tk.END)
                    widget.icursor(tk.END)
            except Exception:
                pass
            return "break"
        # کلیدهای پرکاربرد (ممکن است روی برخی چیدمان‌ها کار نکنند، اما حفظ می‌شوند)
        widget.bind("<Control-c>", _copy)
        widget.bind("<Control-C>", _copy)
        widget.bind("<Control-x>", _cut)
        widget.bind("<Control-X>", _cut)
        widget.bind("<Control-v>", _paste)
        widget.bind("<Control-V>", _paste)
        widget.bind("<Control-a>", _select_all)
        widget.bind("<Control-A>", _select_all)
        widget.bind("<Control-Insert>", _copy)
        widget.bind("<Shift-Insert>", _paste)
        widget.bind("<Shift-Delete>", _cut)
        # هندل‌کننده مستقل از چیدمان صفحه کلید (کلیدهای مجازی ویندوز)
        def _ctrl_keypress(event):
            try:
                # VK codes on Windows: A=65, C=67, V=86, X=88
                if event.state & 0x4:  # Control is pressed
                    if event.keycode == 67:  # C
                        return _copy()
                    if event.keycode == 86:  # V
                        return _paste()
                    if event.keycode == 88:  # X
                        return _cut()
                    if event.keycode == 65:  # A
                        return _select_all()
            except Exception:
                pass
            return None
        widget.bind("<Control-KeyPress>", _ctrl_keypress)
    
    entries = {}
    form = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)
    form.grid_columnconfigure(0, weight=1)
    form.grid_columnconfigure(1, weight=1)
    form.grid_columnconfigure(2, weight=1)

    initial_cols = 3
    cells = []
    cells_meta = []
    for idx, (field_name, persian_label, field_type) in enumerate(fields):
        col = (initial_cols - 1) - (idx % initial_cols)
        row = idx // initial_cols
        cell = tk.Frame(form, bg=theme_colors["bg_main"], highlightbackground=theme_colors["border"], highlightthickness=1)
        cell.grid(row=row, column=col, sticky="nsew", padx=12, pady=8)
        cell.grid_columnconfigure(0, weight=1)
        cell.grid_columnconfigure(1, weight=0)
        cell.grid_rowconfigure(0, weight=1)
        cells.append(cell)

        label = tk.Label(cell, text=persian_label, font=("Tahoma", 12),
                         bg=theme_colors["bg_main"], fg=theme_colors["fg_label"],
                         anchor="e", width=18)
        label.grid(row=0, column=1, sticky="e", padx=(0, 8))
        
        if field_type == "entry":
            # برای فیلدهای متنی طولانی از Text widget استفاده می‌کنیم
            long_text_fields = ["Ma_DocsPath", "Te_DocFolder"]
            
            if field_name in long_text_fields:
                # استفاده از Text widget برای فیلدهای متنی طولانی
                text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                      insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                      height=3, wrap="word", highlightthickness=1, 
                                      highlightbackground=theme_colors["border"], highlightcolor=theme_colors["fg_info"])
                text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
                text_widget.tag_add("rtl", "1.0", "end")
                def _reapply_rtl_tag(event=None, w=text_widget):
                    try:
                        w.tag_add("rtl", "1.0", "end-1c")
                        w.edit_modified(False)
                    except Exception:
                        pass
                text_widget.bind("<<Modified>>", _reapply_rtl_tag)
                text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(text_widget, is_text=True)
                entries[field_name] = text_widget
                cells_meta.append({"col": col, "label": label, "widget": text_widget})
            else:
                entry = tk.Entry(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                 insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                 justify="right", highlightthickness=1, highlightbackground=theme_colors["border"],
                                 highlightcolor=theme_colors["fg_info"])
                entry.grid(row=0, column=0, sticky="ew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(entry, is_text=False)
                entries[field_name] = entry
                cells_meta.append({"col": col, "label": label, "widget": entry})
        else:
            text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                   insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=2,
                                   height=4, wrap="word")
            text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
            text_widget.tag_add("rtl", "1.0", "end")
            def _reapply_rtl_tag(event=None, w=text_widget):
                try:
                    w.tag_add("rtl", "1.0", "end-1c")
                    w.edit_modified(False)
                except Exception:
                    pass
            text_widget.bind("<<Modified>>", _reapply_rtl_tag)
            text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=6)
            _attach_clipboard_bindings(text_widget, is_text=True)
            entries[field_name] = text_widget
            cells_meta.append({"col": col, "label": label, "widget": text_widget})
    
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="right", fill="both", expand=True)
    
    scrollbar.configure(troughcolor=theme_colors.get("bg_header", theme_colors["bg_secondary"]), 
                       bg=theme_colors["bg_selected"], 
                       activebackground=theme_colors["fg_info"])
    
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    # اتصال سراسری برای چرخ‌ماوس (و لغوشدن در تغییر نما)
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    action_row = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    action_row.pack(fill=tk.X, pady=10)
    submit_btn = tk.Button(action_row, text="✅ ثبت", command=lambda: add_record(entries),
                           font=("Tahoma", 12, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=6,
                           activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    submit_btn.pack(side=tk.RIGHT, padx=(0, 6))

    if is_edit:
        def print_record_specifications():
            """Launch print2.py with current record code"""
            try:
                # Get the current record code from the form
                code = entries['Te_Code'].get().strip()
                if not code:
                    messagebox.showwarning("هشدار", "کد تکنسین در دسترس نیست")
                    return
                
                # Validate that the code exists in database
                try:
                    mycursor.execute("SELECT Te_Name FROM Technicians WHERE Te_Code = %s", (to_int(code),))
                    result = mycursor.fetchone()
                    if not result:
                        messagebox.showwarning("هشدار", "تکنسینی با این کد در دیتابیس یافت نشد")
                        return
                except Exception as db_error:
                    messagebox.showerror("خطا", f"خطا در بررسی دیتابیس: {str(db_error)}")
                    return
                
                # استفاده از تابع import شده به جای subprocess
                run_print2(code, db_config=DB_CONFIG)
                
            except Exception as e:
                messagebox.showerror("خطا", f"خطا در اجرای پیش‌نمایش: {str(e)}")
        
        print_btn = tk.Button(action_row, text="🖨️ چاپ مشخصات", command=print_record_specifications,
                              font=("Tahoma", 12, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=10, pady=6,
                              activebackground="#06b6d4", activeforeground="#ffffff")
        print_btn.pack(side=tk.RIGHT, padx=(0, 6))
        
        del_btn = tk.Button(action_row, text="🗑️ حذف", command=lambda: delete_record(entries),
                            font=("Tahoma", 12, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                            relief=tk.RAISED, bd=2, padx=10, pady=6,
                            activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        del_btn.pack(side=tk.RIGHT)

    # Dynamic alignment: make label+input tails align per column
    pad_between = 8
    measure_font = tkfont.Font(family="Tahoma", size=10)

    def adjust_columns(event=None):
        try:
            form.update_idletasks()
            available = max(1, form.winfo_width())
            per_col_available = max(180, int((available - (initial_cols - 1) * 24) / initial_cols))
            for col in range(initial_cols):
                metas = [m for m in cells_meta if m["col"] == col]
                if not metas:
                    continue
                max_combined = 0
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    ew = m["widget"].winfo_reqwidth()
                    combined = lw + pad_between + ew
                    if combined > max_combined:
                        max_combined = combined
                # در فرم تکنسین‌ها ستون راست (col==2) را کوتاه‌تر نگه می‌داریم تا ستون وسط زیر آن قایم نشود
                if col == initial_cols - 1:
                    target = min(per_col_available, max_combined)
                else:
                    target = max(per_col_available, max_combined)
                # Boost leftmost visual column (RTL → col==initial_cols-1 is rightmost, col==0 is leftmost in grid; we mapped col as (initial_cols-1)-(idx%initial_cols))
                # Therefore the visual leftmost corresponds to grid col==0 → original col value 0
                if col == 0:
                    target = min(per_col_available + 30, max_combined + 30)
                char_px = max(1, measure_font.measure("0"))
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    desired_pixels = max(60, target - pad_between - lw - 24)
                    new_chars = max(8, int(desired_pixels / char_px))
                    try:
                        m["widget"].config(width=new_chars)
                    except Exception:
                        pass
        except Exception:
            pass

    form.bind("<Configure>", adjust_columns)
    root.after(0, adjust_columns)
    
    # Helpers for numeric normalization (shared between add and edit)
    def normalize_number_str(s: str) -> str:
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        trans = {}
        for p, l in zip(persian_digits, latin_digits):
            trans[p] = l
        for a, l in zip(arabic_digits, latin_digits):
            trans[a] = l
        return s.translate(str.maketrans(trans))

    def to_int(value_str: str) -> int:
        try:
            v = normalize_number_str(value_str)
            if not v:
                return 0
            # محدوده INT در SQL Server: -2,147,483,648 تا 2,147,483,647
            int_value = int(v)
            INT_MIN = -2147483648
            INT_MAX = 2147483647
            if int_value < INT_MIN:
                raise ValueError(f"مقدار {int_value} از حداقل مجاز ({INT_MIN}) کمتر است")
            if int_value > INT_MAX:
                raise ValueError(f"مقدار {int_value} از حداکثر مجاز ({INT_MAX}) بیشتر است")
            return int_value
        except ValueError as ve:
            # اگر خطای validation باشد، آن را دوباره raise می‌کنیم
            raise ve
        except Exception:
            return 0

    def to_float(value_str: str) -> float:
        try:
            v = normalize_number_str(value_str).replace('/', '.').replace('\u066b', '.')
            return float(v) if v else 0.0
        except Exception:
            return 0.0

    original_code_for_update = None
    
    
    def add_record(entries):
        try:
            
            # normalize digits for numeric fields (handles Persian/Arabic digits)
            def normalize_number_str(s: str) -> str:
                persian_digits = "۰۱۲۳۴۵۶۷۸۹"
                arabic_digits = "٠١٢٣٤٥٦٧٨٩"
                latin_digits = "0123456789"
                trans = {}
                for p, l in zip(persian_digits, latin_digits):
                    trans[p] = l
                for a, l in zip(arabic_digits, latin_digits):
                    trans[a] = l
                return s.translate(str.maketrans(trans))

            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):

                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:

                    values[field_name] = widget.get().strip()
            

            sql = """INSERT INTO Technicians (
                Te_Code, Te_Name, Te_Expertise, Te_Group, Te_EYear, Te_Rank, 
                Te_SDone, Te_Failed, Te_Note, Te_DocFolder
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )"""
            

            data = []
            for field_name in [
                'Te_Code', 'Te_Name', 'Te_Expertise', 'Te_Group', 'Te_EYear', 'Te_Rank',
                'Te_SDone', 'Te_Failed', 'Te_Note', 'Te_DocFolder'
            ]:
                value = values.get(field_name, '')
                

                if field_name in ['Te_Code', 'Te_EYear', 'Te_Rank', 'Te_SDone', 'Te_Failed']:
                    try:
                        v = normalize_number_str(value)
                        data.append(int(v) if v else 0)
                    except ValueError:
                        data.append(0)
                else:
                    data.append(value if value else '')
            

            mycursor.execute(sql, data)
            mydb.commit()
            

            for widget in entries.values():
                if isinstance(widget, tk.Text):
                    widget.delete("1.0", tk.END)
                else:
                    widget.delete(0, tk.END)
            
            messagebox.showinfo("موفقیت", "رکورد تکنسین با موفقیت به دیتابیس اضافه شد")
            # پس از ثبت موفق، برگشت به پیش‌نمایش و نمایش رکوردها
            open_technician_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در ذخیره اطلاعات: {str(e)}")
        
    def edit_record(entries):
        try:

            code_text = entries['Te_Code'].get().strip()
            if not code_text:
                messagebox.showwarning("هشدار", "لطفاً کد تکنسین را وارد کنید")
                return

            # Gather values from form
            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):
                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:
                    values[field_name] = widget.get().strip()

            # Build update including Te_Code change
            sql = """UPDATE Technicians SET 
                Te_Code=%s, Te_Name=%s, Te_Expertise=%s, Te_Group=%s, Te_EYear=%s, Te_Rank=%s,
                Te_SDone=%s, Te_Failed=%s, Te_Note=%s, Te_DocFolder=%s
                WHERE Te_Code=%s"""

            data = []
            # Te_Code (new value)
            data.append(to_int(values.get('Te_Code', '')))
            # Rest of fields in defined order
            for field_name in [
                'Te_Name', 'Te_Expertise', 'Te_Group', 'Te_EYear', 'Te_Rank',
                'Te_SDone', 'Te_Failed', 'Te_Note', 'Te_DocFolder'
            ]:
                value = values.get(field_name, '')
                if field_name in ['Te_EYear', 'Te_Rank', 'Te_SDone', 'Te_Failed']:
                    data.append(to_int(value))
                else:
                    data.append(value if value else '')

            where_code = original_code_for_update if original_code_for_update is not None else to_int(code_text)
            data.append(where_code)

            mycursor.execute(sql, data)
            mydb.commit()

            messagebox.showinfo("موفقیت", "اطلاعات تکنسین با موفقیت به‌روزرسانی شد")
            # Return to preview page immediately after successful edit
            open_technician_preview()

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در عملیات ویرایش: {str(e)}")
        
    def delete_record(entries):
        try:

            code = entries['Te_Code'].get().strip()
            
            if not code:
                messagebox.showwarning("هشدار", "لطفاً کد تکنسین را وارد کنید")
                return
            

            check_sql = "SELECT Te_Name FROM Technicians WHERE Te_Code = %s"
            mycursor.execute(check_sql, (to_int(code),))
            result = mycursor.fetchone()
            
            if not result:
                messagebox.showwarning("هشدار", "تکنسینی با این کد یافت نشد")
                return
            

            technician_name = result[0] if result[0] else "نامشخص"
            confirm = messagebox.askyesno("تأیید حذف", 
                                        f"آیا مطمئن هستید که می‌خواهید تکنسین '{technician_name}' با کد {code} را حذف کنید؟")
            
            if confirm:

                delete_sql = "DELETE FROM Technicians WHERE Te_Code = %s"
                mycursor.execute(delete_sql, (to_int(code),))
                mydb.commit()
                
                messagebox.showinfo("موفقیت", f"رکورد تکنسین با کد {code} با موفقیت حذف شد")
                # Return to preview page immediately after successful deletion
                open_technician_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف رکورد: {str(e)}")

    # If called in edit mode with a selected code, prefill fields and switch submit to update
    if is_edit and prefill_code is not None:
        try:
            submit_btn.config(text="ویرایش", command=lambda: edit_record(entries))
            original_code_for_update = to_int(str(prefill_code))
            # Set code
            if 'Te_Code' in entries:
                entries['Te_Code'].delete(0, tk.END)
                entries['Te_Code'].insert(0, str(prefill_code))
            # Load data silently
            sql = """SELECT Te_Code, Te_Name, Te_Expertise, Te_Group, Te_EYear, Te_Rank,
                     Te_SDone, Te_Failed, Te_Note, Te_DocFolder
                     FROM Technicians WHERE Te_Code = %s"""
            mycursor.execute(sql, (to_int(str(prefill_code)),))
            result = mycursor.fetchone()
            if result:
                field_names = [
                    'Te_Code', 'Te_Name', 'Te_Expertise', 'Te_Group', 'Te_EYear', 'Te_Rank',
                    'Te_SDone', 'Te_Failed', 'Te_Note', 'Te_DocFolder'
                ]
                for i, field_name in enumerate(field_names):
                    widget = entries[field_name]
                    value = "" if result[i] is None else str(result[i])
                    if isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                        widget.insert("1.0", value)
                        try:
                            widget.tag_add("rtl", "1.0", "end-1c")
                        except Exception:
                            pass
                    else:
                        widget.delete(0, tk.END)
                        widget.insert(0, value)
        except Exception:
            pass


def open_material_database(prefill_code=None, is_edit=False):
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass

    theme_colors = get_theme()
    for widget in content_root.winfo_children():
        widget.destroy()
    
    header_frame = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=80)
    header_frame.pack(fill=tk.X, padx=0, pady=0)
    header_frame.pack_propagate(False)
    
    header_title = tk.Label(header_frame, text="📋 اطلاعات مواد", 
                           font=("Tahoma", 12), 
                           bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_info"],
                           justify="center")
    header_title.pack(expand=True)
    
    back_button = tk.Button(header_frame, text="◀بازگشت", command=open_material_preview,
                           font=("Tahoma", 10),
                           bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                           relief=tk.RAISED, bd=2,
                           padx=14, pady=6,
                           activebackground=theme_colors["bg_selected"],
                           activeforeground="#ffffff")
    back_button.pack(side=tk.LEFT, padx=10)
    
    content_frame = tk.Frame(content_root, bg=theme_colors["bg_main"])
    content_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 0), pady=(10, 20))
    
    canvas = tk.Canvas(content_frame, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    fields = [
        ("Mt_Code", "کد", "entry"),
        ("Mt_Name", "نام", "entry"),
        ("Mt_Usage", "نوع مصرف", "entry"),
        ("Mt_Unit", "واحد", "entry"),
        ("Mt_InStack", "موجودی", "entry"),
        ("Mt_Limit", "حد سفارش", "entry"),
        ("Mt_Suplier", "تامین کننده", "entry"),
        ("Mt_LastPrice", "آخرین قیمت", "entry")
    ]
    
    # فعال‌سازی کپی/پیست برای تمام ورودی‌ها و متن‌ها
    def _attach_clipboard_bindings(widget, is_text=False):
        def _copy(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
            return "break"
        def _cut(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
            return "break"
        def _paste(event=None):
            try:
                data = root.clipboard_get()
            except Exception:
                data = ""
            try:
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
                widget.insert(tk.INSERT, data)
            except Exception:
                pass
            return "break"
        def _select_all(event=None):
            try:
                if is_text:
                    widget.tag_add("sel", "1.0", "end-1c")
                    widget.mark_set("insert", "end-1c")
                else:
                    widget.select_range(0, tk.END)
                    widget.icursor(tk.END)
            except Exception:
                pass
            return "break"
        widget.bind("<Control-c>", _copy)
        widget.bind("<Control-C>", _copy)
        widget.bind("<Control-x>", _cut)
        widget.bind("<Control-X>", _cut)
        widget.bind("<Control-v>", _paste)
        widget.bind("<Control-V>", _paste)
        widget.bind("<Control-a>", _select_all)
        widget.bind("<Control-A>", _select_all)
        widget.bind("<Control-Insert>", _copy)
        widget.bind("<Shift-Insert>", _paste)
        widget.bind("<Shift-Delete>", _cut)
        def _ctrl_keypress(event):
            try:
                if event.state & 0x4:  # Control is pressed
                    if event.keycode == 67:  # C
                        return _copy()
                    if event.keycode == 86:  # V
                        return _paste()
                    if event.keycode == 88:  # X
                        return _cut()
                    if event.keycode == 65:  # A
                        return _select_all()
            except Exception:
                pass
            return None
        widget.bind("<Control-KeyPress>", _ctrl_keypress)
    
    entries = {}
    form = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)
    form.grid_columnconfigure(0, weight=1)
    form.grid_columnconfigure(1, weight=1)
    form.grid_columnconfigure(2, weight=1)

    initial_cols = 3
    cells = []
    cells_meta = []
    for idx, (field_name, persian_label, field_type) in enumerate(fields):
        col = (initial_cols - 1) - (idx % initial_cols)
        row = idx // initial_cols
        cell = tk.Frame(form, bg=theme_colors["bg_main"], highlightbackground=theme_colors["border"], highlightthickness=1)
        cell.grid(row=row, column=col, sticky="nsew", padx=12, pady=8)
        cell.grid_columnconfigure(0, weight=1)
        cell.grid_columnconfigure(1, weight=0)
        cell.grid_rowconfigure(0, weight=1)
        cells.append(cell)

        label = tk.Label(cell, text=persian_label, font=("Tahoma", 12),
                         bg=theme_colors["bg_main"], fg=theme_colors["fg_label"],
                         anchor="e", width=18)
        label.grid(row=0, column=1, sticky="e", padx=(0, 8))
        
        entry = tk.Entry(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                         insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                         justify="right", highlightthickness=1, highlightbackground=theme_colors["border"],
                         highlightcolor=theme_colors["fg_info"])
        entry.grid(row=0, column=0, sticky="ew", ipadx=6, ipady=3)
        _attach_clipboard_bindings(entry, is_text=False)
        entries[field_name] = entry
        cells_meta.append({"col": col, "label": label, "widget": entry})
    
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="right", fill="both", expand=True)
    
    scrollbar.configure(troughcolor=theme_colors.get("bg_header", theme_colors["bg_secondary"]), 
                       bg=theme_colors["bg_selected"], 
                       activebackground=theme_colors["fg_info"])
    
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    action_row = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    action_row.pack(fill=tk.X, pady=10)
    submit_btn = tk.Button(action_row, text="✅ ثبت", command=lambda: add_record(entries),
                           font=("Tahoma", 12, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=6,
                           activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    submit_btn.pack(side=tk.RIGHT, padx=(0, 6))

    if is_edit:
        def print_record_specifications():
            """Launch print2.py with current record code"""
            try:
                # Get the current record code from the form
                code = entries['Mt_Code'].get().strip()
                if not code:
                    messagebox.showwarning("هشدار", "کد ماده در دسترس نیست")
                    return
                
                # Validate that the code exists in database
                try:
                    mycursor.execute("SELECT Mt_Name FROM Materials WHERE Mt_Code = %s", (to_int(code),))
                    result = mycursor.fetchone()
                    if not result:
                        messagebox.showwarning("هشدار", "ماده‌ای با این کد در دیتابیس یافت نشد")
                        return
                except Exception as db_error:
                    messagebox.showerror("خطا", f"خطا در بررسی دیتابیس: {str(db_error)}")
                    return
                
                # استفاده از تابع import شده به جای subprocess
                run_print2(code, db_config=DB_CONFIG)
                
            except Exception as e:
                messagebox.showerror("خطا", f"خطا در اجرای پیش‌نمایش: {str(e)}")
        
        print_btn = tk.Button(action_row, text="🖨️ چاپ مشخصات", command=print_record_specifications,
                              font=("Tahoma", 12, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=10, pady=6,
                              activebackground="#06b6d4", activeforeground="#ffffff")
        print_btn.pack(side=tk.RIGHT, padx=(0, 6))
        
        del_btn = tk.Button(action_row, text="🗑️ حذف", command=lambda: delete_record(entries),
                            font=("Tahoma", 12, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                            relief=tk.RAISED, bd=2, padx=10, pady=6,
                            activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        del_btn.pack(side=tk.RIGHT)

    # Dynamic alignment
    pad_between = 8
    measure_font = tkfont.Font(family="Tahoma", size=12)

    def adjust_columns(event=None):
        try:
            form.update_idletasks()
            available = max(1, form.winfo_width())
            per_col_available = max(180, int((available - (initial_cols - 1) * 24) / initial_cols))
            for col in range(initial_cols):
                metas = [m for m in cells_meta if m["col"] == col]
                if not metas:
                    continue
                max_combined = 0
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    ew = m["widget"].winfo_reqwidth()
                    combined = lw + pad_between + ew
                    if combined > max_combined:
                        max_combined = combined
                target = max(per_col_available, max_combined)
                if col == 0:
                    target = min(per_col_available + 30, max_combined + 30)
                char_px = max(1, measure_font.measure("0"))
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    desired_pixels = max(60, target - pad_between - lw - 24)
                    new_chars = max(8, int(desired_pixels / char_px))
                    try:
                        m["widget"].config(width=new_chars)
                    except Exception:
                        pass
        except Exception:
            pass

    form.bind("<Configure>", adjust_columns)
    root.after(0, adjust_columns)
    
    # Helpers for numeric normalization
    def normalize_number_str(s: str) -> str:
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        trans = {}
        for p, l in zip(persian_digits, latin_digits):
            trans[p] = l
        for a, l in zip(arabic_digits, latin_digits):
            trans[a] = l
        return s.translate(str.maketrans(trans))

    def to_int(value_str: str) -> int:
        try:
            v = normalize_number_str(value_str)
            if not v:
                return 0
            # محدوده INT در SQL Server: -2,147,483,648 تا 2,147,483,647
            int_value = int(v)
            INT_MIN = -2147483648
            INT_MAX = 2147483647
            if int_value < INT_MIN:
                raise ValueError(f"مقدار {int_value} از حداقل مجاز ({INT_MIN}) کمتر است")
            if int_value > INT_MAX:
                raise ValueError(f"مقدار {int_value} از حداکثر مجاز ({INT_MAX}) بیشتر است")
            return int_value
        except ValueError as ve:
            # اگر خطای validation باشد، آن را دوباره raise می‌کنیم
            raise ve
        except Exception:
            return 0

    def to_float(value_str: str) -> float:
        try:
            v = normalize_number_str(value_str).replace('/', '.').replace('\u066b', '.')
            return float(v) if v else 0.0
        except Exception:
            return 0.0

    original_code_for_update = None
    
    def add_record(entries):
        try:
            values = {}
            for field_name, widget in entries.items():
                values[field_name] = widget.get().strip()
            
            sql = """INSERT INTO Materials (
                Mt_Code, Mt_Name, Mt_Usage, Mt_Unit, Mt_InStack, Mt_Limit, 
                Mt_Suplier, Mt_LastPrice
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s
            )"""
            
            data = []
            for field_name in [
                'Mt_Code', 'Mt_Name', 'Mt_Usage', 'Mt_Unit', 'Mt_InStack', 'Mt_Limit',
                'Mt_Suplier', 'Mt_LastPrice'
            ]:
                value = values.get(field_name, '')
                
                if field_name in ['Mt_Code', 'Mt_InStack', 'Mt_Limit', 'Mt_LastPrice']:
                    data.append(to_int(value))
                else:
                    data.append(value if value else '')
            
            mycursor.execute(sql, data)
            mydb.commit()
            
            for widget in entries.values():
                widget.delete(0, tk.END)
            
            messagebox.showinfo("موفقیت", "رکورد ماده با موفقیت به دیتابیس اضافه شد")
            open_material_preview()
            
        except ValueError as ve:
            # خطای validation محدوده INT
            messagebox.showerror("خطا در اعتبارسنجی", f"{str(ve)}\n\nلطفاً مقادیر عددی را در محدوده مجاز وارد کنید:\nحداقل: -2,147,483,648\nحداکثر: 2,147,483,647")
        except Exception as e:
            error_msg = str(e)
            # بررسی خطای overflow در SQL Server
            if "overflow" in error_msg.lower() or "8115" in error_msg:
                messagebox.showerror("خطا در ذخیره اطلاعات", 
                    f"مقدار وارد شده برای یکی از فیلدهای عددی خیلی بزرگ است.\n\n"
                    f"لطفاً مقادیر را در محدوده مجاز وارد کنید:\n"
                    f"حداقل: -2,147,483,648\n"
                    f"حداکثر: 2,147,483,647\n\n"
                    f"خطا: {error_msg}")
            else:
                messagebox.showerror("خطا", f"خطا در ذخیره اطلاعات: {error_msg}")
        
    def edit_record(entries):
        try:
            code_text = entries['Mt_Code'].get().strip()
            if not code_text:
                messagebox.showwarning("هشدار", "لطفاً کد ماده را وارد کنید")
                return

            values = {}
            for field_name, widget in entries.items():
                values[field_name] = widget.get().strip()

            sql = """UPDATE Materials SET 
                Mt_Code=%s, Mt_Name=%s, Mt_Usage=%s, Mt_Unit=%s, Mt_InStack=%s, Mt_Limit=%s,
                Mt_Suplier=%s, Mt_LastPrice=%s
                WHERE Mt_Code=%s"""

            data = []
            data.append(to_int(values.get('Mt_Code', '')))
            for field_name in [
                'Mt_Name', 'Mt_Usage', 'Mt_Unit', 'Mt_InStack', 'Mt_Limit',
                'Mt_Suplier', 'Mt_LastPrice'
            ]:
                value = values.get(field_name, '')
                if field_name in ['Mt_InStack', 'Mt_Limit', 'Mt_LastPrice']:
                    data.append(to_int(value))
                elif field_name in ['Mt_RN1', 'Mt_RN2']:
                    data.append(to_float(value))
                else:
                    data.append(value if value else '')

            where_code = original_code_for_update if original_code_for_update is not None else to_int(code_text)
            data.append(where_code)

            mycursor.execute(sql, data)
            mydb.commit()

            messagebox.showinfo("موفقیت", "اطلاعات ماده با موفقیت به‌روزرسانی شد")
            open_material_preview()

        except ValueError as ve:
            # خطای validation محدوده INT
            messagebox.showerror("خطا در اعتبارسنجی", f"{str(ve)}\n\nلطفاً مقادیر عددی را در محدوده مجاز وارد کنید:\nحداقل: -2,147,483,648\nحداکثر: 2,147,483,647")
        except Exception as e:
            error_msg = str(e)
            # بررسی خطای overflow در SQL Server
            if "overflow" in error_msg.lower() or "8115" in error_msg:
                messagebox.showerror("خطا در به‌روزرسانی اطلاعات", 
                    f"مقدار وارد شده برای یکی از فیلدهای عددی خیلی بزرگ است.\n\n"
                    f"لطفاً مقادیر را در محدوده مجاز وارد کنید:\n"
                    f"حداقل: -2,147,483,648\n"
                    f"حداکثر: 2,147,483,647\n\n"
                    f"خطا: {error_msg}")
            else:
                messagebox.showerror("خطا", f"خطا در عملیات ویرایش: {error_msg}")
        
    def delete_record(entries):
        try:
            code = entries['Mt_Code'].get().strip()
            
            if not code:
                messagebox.showwarning("هشدار", "لطفاً کد ماده را وارد کنید")
                return
            
            check_sql = "SELECT Mt_Name FROM Materials WHERE Mt_Code = %s"
            mycursor.execute(check_sql, (to_int(code),))
            result = mycursor.fetchone()
            
            if not result:
                messagebox.showwarning("هشدار", "ماده‌ای با این کد یافت نشد")
                return
            
            material_name = result[0] if result[0] else "نامشخص"
            confirm = messagebox.askyesno("تأیید حذف", 
                                        f"آیا مطمئن هستید که می‌خواهید ماده '{material_name}' با کد {code} را حذف کنید؟")
            
            if confirm:
                delete_sql = "DELETE FROM Materials WHERE Mt_Code = %s"
                mycursor.execute(delete_sql, (to_int(code),))
                mydb.commit()
                
                messagebox.showinfo("موفقیت", f"رکورد ماده با کد {code} با موفقیت حذف شد")
                open_material_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف رکورد: {str(e)}")

    # If called in edit mode with a selected code, prefill fields and switch submit to update
    if is_edit and prefill_code is not None:
        try:
            submit_btn.config(text="ویرایش", command=lambda: edit_record(entries))
            original_code_for_update = to_int(str(prefill_code))
            if 'Mt_Code' in entries:
                entries['Mt_Code'].delete(0, tk.END)
                entries['Mt_Code'].insert(0, str(prefill_code))
            sql = """SELECT Mt_Code, Mt_Name, Mt_Usage, Mt_Unit, Mt_InStack, Mt_Limit,
                     Mt_Suplier, Mt_LastPrice, Mt_RS1, Mt_RS2, Mt_RN1, Mt_RN2
                     FROM Materials WHERE Mt_Code = %s"""
            mycursor.execute(sql, (to_int(str(prefill_code)),))
            result = mycursor.fetchone()
            if result:
                field_names = [
                    'Mt_Code', 'Mt_Name', 'Mt_Usage', 'Mt_Unit', 'Mt_InStack', 'Mt_Limit',
                    'Mt_Suplier', 'Mt_LastPrice', 'Mt_RS1', 'Mt_RS2', 'Mt_RN1', 'Mt_RN2'
                ]
                for i, field_name in enumerate(field_names):
                    widget = entries[field_name]
                    value = "" if result[i] is None else str(result[i])
                    widget.delete(0, tk.END)
                    widget.insert(0, value)
        except Exception:
            pass


def open_pservice_preview():
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    global current_filters
    current_filters = {}
    theme_colors = get_theme()

    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="🗂️ پیش‌نمایش سرویس‌ها", font=("Tahoma", 12), 
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), 
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    add_btn = tk.Button(right_group, text="➕ اضافه کردن", command=open_pservice_database,
                        font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=10, pady=4,
                        activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    add_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def run_print_preview():
        try:
            run_print_pservices(db_config=DB_CONFIG)
        except Exception as e:
            messagebox.showerror("خطا", f"اجرا نشد:\n{str(e)}")

    print_btn = tk.Button(right_group, text="🖨️ چاپ لیست", command=run_print_preview,
                          font=("Tahoma", 10, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=10, pady=4,
                          activebackground="#06b6d4", activeforeground="#ffffff")
    print_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    def edit_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک سرویس را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Ps_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد سرویس نامعتبر است")
                return
            open_pservice_database(prefill_code=code, is_edit=True)
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def delete_selected_record():
        try:
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("هشدار", "لطفاً یک سرویس را از لیست انتخاب کنید")
                return
            values = tree.item(sel[0], 'values')
            try:
                idx_code = columns_db_display.index('Ps_Code')
            except ValueError:
                idx_code = len(values) - 1
            code = str(values[idx_code]).strip()
            if not code:
                messagebox.showwarning("هشدار", "کد سرویس نامعتبر است")
                return
            try:
                mycursor.execute("SELECT Ps_Desc FROM PServices WHERE Ps_Code=%s", (code,))
                r = mycursor.fetchone()
                service_desc = r[0] if r and r[0] else "نامشخص"
            except Exception:
                service_desc = "نامشخص"
            if messagebox.askyesno("تأیید حذف", f"حذف سرویس '{service_desc}' با کد {code}؟"):
                mycursor.execute("DELETE FROM PServices WHERE Ps_Code=%s", (code,))
                mydb.commit()
                messagebox.showinfo("موفقیت", "حذف شد")
                load_data()
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # افزودن تصویر پس‌زمینه کمرنگ در مرکز صفحه
    bg_image = get_background_db_manager_image(opacity=0.5, max_size=600)
    if bg_image:
        bg_label = tk.Label(container, image=bg_image, bg=theme_colors["bg_main"], bd=0, highlightthickness=0)
        bg_label.image = bg_image  # نگه داشتن رفرنس تصویر
        bg_label.place(relx=0.5, rely=0.5, anchor="center")
        bg_label.lower()  # قرار دادن در پشت سایر ویجت‌ها

    style = ttk.Style(root)
    try:
        style.theme_use(style.theme_use())
    except Exception:
        pass
    style.configure('Treeview', font=('Tahoma', 10))
    style.configure('Treeview.Heading', font=('Tahoma', 10), padding=(4, 8))
    style.layout('NoHead.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    columns_db = [
        'Ps_Code','Ps_MacCode','Ps_Desc','Ps_CCycle','Ps_WCycle','Ps_EsTime',
        'Ps_Mat1','Ps_MatQ1','Ps_Mat2','Ps_MatQ2','Ps_Mat3','Ps_MatQ3','Ps_Mat4','Ps_MatQ4',
        'Ps_LastCycle','Ps_LastWork','Ps_CuCycle','Ps_CuWork'
    ]

    columns_fa = [
        'کد','کد ماشین','شرح سرویس','دوره شمارش','دوره کار','زمان تخمینی',
        'مصرفی ۱','مقدار مصرفی ۱','مصرفی ۲','مقدار مصرفی ۲','مصرفی ۳','مقدار مصرفی ۳','مصرفی ۴','مقدار مصرفی ۴',
        'آخرین شمارش','آخرین کار','شمارش فعلی','کار فعلی'
    ]

    columns_db_display = list(reversed(columns_db))
    columns_fa_display = list(reversed(columns_fa))

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    xscroll = tk.Scrollbar(tree_frame, orient="horizontal")

    header_canvas = tk.Canvas(tree_frame, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=46, highlightthickness=0)
    header_canvas.pack(fill=tk.X, side=tk.TOP)

    tree = ttk.Treeview(tree_frame, columns=columns_db_display, show='tree', height=18, style='NoHead.Treeview')
    tree.configure(yscrollcommand=yscroll.set)
    tree.column('#0', width=0, stretch=False)

    def tree_xscroll(first, last):
        xscroll.set(first, last)
        header_canvas.xview_moveto(first)
    tree.configure(xscrollcommand=tree_xscroll)

    yscroll.config(command=tree.yview)

    def on_xscroll(*args):
        tree.xview(*args)
        header_canvas.xview(*args)
    xscroll.config(command=on_xscroll)

    # headings
    for db_col, fa_col in zip(columns_db_display, columns_fa_display):
        tree.heading(db_col, text=fa_col, anchor='e')
        # widen specific columns
        if db_col == 'Ps_Desc':
            col_w = 260
        elif db_col == 'Ps_MacCode':
            col_w = 150
        elif db_col in ['Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork']:
            col_w = 140
        elif db_col in ['Ps_Mat1', 'Ps_Mat2', 'Ps_Mat3', 'Ps_Mat4']:
            col_w = 120
        elif db_col in ['Ps_MatQ1', 'Ps_MatQ2', 'Ps_MatQ3', 'Ps_MatQ4']:
            col_w = 130
        else:
            col_w = 110
        tree.column(db_col, anchor='e', stretch=False, width=col_w)

    tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)
    xscroll.pack(side=tk.BOTTOM, fill=tk.X)

    def draw_header():
        header_canvas.delete("all")
        x = 0
        pad = 6
        header_bg = theme_colors.get("bg_header", theme_colors["bg_secondary"])
        header_outline = theme_colors["border"]
        header_text = theme_colors["fg_primary"]
        for db_col, fa_col in zip(columns_db_display, columns_fa_display):
            w = tree.column(db_col, 'width')
            header_canvas.create_rectangle(x, 0, x + w, 46, fill=header_bg, outline=header_outline)
            header_canvas.create_text(x + w - pad, 23, text=fa_col, font=('Tahoma', 10),
                                      anchor='e', fill=header_text, width=w - 2*pad, justify='right')
            x += w
        header_canvas.configure(scrollregion=(0, 0, x, 46))
        header_canvas.xview_moveto(1.0)
        tree.xview_moveto(1.0)

    tree.bind("<Configure>", lambda e: draw_header())
    draw_header()

    # Double-click on a row opens edit for that record
    def on_tree_double_click(event):
        try:
            item_id = tree.identify_row(event.y)
            if item_id:
                tree.selection_set(item_id)
                edit_selected_record()
        except Exception:
            pass
    tree.bind("<Double-1>", on_tree_double_click)

    def load_data():
        try:
            tree.delete(*tree.get_children())
            
            sql = f"SELECT {', '.join(columns_db)} FROM PServices ORDER BY Ps_Code"
            
            mycursor.execute(sql)
            rows = mycursor.fetchall()
            
            for row in rows:
                coerced = []
                for v in row:
                    if isinstance(v, (int, float)):
                        coerced.append(v)
                    else:
                        coerced.append("") if v is None else coerced.append(str(v))
                values_display = list(reversed(coerced))
                tree.insert('', 'end', values=values_display)
            
            # Auto-resize columns based on content
            def auto_resize_columns():
                try:
                    font = tkfont.Font(family="Tahoma", size=10)
                    min_width = 60
                    max_width = 400
                    padding = 20
                    
                    for idx, db_col in enumerate(columns_db_display):
                        max_content_width = 0
                        # Check header width
                        fa_col = columns_fa_display[idx]
                        header_width = font.measure(fa_col) + padding
                        max_content_width = max(max_content_width, header_width)
                        
                        # Check all data in this column
                        for item in tree.get_children():
                            value = tree.set(item, db_col)
                            if value:
                                content_width = font.measure(str(value)) + padding
                                max_content_width = max(max_content_width, content_width)
                        
                        # Set column width
                        final_width = max(min_width, min(max_content_width, max_width))
                        tree.column(db_col, width=int(final_width), stretch=False)
                    
                    # Update header after resize
                    draw_header()
                except Exception:
                    pass
            
            # Auto-resize after a short delay to ensure tree is rendered
            root.after(100, auto_resize_columns)
                
            title.config(text="🗂️ پیش‌نمایش سرویس‌ها")
                
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات: {str(e)}")

    toolbar = tk.Frame(container, bg=theme_colors["bg_main"])
    toolbar.pack(fill=tk.X, pady=(8, 0))
    
    refresh_btn = tk.Button(toolbar, text="به‌روزرسانی", command=load_data,
                            font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                            activebackground=theme_colors["bg_selected"], activeforeground="#ffffff", bd=2, padx=10, pady=4)
    refresh_btn.pack(side=tk.RIGHT)

    load_data()


def open_pservice_database(prefill_code=None, is_edit=False):
    global is_logged_in
    if not is_logged_in:
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass

    theme_colors = get_theme()
    for widget in content_root.winfo_children():
        widget.destroy()
    
    header_frame = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=80)
    header_frame.pack(fill=tk.X, padx=0, pady=0)
    header_frame.pack_propagate(False)
    
    header_title = tk.Label(header_frame, text="📋 اطلاعات سرویس", 
                           font=("Tahoma", 12), 
                           bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_info"],
                           justify="center")
    header_title.pack(expand=True)
    
    back_button = tk.Button(header_frame, text="◀بازگشت", command=open_pservice_preview,
                           font=("Tahoma", 10),
                           bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), fg="#ffffff",
                           relief=tk.RAISED, bd=2,
                           padx=14, pady=6,
                           activebackground=theme_colors["bg_selected"],
                           activeforeground="#ffffff")
    back_button.pack(side=tk.LEFT, padx=10)
    
    content_frame = tk.Frame(content_root, bg=theme_colors["bg_main"])
    content_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 0), pady=(10, 20))
    
    canvas = tk.Canvas(content_frame, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    fields = [
        ("Ps_Code", "کد", "entry"),
        ("Ps_MacCode", "کد ماشین", "entry"),
        ("Ps_Desc", "شرح سرویس", "text"),
        ("Ps_CCycle", "دوره\nشمارش", "entry"),
        ("Ps_WCycle", "دوره کار", "entry"),
        ("Ps_EsTime", "زمان\nتخمینی", "entry"),
        ("Ps_Mat1", "مصرفی ۱", "entry"),
        ("Ps_MatQ1", "مقدار\nمصرفی ۱", "entry"),
        ("Ps_Mat2", "مصرفی ۲", "entry"),
        ("Ps_MatQ2", "مقدار\nمصرفی ۲", "entry"),
        ("Ps_Mat3", "مصرفی ۳", "entry"),
        ("Ps_MatQ3", "مقدار\nمصرفی ۳", "entry"),
        ("Ps_Mat4", "مصرفی ۴", "entry"),
        ("Ps_MatQ4", "مقدار\nمصرفی ۴", "entry"),
        ("Ps_LastCycle", "آخرین\nشمارش سرویس", "entry"),
        ("Ps_LastWork", "آخرین\nکار سرویس", "entry"),
        ("Ps_CuCycle", "شمارش\nفعلی", "entry"),
        ("Ps_CuWork", "کار فعلی", "entry")
    ]
    
    # فعال‌سازی کپی/پیست برای تمام ورودی‌ها و متن‌ها
    def _attach_clipboard_bindings(widget, is_text=False):
        def _copy(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
            return "break"
        def _cut(event=None):
            try:
                selected = widget.selection_get()
            except Exception:
                selected = ""
            if selected:
                try:
                    root.clipboard_clear()
                    root.clipboard_append(selected)
                except Exception:
                    pass
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
            return "break"
        def _paste(event=None):
            try:
                data = root.clipboard_get()
            except Exception:
                data = ""
            try:
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
                widget.insert(tk.INSERT, data)
            except Exception:
                pass
            return "break"
        def _select_all(event=None):
            try:
                if is_text:
                    widget.tag_add("sel", "1.0", "end-1c")
                    widget.mark_set("insert", "end-1c")
                else:
                    widget.select_range(0, tk.END)
                    widget.icursor(tk.END)
            except Exception:
                pass
            return "break"
        widget.bind("<Control-c>", _copy)
        widget.bind("<Control-C>", _copy)
        widget.bind("<Control-x>", _cut)
        widget.bind("<Control-X>", _cut)
        widget.bind("<Control-v>", _paste)
        widget.bind("<Control-V>", _paste)
        widget.bind("<Control-a>", _select_all)
        widget.bind("<Control-A>", _select_all)
        widget.bind("<Control-Insert>", _copy)
        widget.bind("<Shift-Insert>", _paste)
        widget.bind("<Shift-Delete>", _cut)
        def _ctrl_keypress(event):
            try:
                if event.state & 0x4:  # Control is pressed
                    if event.keycode == 67:  # C
                        return _copy()
                    if event.keycode == 86:  # V
                        return _paste()
                    if event.keycode == 88:  # X
                        return _cut()
                    if event.keycode == 65:  # A
                        return _select_all()
            except Exception:
                pass
            return None
        widget.bind("<Control-KeyPress>", _ctrl_keypress)
    
    entries = {}
    form = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)
    form.grid_columnconfigure(0, weight=1)
    form.grid_columnconfigure(1, weight=1)
    form.grid_columnconfigure(2, weight=1)

    initial_cols = 3
    cells = []
    cells_meta = []
    for idx, (field_name, persian_label, field_type) in enumerate(fields):
        col = (initial_cols - 1) - (idx % initial_cols)
        row = idx // initial_cols
        cell = tk.Frame(form, bg=theme_colors["bg_main"], highlightbackground=theme_colors["border"], highlightthickness=1)
        cell.grid(row=row, column=col, sticky="nsew", padx=12, pady=8)
        cell.grid_columnconfigure(0, weight=1)
        cell.grid_columnconfigure(1, weight=0)
        cell.grid_rowconfigure(0, weight=1)
        cells.append(cell)

        label = tk.Label(cell, text=persian_label, font=("Tahoma", 12),
                         bg=theme_colors["bg_main"], fg=theme_colors["fg_label"],
                         anchor="e", width=18)
        label.grid(row=0, column=1, sticky="e", padx=(0, 8))
        
        if field_type == "entry":
            # برای فیلدهای متنی طولانی از Text widget استفاده می‌کنیم
            long_text_fields = ["Ma_DocsPath", "Te_DocFolder"]
            
            if field_name in long_text_fields:
                # استفاده از Text widget برای فیلدهای متنی طولانی
                text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                      insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                      height=3, wrap="word", highlightthickness=1, 
                                      highlightbackground=theme_colors["border"], highlightcolor=theme_colors["fg_info"])
                text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
                text_widget.tag_add("rtl", "1.0", "end")
                def _reapply_rtl_tag(event=None, w=text_widget):
                    try:
                        w.tag_add("rtl", "1.0", "end-1c")
                        w.edit_modified(False)
                    except Exception:
                        pass
                text_widget.bind("<<Modified>>", _reapply_rtl_tag)
                text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
                text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(text_widget, is_text=True)
                entries[field_name] = text_widget
                cells_meta.append({"col": col, "label": label, "widget": text_widget})
            else:
                entry = tk.Entry(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                 insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=1,
                                 justify="right", highlightthickness=1, highlightbackground=theme_colors["border"],
                                 highlightcolor=theme_colors["fg_info"])
                entry.grid(row=0, column=0, sticky="ew", ipadx=6, ipady=3)
                _attach_clipboard_bindings(entry, is_text=False)
                entries[field_name] = entry
                cells_meta.append({"col": col, "label": label, "widget": entry})
        else:
            text_widget = tk.Text(cell, font=("Tahoma", 12), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"],
                                   insertbackground=theme_colors["fg_info"], relief=tk.SUNKEN, bd=2,
                                   height=4, wrap="word")
            text_widget.tag_configure("rtl", justify="right", lmargin1=8, lmargin2=8, rmargin=8)
            text_widget.tag_add("rtl", "1.0", "end")
            def _reapply_rtl_tag(event=None, w=text_widget):
                try:
                    w.tag_add("rtl", "1.0", "end-1c")
                    w.edit_modified(False)
                except Exception:
                    pass
            text_widget.bind("<<Modified>>", _reapply_rtl_tag)
            text_widget.bind("<<Paste>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.bind("<<Cut>>", lambda e, w=text_widget: (root.after_idle(_reapply_rtl_tag)))
            text_widget.grid(row=0, column=0, sticky="nsew", ipadx=6, ipady=6)
            _attach_clipboard_bindings(text_widget, is_text=True)
            entries[field_name] = text_widget
            cells_meta.append({"col": col, "label": label, "widget": text_widget})
    
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="right", fill="both", expand=True)
    
    scrollbar.configure(troughcolor=theme_colors.get("bg_header", theme_colors["bg_secondary"]), 
                       bg=theme_colors["bg_selected"], 
                       activebackground=theme_colors["fg_info"])
    
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    action_row = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    action_row.pack(fill=tk.X, pady=10)
    submit_btn = tk.Button(action_row, text="✅ ثبت", command=lambda: add_record(entries),
                           font=("Tahoma", 12, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                           relief=tk.RAISED, bd=2, padx=10, pady=6,
                           activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    submit_btn.pack(side=tk.RIGHT, padx=(0, 6))

    if is_edit:
        def print_record_specifications():
            """Launch print2.py with current record code"""
            try:
                # Get the current record code from the form
                code = entries['Ps_Code'].get().strip()
                if not code:
                    messagebox.showwarning("هشدار", "کد سرویس در دسترس نیست")
                    return
                
                # Validate that the code exists in database
                try:
                    mycursor.execute("SELECT Ps_Desc FROM PServices WHERE Ps_Code = %s", (to_int(code),))
                    result = mycursor.fetchone()
                    if not result:
                        messagebox.showwarning("هشدار", "سرویسی با این کد در دیتابیس یافت نشد")
                        return
                except Exception as db_error:
                    messagebox.showerror("خطا", f"خطا در بررسی دیتابیس: {str(db_error)}")
                    return
                
                # استفاده از تابع import شده به جای subprocess
                run_print2(code, db_config=DB_CONFIG)
                
            except Exception as e:
                messagebox.showerror("خطا", f"خطا در اجرای پیش‌نمایش: {str(e)}")
        
        print_btn = tk.Button(action_row, text="🖨️ چاپ مشخصات", command=print_record_specifications,
                              font=("Tahoma", 12, "bold"), bg=theme_colors["fg_info"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=10, pady=6,
                              activebackground="#06b6d4", activeforeground="#ffffff")
        print_btn.pack(side=tk.RIGHT, padx=(0, 6))
        
        del_btn = tk.Button(action_row, text="🗑️ حذف", command=lambda: delete_record(entries),
                            font=("Tahoma", 12, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                            relief=tk.RAISED, bd=2, padx=10, pady=6,
                            activebackground=theme_colors["btn_danger_hover"], activeforeground="#ffffff")
        del_btn.pack(side=tk.RIGHT)

    # Dynamic alignment
    pad_between = 8
    measure_font = tkfont.Font(family="Tahoma", size=12)

    def adjust_columns(event=None):
        try:
            form.update_idletasks()
            available = max(1, form.winfo_width())
            per_col_available = max(180, int((available - (initial_cols - 1) * 24) / initial_cols))
            for col in range(initial_cols):
                metas = [m for m in cells_meta if m["col"] == col]
                if not metas:
                    continue
                max_combined = 0
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    ew = m["widget"].winfo_reqwidth()
                    combined = lw + pad_between + ew
                    if combined > max_combined:
                        max_combined = combined
                target = max(per_col_available, max_combined)
                if col == 0:
                    target = min(per_col_available + 30, max_combined + 30)
                char_px = max(1, measure_font.measure("0"))
                for m in metas:
                    lw = m["label"].winfo_reqwidth()
                    desired_pixels = max(60, target - pad_between - lw - 24)
                    new_chars = max(8, int(desired_pixels / char_px))
                    try:
                        m["widget"].config(width=new_chars)
                    except Exception:
                        pass
        except Exception:
            pass

    form.bind("<Configure>", adjust_columns)
    root.after(0, adjust_columns)
    
    # Helpers for numeric normalization
    def normalize_number_str(s: str) -> str:
        persian_digits = "۰۱۲۳۴۵۶۷۸۹"
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        trans = {}
        for p, l in zip(persian_digits, latin_digits):
            trans[p] = l
        for a, l in zip(arabic_digits, latin_digits):
            trans[a] = l
        return s.translate(str.maketrans(trans))

    def to_int(value_str: str) -> int:
        try:
            v = normalize_number_str(value_str)
            return int(v) if v else 0
        except Exception:
            return 0

    def to_bigint(value_str: str) -> int:
        try:
            v = normalize_number_str(value_str)
            return int(v) if v else 0
        except Exception:
            return 0

    def to_float(value_str: str) -> float:
        try:
            v = normalize_number_str(value_str).replace('/', '.').replace('\u066b', '.')
            return float(v) if v else 0.0
        except Exception:
            return 0.0

    original_code_for_update = None
    
    def add_record(entries):
        try:
            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):
                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:
                    values[field_name] = widget.get().strip()
            
            sql = """INSERT INTO PServices (
                Ps_Code, Ps_MacCode, Ps_Desc, Ps_CCycle, Ps_WCycle, Ps_EsTime,
                Ps_Mat1, Ps_MatQ1, Ps_Mat2, Ps_MatQ2, Ps_Mat3, Ps_MatQ3, Ps_Mat4, Ps_MatQ4,
                Ps_LastCycle, Ps_LastWork, Ps_CuCycle, Ps_CuWork, Ps_RS1, Ps_RS2, Ps_RN1, Ps_RN2
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )"""
            
            data = []
            for field_name in [
                'Ps_Code', 'Ps_MacCode', 'Ps_Desc', 'Ps_CCycle', 'Ps_WCycle', 'Ps_EsTime',
                'Ps_Mat1', 'Ps_MatQ1', 'Ps_Mat2', 'Ps_MatQ2', 'Ps_Mat3', 'Ps_MatQ3', 'Ps_Mat4', 'Ps_MatQ4',
                'Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork', 'Ps_RS1', 'Ps_RS2', 'Ps_RN1', 'Ps_RN2'
            ]:
                value = values.get(field_name, '')
                
                if field_name in ['Ps_Code', 'Ps_CCycle', 'Ps_WCycle', 'Ps_EsTime', 'Ps_Mat1', 'Ps_MatQ1', 'Ps_Mat2', 'Ps_MatQ2', 'Ps_Mat3', 'Ps_MatQ3', 'Ps_Mat4', 'Ps_MatQ4']:
                    data.append(to_int(value))
                elif field_name in ['Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork']:
                    data.append(to_bigint(value))
                elif field_name in ['Ps_RN1', 'Ps_RN2']:
                    data.append(to_float(value))
                else:
                    data.append(value if value else '')
            
            mycursor.execute(sql, data)
            mydb.commit()
            
            for widget in entries.values():
                if isinstance(widget, tk.Text):
                    widget.delete("1.0", tk.END)
                else:
                    widget.delete(0, tk.END)
            
            messagebox.showinfo("موفقیت", "رکورد سرویس با موفقیت به دیتابیس اضافه شد")
            open_pservice_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در ذخیره اطلاعات: {str(e)}")
        
    def edit_record(entries):
        try:
            code_text = entries['Ps_Code'].get().strip()
            if not code_text:
                messagebox.showwarning("هشدار", "لطفاً کد سرویس را وارد کنید")
                return

            values = {}
            for field_name, widget in entries.items():
                if isinstance(widget, tk.Text):
                    values[field_name] = widget.get("1.0", tk.END).strip()
                else:
                    values[field_name] = widget.get().strip()

            sql = """UPDATE PServices SET 
                Ps_Code=%s, Ps_MacCode=%s, Ps_Desc=%s, Ps_CCycle=%s, Ps_WCycle=%s, Ps_EsTime=%s,
                Ps_Mat1=%s, Ps_MatQ1=%s, Ps_Mat2=%s, Ps_MatQ2=%s, Ps_Mat3=%s, Ps_MatQ3=%s, Ps_Mat4=%s, Ps_MatQ4=%s,
                Ps_LastCycle=%s, Ps_LastWork=%s, Ps_CuCycle=%s, Ps_CuWork=%s, Ps_RS1=%s, Ps_RS2=%s, Ps_RN1=%s, Ps_RN2=%s
                WHERE Ps_Code=%s"""

            data = []
            data.append(to_int(values.get('Ps_Code', '')))
            for field_name in [
                'Ps_MacCode', 'Ps_Desc', 'Ps_CCycle', 'Ps_WCycle', 'Ps_EsTime',
                'Ps_Mat1', 'Ps_MatQ1', 'Ps_Mat2', 'Ps_MatQ2', 'Ps_Mat3', 'Ps_MatQ3', 'Ps_Mat4', 'Ps_MatQ4',
                'Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork', 'Ps_RS1', 'Ps_RS2', 'Ps_RN1', 'Ps_RN2'
            ]:
                value = values.get(field_name, '')
                if field_name in ['Ps_CCycle', 'Ps_WCycle', 'Ps_EsTime', 'Ps_Mat1', 'Ps_MatQ1', 'Ps_Mat2', 'Ps_MatQ2', 'Ps_Mat3', 'Ps_MatQ3', 'Ps_Mat4', 'Ps_MatQ4']:
                    data.append(to_int(value))
                elif field_name in ['Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork']:
                    data.append(to_bigint(value))
                elif field_name in ['Ps_RN1', 'Ps_RN2']:
                    data.append(to_float(value))
                else:
                    data.append(value if value else '')

            where_code = original_code_for_update if original_code_for_update is not None else to_int(code_text)
            data.append(where_code)

            mycursor.execute(sql, data)
            mydb.commit()

            messagebox.showinfo("موفقیت", "اطلاعات سرویس با موفقیت به‌روزرسانی شد")
            open_pservice_preview()

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در عملیات ویرایش: {str(e)}")
        
    def delete_record(entries):
        try:
            code = entries['Ps_Code'].get().strip()
            
            if not code:
                messagebox.showwarning("هشدار", "لطفاً کد سرویس را وارد کنید")
                return
            
            check_sql = "SELECT Ps_Desc FROM PServices WHERE Ps_Code = %s"
            mycursor.execute(check_sql, (to_int(code),))
            result = mycursor.fetchone()
            
            if not result:
                messagebox.showwarning("هشدار", "سرویسی با این کد یافت نشد")
                return
            
            service_desc = result[0] if result[0] else "نامشخص"
            confirm = messagebox.askyesno("تأیید حذف", 
                                        f"آیا مطمئن هستید که می‌خواهید سرویس '{service_desc}' با کد {code} را حذف کنید؟")
            
            if confirm:
                delete_sql = "DELETE FROM PServices WHERE Ps_Code = %s"
                mycursor.execute(delete_sql, (to_int(code),))
                mydb.commit()
                
                messagebox.showinfo("موفقیت", f"رکورد سرویس با کد {code} با موفقیت حذف شد")
                open_pservice_preview()
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف رکورد: {str(e)}")

    # If called in edit mode with a selected code, prefill fields and switch submit to update
    if is_edit and prefill_code is not None:
        try:
            submit_btn.config(text="ویرایش", command=lambda: edit_record(entries))
            original_code_for_update = to_int(str(prefill_code))
            if 'Ps_Code' in entries:
                entries['Ps_Code'].delete(0, tk.END)
                entries['Ps_Code'].insert(0, str(prefill_code))
            sql = """SELECT Ps_Code, Ps_MacCode, Ps_Desc, Ps_CCycle, Ps_WCycle, Ps_EsTime,
                     Ps_Mat1, Ps_MatQ1, Ps_Mat2, Ps_MatQ2, Ps_Mat3, Ps_MatQ3, Ps_Mat4, Ps_MatQ4,
                     Ps_LastCycle, Ps_LastWork, Ps_CuCycle, Ps_CuWork, Ps_RS1, Ps_RS2, Ps_RN1, Ps_RN2
                     FROM PServices WHERE Ps_Code = %s"""
            mycursor.execute(sql, (to_int(str(prefill_code)),))
            result = mycursor.fetchone()
            if result:
                field_names = [
                    'Ps_Code', 'Ps_MacCode', 'Ps_Desc', 'Ps_CCycle', 'Ps_WCycle', 'Ps_EsTime',
                    'Ps_Mat1', 'Ps_MatQ1', 'Ps_Mat2', 'Ps_MatQ2', 'Ps_Mat3', 'Ps_MatQ3', 'Ps_Mat4', 'Ps_MatQ4',
                    'Ps_LastCycle', 'Ps_LastWork', 'Ps_CuCycle', 'Ps_CuWork', 'Ps_RS1', 'Ps_RS2', 'Ps_RN1', 'Ps_RN2'
                ]
                for i, field_name in enumerate(field_names):
                    widget = entries[field_name]
                    value = "" if result[i] is None else str(result[i])
                    if isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                        widget.insert("1.0", value)
                        try:
                            widget.tag_add("rtl", "1.0", "end-1c")
                        except Exception:
                            pass
                    else:
                        widget.delete(0, tk.END)
                        widget.insert(0, value)
        except Exception:
            pass


root = tk.Tk()
root.geometry("700x500")
# root.title(APP_TITLE_TEXT)
theme_colors_init = get_theme()
root.configure(bg=theme_colors_init["bg_main"])

root.option_add("*Font", "Tahoma 11")

# حالت پیش‌فرض: بزرگ‌شده (Maximized)
root.attributes('-fullscreen', False)
root.state('zoomed')

def toggle_fullscreen(event=None):
    is_full = root.attributes('-fullscreen')
    root.attributes('-fullscreen', not is_full)

def exit_fullscreen(event=None):
    root.attributes('-fullscreen', False)
    root.state('zoomed')

root.bind("<F11>", toggle_fullscreen)
root.bind("<Escape>", exit_fullscreen)

topbar = tk.Frame(root, bg=theme_colors_init["bg_secondary"])
topbar.pack(side=tk.TOP, fill=tk.X)

rightbar = tk.Frame(topbar, bg=theme_colors_init["bg_secondary"])
rightbar.pack(side=tk.RIGHT)

# تعیین رنگ متن بر اساس تم
title_fg_color = "#000000" if current_theme == "light" else "#ffffff"
title_label = tk.Label(
    topbar,
    text="مهندسی کیاگسترش صنعت",
    bg=theme_colors_init["bg_secondary"],  # پس‌زمینه شفاف - از رنگ topbar استفاده می‌کند
    fg=title_fg_color,
    font=("Tahoma", 12, "bold")
)
title_label.place(relx=0.5, rely=0.5, anchor="center")

# خط جداکننده زیر منو برای تمایز از محتوای صفحه
bottom_sep = tk.Frame(topbar, bg=theme_colors_init["border"], height=2)
bottom_sep.pack(side=tk.BOTTOM, fill=tk.X)

# منوی فایل (سمت راست)
file_mb = tk.Menubutton(rightbar, text="فایل",
                       bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                       activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"],
                       font=("Tahoma", 10), bd=0, relief=tk.FLAT, pady=4, padx=10,
                       state=tk.DISABLED)
file_menu = tk.Menu(file_mb, tearoff=0, bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                    activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"], font=("Tahoma", 11))
# حذف گزینه تنظیمات دیتابیس
file_menu.add_command(label=f"تغییر تم به {'روشن' if current_theme == 'dark' else 'تاریک'}", command=toggle_theme)
file_menu.add_command(label="               خروج", command=exit_program)
file_menu.configure(postcommand=lambda: _right_align_menu_items(file_menu))
file_mb.configure(menu=file_menu)
file_mb.pack(side=tk.RIGHT, padx=(0, 8))

# منوی بانک‌های اطلاعاتی (سمت چپ منوی فایل)
db_mb = tk.Menubutton(rightbar, text="بانک‌های اطلاعاتی",
                     bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                  activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"],
                     font=("Tahoma", 10), bd=0, relief=tk.FLAT, pady=4, padx=10,
                     state=tk.DISABLED)
db_menu = tk.Menu(db_mb, tearoff=0, bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                 activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"], font=("Tahoma", 11))
db_menu.add_command(label="بانک‌اطلاعاتی ماشـین‌ها", command=open_machine_preview)
db_menu.add_command(label="بانک‌اطلاعاتی تکنسین‌ها", command=open_technician_preview)
db_menu.add_command(label="بانـک‌اطـــلاعـاتـی مـــواد", command=open_material_preview)
db_menu.add_command(label="بانک‌اطلاعاتی‌ سرویس‌ها", command=open_pservice_preview)
db_menu.add_command(label="علت‌های توقف", command=open_pause_preview)
db_menu.configure(postcommand=lambda: _right_align_menu_items(db_menu))
db_mb.configure(menu=db_menu)
db_mb.pack(side=tk.RIGHT, padx=(0, 8))

# منوی پیکربندی (فقط برای ادمین)
config_mb = tk.Menubutton(rightbar, text="پیکربندی",
                         bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                         activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"],
                         font=("Tahoma", 10), bd=0, relief=tk.FLAT, pady=4, padx=10,
                         state=tk.DISABLED)
config_menu = tk.Menu(config_mb, tearoff=0, bg=theme_colors_init["bg_secondary"], fg=theme_colors_init["fg_heading"],
                     activebackground=theme_colors_init["bg_selected"], activeforeground=theme_colors_init["fg_heading"], font=("Tahoma", 11))
config_menu.add_command(label="مدیریت کاربران", command=lambda: open_user_management())
config_menu.configure(postcommand=lambda: _right_align_menu_items(config_menu))
config_mb.configure(menu=config_menu)
config_mb.pack(side=tk.RIGHT, padx=(0, 8))

# ایجاد ناحیه مرکزی برای نمایش نماها (صفحه اصلی/فرم ماشین‌ها)
content_root = tk.Frame(root, bg=theme_colors_init["bg_main"])
content_root.pack(fill=tk.BOTH, expand=True)

# ایجاد تسک بار در پایین برنامه
create_status_bar()
update_watermark_overlay()

# اعمال استایل‌های سراسری ttk پس از ساختن root
setup_ttk_styles()

# Try to connect at startup or prompt for settings if needed

def _startup_connect_or_prompt():
    # تلاش برای اتصال با تنظیمات ذخیره‌شده
    cfg = DB_CONFIG
    connected = connect_db(cfg, show_messages=False)
    if connected:
        return
    
    # اگر اتصال برقرار نشد، دیالوگ دریافت تنظیمات را نمایش بده
    def open_db_settings_dialog():
        theme_colors = get_theme()
        dlg = tk.Toplevel(root)
        dlg.title("تنظیمات اتصال دیتابیس")
        dlg.geometry("420x360")
        dlg.configure(bg=theme_colors["bg_main"])
        dlg.transient(root)
        dlg.grab_set()

        container = tk.Frame(dlg, bg=theme_colors["bg_main"])
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        def add_row(label_text, initial_value=""):
            row = tk.Frame(container, bg=theme_colors["bg_main"])
            row.pack(fill=tk.X, pady=8)
            tk.Label(row, text=label_text, font=("Tahoma", 11), bg=theme_colors["bg_main"], fg=theme_colors["fg_label"], width=12, anchor='e').pack(side=tk.RIGHT, padx=(0, 8))
            entry = tk.Entry(row, font=("Tahoma", 11), bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], justify='center')
            entry.insert(0, str(initial_value))
            entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            return entry

        host_entry = add_row("آدرس سرور", cfg.get('host', 'localhost'))
        user_entry = add_row("کاربر", cfg.get('user', 'root'))
        pass_entry = add_row("رمز", cfg.get('password', ''))
        pass_entry.config(show='*')
        port_entry = add_row("پورت", cfg.get('port', 1433))
        db_entry = add_row("نام دیتابیس", cfg.get('database', 'car_management'))

        error_lbl = tk.Label(container, text="", font=("Tahoma", 10), bg=theme_colors["bg_main"], fg=theme_colors["fg_error"])
        error_lbl.pack(pady=(6, 0))

        btns = tk.Frame(container, bg=theme_colors["bg_main"])
        btns.pack(fill=tk.X, pady=16)

        def attempt_connect():
            new_cfg = {
                'host': host_entry.get().strip() or 'localhost',
                'user': user_entry.get().strip() or 'root',
                'password': pass_entry.get(),
                'database': db_entry.get().strip() or 'car_management',
            }
            try:
                p = port_entry.get().strip()
                new_cfg['port'] = int(p) if p else 3306
            except Exception:
                new_cfg['port'] = 3306

            # تلاش برای اتصال با تنظیمات جدید
            ok = connect_db(new_cfg, show_messages=True)
            if ok:
                # ذخیره تنظیمات و به‌روزرسانی DB_CONFIG در حافظه
                global DB_CONFIG
                DB_CONFIG = new_cfg
                save_db_config(new_cfg)
                try:
                    dlg.destroy()
                except Exception:
                    pass
                show_login_screen()
            else:
                error_lbl.config(text="اتصال ناموفق بود. مقادیر را بررسی کنید.")

        connect_btn = tk.Button(btns, text="اتصال", command=attempt_connect,
                                font=("Tahoma", 11, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                                relief=tk.RAISED, bd=2, padx=16, pady=6)
        connect_btn.pack(side=tk.RIGHT, padx=6)

        cancel_btn = tk.Button(btns, text="خروج", command=lambda: (dlg.destroy(), root.destroy()),
                               font=("Tahoma", 11, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                               relief=tk.RAISED, bd=2, padx=16, pady=6)
        cancel_btn.pack(side=tk.LEFT, padx=6)

        host_entry.focus()

        def on_return(evt):
            attempt_connect()
        for w in [host_entry, user_entry, pass_entry, port_entry, db_entry]:
            w.bind('<Return>', on_return)

    open_db_settings_dialog()

_startup_connect_or_prompt()


def _right_align_menu_items(menu):
    try:
        # Determine font used by the menu
        font_name = menu.cget('font') if 'font' in menu.keys() else 'TkMenuFont'
        menu_font = tkfont.nametofont(font_name)
        end_index = menu.index('end')
        if end_index is None:
            return
        # Collect labels and compute max width in pixels
        item_indices = []
        item_labels = []
        for i in range(end_index + 1):
            if menu.type(i) == 'command':
                item_indices.append(i)
                item_labels.append(menu.entrycget(i, 'label'))
        if not item_labels:
            return
        max_px = max(menu_font.measure(lbl.strip()) for lbl in item_labels)
        pad_char = '\u2007'  # figure space renders and is not trimmed
        pad_px = max(1, menu_font.measure(pad_char))
        # Right-align with leading figure spaces and equalize width with trailing figure spaces
        for idx, original_lbl in zip(item_indices, item_labels):
            clean_lbl = original_lbl.strip()
            lbl_px = menu_font.measure(clean_lbl)
            lead_px = max(0, max_px - lbl_px)
            lead_count = lead_px // pad_px
            leading = pad_char * lead_count
            new_lbl = leading + clean_lbl
            # Ensure equal total width by adding trailing figure spaces (in case rounding leaves gaps)
            total_px = menu_font.measure(new_lbl)
            trail_px = max(0, max_px - (total_px - lead_px))
            trail_count = trail_px // pad_px
            trailing = pad_char * trail_count
            menu.entryconfig(idx, label=new_lbl + trailing)
    except Exception:
        pass


def open_user_management():
    """Open user management interface (admin only)"""
    global is_logged_in, current_user_role
    if not is_logged_in or current_user_role != 'admin':
        return

    set_status_logo_visibility(True)

    try:
        root.unbind_all("<MouseWheel>")
    except Exception:
        pass
    for w in content_root.winfo_children():
        w.destroy()

    theme_colors = get_theme()

    # Header
    header = tk.Frame(content_root, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), height=48)
    header.pack(fill=tk.X)

    right_group = tk.Frame(header, bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]))
    right_group.pack(side=tk.RIGHT)

    title = tk.Label(right_group, text="👥 مدیریت کاربران", font=("Tahoma", 12), 
                    bg=theme_colors.get("bg_header", theme_colors["bg_secondary"]), fg=theme_colors["fg_primary"])
    title.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

    back_btn = tk.Button(right_group, text="◀ بازگشت", command=show_home,
                         font=("Tahoma", 10, "bold"), bg=theme_colors.get("btn_back", theme_colors["btn_secondary"]), 
                         fg="#ffffff",
                         relief=tk.RAISED, bd=2, padx=10, pady=4,
                         activebackground=theme_colors["bg_selected"], activeforeground="#ffffff")
    back_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    add_user_btn = tk.Button(right_group, text="➕ افزودن کاربر", command=lambda: open_add_user_dialog(),
                            font=("Tahoma", 10, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                            relief=tk.RAISED, bd=2, padx=10, pady=4,
                            activebackground=theme_colors["btn_primary_hover"], activeforeground="#ffffff")
    add_user_btn.pack(side=tk.RIGHT, padx=(0, 6), pady=6)

    # Container for user list
    container = tk.Frame(content_root, bg=theme_colors["bg_main"])
    container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # Treeview for users (از استایل سراسری استفاده می‌کند)

    columns = ['User_ID', 'Username', 'FullName', 'Role', 'IsActive', 'CreatedDate']
    columns_fa = ['شناسه', 'نام کاربری', 'نام کامل', 'نقش', 'وضعیت', 'تاریخ ایجاد']

    tree_frame = tk.Frame(container, bg=theme_colors["bg_main"])
    tree_frame.pack(fill=tk.BOTH, expand=True)

    yscroll = tk.Scrollbar(tree_frame, orient="vertical")
    tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
    tree.configure(yscrollcommand=yscroll.set)
    yscroll.config(command=tree.yview)

    # Configure columns
    for col, fa_col in zip(columns, columns_fa):
        tree.heading(col, text=fa_col, anchor='center')
        if col == 'FullName':
            tree.column(col, width=200, anchor='center')
        elif col == 'CreatedDate':
            tree.column(col, width=150, anchor='center')
        else:
            tree.column(col, width=120, anchor='center')

    tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
    yscroll.pack(side=tk.RIGHT, fill=tk.Y)

    def load_users():
        """Load users from database"""
        try:
            if not mycursor or not mydb:
                messagebox.showerror("خطا", "اتصال به دیتابیس برقرار نیست")
                return
                
            tree.delete(*tree.get_children())
            mycursor.execute("SELECT User_ID, Username, FullName, Role, IsActive, CreatedDate FROM Users ORDER BY User_ID")
            rows = mycursor.fetchall()
            
            for row in rows:
                # Format the data for display
                display_row = list(row)
                display_row[4] = "فعال" if row[4] else "غیرفعال"  # IsActive
                display_row[3] = "مدیر" if row[3] == 'admin' else "کاربر"  # Role
                if row[5]:  # CreatedDate
                    display_row[5] = row[5].strftime("%Y-%m-%d %H:%M")
                tree.insert('', 'end', values=display_row)
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری کاربران: {str(e)}")

    # Double-click to edit user
    def on_double_click(event):
        try:
            item = tree.selection()[0]
            values = tree.item(item, 'values')
            user_id = values[0]
            # Open edit user dialog
            open_edit_user_dialog(user_id)
        except:
            pass

    tree.bind("<Double-1>", on_double_click)

    # Load users on startup
    load_users()

def open_add_user_dialog():
    """Open dialog to add new user"""
    global current_user
    theme_colors = get_theme()
    
    dialog = tk.Toplevel(root)
    dialog.title("افزودن کاربر جدید")
    dialog.geometry("600x650")
    dialog.configure(bg=theme_colors["bg_main"])
    dialog.resizable(True, True)  # Make resizable
    dialog.transient(root)
    dialog.grab_set()
    
    # Center the dialog
    dialog.update_idletasks()
    x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
    y = (dialog.winfo_screenheight() // 2) - (650 // 2)
    dialog.geometry(f"600x650+{x}+{y}")
    
    # Title (fixed at top)
    title_label = tk.Label(dialog, text="👤 افزودن کاربر جدید", 
                          font=("Tahoma", 14, "bold"), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"])
    title_label.pack(pady=(20, 10))
    
    # Create main container for scrollable content
    main_container = tk.Frame(dialog, bg=theme_colors["bg_main"])
    main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
    
    # Create canvas and scrollbar for scrolling
    canvas = tk.Canvas(main_container, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    # Mouse wheel scrolling
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    # Form frame inside scrollable area
    form_frame = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form_frame.pack(expand=True, padx=36, pady=24)
    
    # Username
    tk.Label(form_frame, text="نام کاربری:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    username_var = tk.StringVar()
    username_entry = tk.Entry(form_frame, textvariable=username_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=36, justify="center")
    username_entry.pack(pady=(0, 15))
    
    # Password
    tk.Label(form_frame, text="رمز عبور:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    password_var = tk.StringVar()
    password_entry = tk.Entry(form_frame, textvariable=password_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=36, justify="center", show="*")
    password_entry.pack(pady=(0, 15))
    
    # Full Name
    tk.Label(form_frame, text="نام کامل:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    fullname_var = tk.StringVar()
    fullname_entry = tk.Entry(form_frame, textvariable=fullname_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=36, justify="center")
    fullname_entry.pack(pady=(0, 15))
    
    # Role
    tk.Label(form_frame, text="نقش:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    role_var = tk.StringVar(value="user")
    role_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    role_frame.pack(pady=(0, 22), anchor="e")
    
    tk.Radiobutton(role_frame, text="کاربر عادی", variable=role_var, value="user",
                   font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    tk.Radiobutton(role_frame, text="مدیر", variable=role_var, value="admin",
                   font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    
    # Error label
    error_label = tk.Label(form_frame, text="", font=("Tahoma", 11), 
                          bg=theme_colors["bg_main"], fg=theme_colors["fg_error"])
    error_label.pack(pady=(0, 15))
    
    # Secondary buttons in scrollable area
    buttons_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    buttons_frame.pack(pady=20)
    
    def save_user():
        username = username_var.get().strip()
        password = password_var.get().strip()
        fullname = fullname_var.get().strip()
        role = role_var.get()
        
        if not username or not password or not fullname:
            error_label.config(text="لطفاً تمام فیلدها را پر کنید")
            return
        
        # Validate username (no spaces, minimum length)
        if len(username) < 3:
            error_label.config(text="نام کاربری باید حداقل ۳ کاراکتر باشد")
            return
            
        if ' ' in username:
            error_label.config(text="نام کاربری نمی‌تواند شامل فاصله باشد")
            return
            
        # Validate password length
        if len(password) < 4:
            error_label.config(text="رمز عبور باید حداقل ۴ کاراکتر باشد")
            return
        
        try:
            # Check if database connection exists
            if not mycursor or not mydb:
                error_label.config(text="خطا در اتصال به دیتابیس")
                return
                
            # Check if username already exists
            mycursor.execute("SELECT COUNT(*) FROM Users WHERE Username = %s", (username,))
            if mycursor.fetchone()[0] > 0:
                error_label.config(text="این نام کاربری قبلاً استفاده شده است")
                return
            
            # Insert new user
            mycursor.execute(
                "INSERT INTO Users (Username, Password, FullName, Role, CreatedBy) VALUES (%s, %s, %s, %s, %s)",
                (username, password, fullname, role, current_user)
            )
            mydb.commit()
            
            messagebox.showinfo("موفقیت", "کاربر جدید با موفقیت اضافه شد")
            dialog.destroy()
            open_user_management()  # Refresh the user list
            
        except Exception as e:
            error_label.config(text=f"خطا در ذخیره: {str(e)}")
    
    save_btn = tk.Button(buttons_frame, text="ذخیره", command=save_user,
                        font=("Tahoma", 11, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=20, pady=6)
    save_btn.pack(side=tk.RIGHT, padx=5)
    
    cancel_btn = tk.Button(buttons_frame, text="انصراف", command=dialog.destroy,
                          font=("Tahoma", 11, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=20, pady=6)
    cancel_btn.pack(side=tk.LEFT, padx=5)
    
    # Pack canvas and scrollbar
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    
    # Bind Enter key to all entry fields
    def on_enter_key(event):
        save_user()
    
    username_entry.bind('<Return>', on_enter_key)
    password_entry.bind('<Return>', on_enter_key)
    fullname_entry.bind('<Return>', on_enter_key)
    
    # Bind Escape key to cancel
    def on_escape_key(event):
        dialog.destroy()
    
    dialog.bind('<Escape>', on_escape_key)
    username_entry.bind('<Escape>', on_escape_key)
    password_entry.bind('<Escape>', on_escape_key)
    fullname_entry.bind('<Escape>', on_escape_key)
    
    # Cleanup mousewheel binding when dialog closes
    def on_dialog_close():
        try:
            canvas.unbind_all("<MouseWheel>")
        except:
            pass
        dialog.destroy()
    
    dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
    
    # Focus on first field
    username_entry.focus()

def open_edit_user_dialog(user_id):
    """Open dialog to edit existing user"""
    global current_user
    theme_colors = get_theme()
    
    # First, fetch the user data from database
    try:
        if not mycursor or not mydb:
            messagebox.showerror("خطا", "اتصال به دیتابیس برقرار نیست")
            return
            
        mycursor.execute("SELECT Username, Password, FullName, Role, IsActive FROM Users WHERE User_ID = %s", (user_id,))
        user_data = mycursor.fetchone()
        
        if not user_data:
            messagebox.showerror("خطا", "کاربر یافت نشد")
            return
            
    except Exception as e:
        messagebox.showerror("خطا", f"خطا در بارگذاری اطلاعات کاربر: {str(e)}")
        return
    
    dialog = tk.Toplevel(root)
    dialog.title("ویرایش کاربر")
    dialog.geometry("600x700")
    dialog.configure(bg=theme_colors["bg_main"])
    dialog.resizable(True, True)
    dialog.transient(root)
    dialog.grab_set()
    
    # Center the dialog
    dialog.update_idletasks()
    x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
    y = (dialog.winfo_screenheight() // 2) - (700 // 2)
    dialog.geometry(f"600x700+{x}+{y}")
    
    # Title (fixed at top)
    title_label = tk.Label(dialog, text="✏️ ویرایش کاربر", 
                          font=("Tahoma", 14, "bold"), bg=theme_colors["bg_main"], fg=theme_colors["fg_info"])
    title_label.pack(pady=(20, 10), anchor="e")
    
    # Create main container for scrollable content
    main_container = tk.Frame(dialog, bg=theme_colors["bg_main"])
    main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
    
    # Create canvas and scrollbar for scrolling
    canvas = tk.Canvas(main_container, bg=theme_colors["bg_main"], highlightthickness=0)
    scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=theme_colors["bg_main"])
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    
    def _on_canvas_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=e.width)
    canvas.bind("<Configure>", _on_canvas_configure)
    canvas.configure(yscrollcommand=scrollbar.set)
    
    # Mouse wheel scrolling
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    # Form frame inside scrollable area
    form_frame = tk.Frame(scrollable_frame, bg=theme_colors["bg_main"])
    form_frame.pack(expand=True, padx=36, pady=24, anchor="e")
    
    # Username
    tk.Label(form_frame, text="نام کاربری:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    username_var = tk.StringVar(value=user_data[0])  # Pre-fill with existing data
    username_entry = tk.Entry(form_frame, textvariable=username_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=36, justify="right")
    username_entry.pack(pady=(0, 15), anchor="e")
    
    # Password
    tk.Label(form_frame, text="رمز عبور:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    password_var = tk.StringVar(value=user_data[1])  # Pre-fill with existing data
    password_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    password_frame.pack(fill=tk.X, pady=(0, 15))
    password_entry = tk.Entry(password_frame, textvariable=password_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=30, justify="right", show="*")
    password_entry.pack(side=tk.RIGHT, expand=True, fill=tk.X)
    def toggle_password():
        if password_entry.cget("show") == "*":
            password_entry.config(show="")
            toggle_btn.config(text="مخفی کردن")
        else:
            password_entry.config(show="*")
            toggle_btn.config(text="نمایش رمز")
    toggle_btn = tk.Button(password_frame, text="نمایش رمز", command=toggle_password,
                           font=("Tahoma", 10), bg=theme_colors["btn_secondary"], fg="#ffffff",
                           relief=tk.RAISED, bd=1, padx=12, pady=4)
    toggle_btn.pack(side=tk.LEFT, padx=(0, 10))
    
    # Full Name
    tk.Label(form_frame, text="نام کامل:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    fullname_var = tk.StringVar(value=user_data[2])  # Pre-fill with existing data
    fullname_entry = tk.Entry(form_frame, textvariable=fullname_var, font=("Tahoma", 14), 
                             bg=theme_colors["bg_input"], fg=theme_colors["fg_input"], width=36, justify="right")
    fullname_entry.pack(pady=(0, 15), anchor="e")
    
    # Role
    tk.Label(form_frame, text="نقش:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    role_var = tk.StringVar(value=user_data[3])  # Pre-fill with existing data
    role_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    role_frame.pack(pady=(0, 22), anchor="e")
    
    tk.Radiobutton(role_frame, text="کاربر عادی", variable=role_var, value="user",
                   font=("Tahoma", 12), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    tk.Radiobutton(role_frame, text="مدیر", variable=role_var, value="admin",
                   font=("Tahoma", 12), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    
    # Active Status
    tk.Label(form_frame, text="وضعیت:", font=("Tahoma", 13), 
             bg=theme_colors["bg_main"], fg=theme_colors["fg_label"]).pack(anchor="e", pady=(0, 6))
    is_active_var = tk.BooleanVar(value=user_data[4])  # Pre-fill with existing data
    active_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    active_frame.pack(pady=(0, 22), anchor="e")
    
    tk.Radiobutton(active_frame, text="فعال", variable=is_active_var, value=True,
                   font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    tk.Radiobutton(active_frame, text="غیرفعال", variable=is_active_var, value=False,
                   font=("Tahoma", 13), bg=theme_colors["bg_main"], fg=theme_colors["fg_primary"], 
                   selectcolor=theme_colors["bg_hover"], activebackground=theme_colors["bg_main"]).pack(side=tk.RIGHT, padx=10)
    
    # Error label
    error_label = tk.Label(form_frame, text="", font=("Tahoma", 11), 
                          bg=theme_colors["bg_main"], fg=theme_colors["fg_error"])
    error_label.pack(pady=(0, 15), anchor="e")
    
    # Secondary buttons in scrollable area
    buttons_frame = tk.Frame(form_frame, bg=theme_colors["bg_main"])
    buttons_frame.pack(pady=20, anchor="e")
    
    def update_user():
        username = username_var.get().strip()
        password = password_var.get().strip()
        fullname = fullname_var.get().strip()
        role = role_var.get()
        is_active = is_active_var.get()
        
        if not username or not password or not fullname:
            error_label.config(text="لطفاً تمام فیلدها را پر کنید")
            return
        
        # Validate username (no spaces, minimum length)
        if len(username) < 3:
            error_label.config(text="نام کاربری باید حداقل ۳ کاراکتر باشد")
            return
            
        if ' ' in username:
            error_label.config(text="نام کاربری نمی‌تواند شامل فاصله باشد")
            return
            
        # Validate password length
        if len(password) < 4:
            error_label.config(text="رمز عبور باید حداقل ۴ کاراکتر باشد")
            return
        
        try:
            # Check if database connection exists
            if not mycursor or not mydb:
                error_label.config(text="خطا در اتصال به دیتابیس")
                return
                
            # Check if username already exists for other users
            mycursor.execute("SELECT COUNT(*) FROM Users WHERE Username = %s AND User_ID != %s", (username, user_id))
            if mycursor.fetchone()[0] > 0:
                error_label.config(text="این نام کاربری توسط کاربر دیگری استفاده می‌شود")
                return
            
            # Update user
            mycursor.execute(
                "UPDATE Users SET Username = %s, Password = %s, FullName = %s, Role = %s, IsActive = %s WHERE User_ID = %s",
                (username, password, fullname, role, is_active, user_id)
            )
            mydb.commit()
            
            messagebox.showinfo("موفقیت", "اطلاعات کاربر با موفقیت به‌روزرسانی شد")
            dialog.destroy()
            open_user_management()  # Refresh the user list
            
        except Exception as e:
            error_label.config(text=f"خطا در به‌روزرسانی: {str(e)}")
    
    # Delete user function
    def delete_user():
        if user_data[0] == 'admin':  # Don't allow deleting admin user
            error_label.config(text="نمی‌توان کاربر مدیر را حذف کرد")
            return
            
        if messagebox.askyesno("تأیید حذف", f"آیا مطمئن هستید که می‌خواهید کاربر '{user_data[2]}' را حذف کنید؟"):
            try:
                mycursor.execute("DELETE FROM Users WHERE User_ID = %s", (user_id,))
                mydb.commit()
                messagebox.showinfo("موفقیت", "کاربر با موفقیت حذف شد")
                dialog.destroy()
                open_user_management()  # Refresh the user list
            except Exception as e:
                error_label.config(text=f"خطا در حذف: {str(e)}")
    
    save_btn = tk.Button(buttons_frame, text="ذخیره", command=update_user,
                        font=("Tahoma", 11, "bold"), bg=theme_colors["btn_success"], fg="#ffffff",
                        relief=tk.RAISED, bd=2, padx=20, pady=6)
    save_btn.pack(side=tk.RIGHT, padx=5)
    
    # Add delete button (only if not admin user)
    if user_data[0] != 'admin':
        delete_btn = tk.Button(buttons_frame, text="حذف", command=delete_user,
                              font=("Tahoma", 11, "bold"), bg=theme_colors["btn_danger"], fg="#ffffff",
                              relief=tk.RAISED, bd=2, padx=20, pady=6)
        delete_btn.pack(side=tk.RIGHT, padx=5)
    
    cancel_btn = tk.Button(buttons_frame, text="انصراف", command=dialog.destroy,
                          font=("Tahoma", 11, "bold"), bg=theme_colors["btn_secondary"], fg="#ffffff",
                          relief=tk.RAISED, bd=2, padx=20, pady=6)
    cancel_btn.pack(side=tk.LEFT, padx=5)
    
    # Pack canvas and scrollbar
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    
    
    # Bind Enter key to all entry fields
    def on_enter_key(event):
        update_user()
    
    username_entry.bind('<Return>', on_enter_key)
    password_entry.bind('<Return>', on_enter_key)
    fullname_entry.bind('<Return>', on_enter_key)
    
    # Bind Escape key to cancel
    def on_escape_key(event):
        dialog.destroy()
    
    dialog.bind('<Escape>', on_escape_key)
    username_entry.bind('<Escape>', on_escape_key)
    password_entry.bind('<Escape>', on_escape_key)
    fullname_entry.bind('<Escape>', on_escape_key)
    
    # Cleanup mousewheel binding when dialog closes
    def on_dialog_close():
        try:
            canvas.unbind_all("<MouseWheel>")
        except:
            pass
        dialog.destroy()
    
    dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
    
    # Focus on first field
    username_entry.focus()

# نمایش صفحه لودینگ در ابتدا
show_loading_screen()


def _apply_lighter_dark_theme(root_widget):
    """Slightly lighten existing dark theme colors across all widgets."""
    color_map = {
        "#0b1220": "#121d33",
        "#0f172a": "#15223a",
        "#111827": "#18243d",
        "#1e293b": "#24334a",
        "#1f2937": "#263445",
        "#334155": "#46536a",
        "#475569": "#5a6b83",
    }

    def try_update_color(widget, option_name):
        try:
            current = widget.cget(option_name)
        except Exception:
            return
        if not isinstance(current, str):
            return
        lowered = current.lower()
        if lowered in color_map:
            try:
                widget.configure(**{option_name: color_map[lowered]})
            except Exception:
                pass

    def walk(w):
        for opt in ("bg", "background", "highlightbackground", "activebackground"):
            try_update_color(w, opt)
        for child in getattr(w, "winfo_children", lambda: [])():
            walk(child)

    walk(root_widget)


# Apply the slightly lighter dark theme before starting the main loop
_apply_lighter_dark_theme(root)

root.mainloop()