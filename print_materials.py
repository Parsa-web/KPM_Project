from print_base import PrintConfig, run_print_app

REMOVE_COLUMNS = {"Mt_RS1", "Mt_RS2", "Mt_RN1", "Mt_RN2"}

COLUMN_LABELS_PERSIAN = {
    "Mt_Code": "کد",
    "Mt_Name": "نام",
    "Mt_Usage": "نوع مصرف",
    "Mt_Unit": "واحد",
    "Mt_InStack": "موجودی انبار",
    "Mt_Limit": "حد سفارش",
    "Mt_Suplier": "تأمین‌کننده",
    "Mt_LastPrice": "آخرین قیمت",
}

MATERIALS_PRINT_CONFIG = PrintConfig(
    table_name="Materials",
    window_title="چاپ لیست مواد",
    remove_columns=REMOVE_COLUMNS,
    column_labels=COLUMN_LABELS_PERSIAN,
)


def run_print_materials(db_config=None):
    """اجرای چاپ لیست مواد"""
    run_print_app(MATERIALS_PRINT_CONFIG, db_config=db_config)


if __name__ == "__main__":
    run_print_materials()

