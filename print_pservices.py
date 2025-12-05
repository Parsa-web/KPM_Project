from print_base import PrintConfig, run_print_app

REMOVE_COLUMNS = {"Ps_RS1", "Ps_RS2", "Ps_RN1", "Ps_RN2"}

COLUMN_LABELS_PERSIAN = {
    "Ps_Code": "کد سرویس",
    "Ps_MacCode": "کد ماشین",
    "Ps_Desc": "شرح سرویس",
    "Ps_CCycle": "دوره شمارش",
    "Ps_WCycle": "دوره کار",
    "Ps_EsTime": "زمان تخمینی",
    "Ps_Mat1": "مصرفی ۱",
    "Ps_MatQ1": "مقدار مصرفی ۱",
    "Ps_Mat2": "مصرفی ۲",
    "Ps_MatQ2": "مقدار مصرفی ۲",
    "Ps_Mat3": "مصرفی ۳",
    "Ps_MatQ3": "مقدار مصرفی ۳",
    "Ps_Mat4": "مصرفی ۴",
    "Ps_MatQ4": "مقدار مصرفی ۴",
    "Ps_LastCycle": "آخرین شمارش",
    "Ps_LastWork": "آخرین کارکرد",
    "Ps_CuCycle": "شمارش فعلی",
    "Ps_CuWork": "کارکرد فعلی",
}

PSERVICES_PRINT_CONFIG = PrintConfig(
    table_name="PServices",
    window_title="چاپ لیست سرویس‌ها",
    remove_columns=REMOVE_COLUMNS,
    column_labels=COLUMN_LABELS_PERSIAN,
)


def run_print_pservices(db_config=None):
    """اجرای چاپ لیست سرویس‌ها"""
    run_print_app(PSERVICES_PRINT_CONFIG, db_config=db_config)


if __name__ == "__main__":
    run_print_pservices()

