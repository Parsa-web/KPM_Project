from print_base import PrintConfig, run_print_app

REMOVE_COLUMNS = {"Te_RS1", "Te_RS2", "Te_RN1", "Te_RN2"}

COLUMN_LABELS_PERSIAN = {
    "Te_Code": "کد",
    "Te_Name": "نام",
    "Te_Expertise": "تخصص",
    "Te_Group": "گروه کاری",
    "Te_EYear": "سال استخدام",
    "Te_Rank": "رتبه",
    "Te_SDone": "کار موفق",
    "Te_Failed": "کار ناموفق",
    "Te_Note": "توضیحات",
    "Te_DocFolder": "مسیر مستندات",
}

TECHNICIANS_PRINT_CONFIG = PrintConfig(
    table_name="Technicians",
    window_title="چاپ لیست تکنسین‌ها",
    remove_columns=REMOVE_COLUMNS,
    column_labels=COLUMN_LABELS_PERSIAN,
)


def run_print_technicians(db_config=None):
    """اجرای چاپ لیست تکنسین‌ها"""
    run_print_app(TECHNICIANS_PRINT_CONFIG, db_config=db_config)


if __name__ == "__main__":
    run_print_technicians()

