from print_base import PrintConfig, run_print_app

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

MACHINES_PRINT_CONFIG = PrintConfig(
    table_name="Machines",
    window_title="چاپ لیست ماشین‌ها",
    remove_columns=REMOVE_COLUMNS,
    column_labels=COLUMN_LABELS_PERSIAN,
)


def run_print1(db_config=None):
    """اجرای چاپ لیست ماشین‌ها"""
    run_print_app(MACHINES_PRINT_CONFIG, db_config=db_config)


if __name__ == "__main__":
    run_print1()