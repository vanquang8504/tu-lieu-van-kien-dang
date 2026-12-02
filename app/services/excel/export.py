from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DOWNLOAD_DIR = Path("download")

BASE_COLUMNS = [
    ("stt", "STT"),
    ("ten_van_kien", "Tên văn kiện"),
    ("url", "Link chi tiết"),
    ("ngay_gio_thu_thap", "Ngày giờ thu thập"),
]

# Cột chèn trước Ngày giờ thu thập khi pdf=true
PDF_EXTRA_COLUMNS = [
    ("tap_tin", "Tập tin"),
]

# Cột cho crawl sách: Xem sách + PDF + Mục lục
BOOK_EXTRA_COLUMNS = [
    ("xem_sach", "Xem sách"),
    ("tap_tin", "Tải về (PDF)"),
    ("muc_luc", "Mục lục (PDF)"),
]

BASE_COL_WIDTHS = {
    "stt": 6,
    "ten_van_kien": 55,
    "url": 50,
    "xem_sach": 55,
    "tap_tin": 70,
    "muc_luc": 70,
    "ngay_gio_thu_thap": 20,
}


def _columns(include_pdf: bool = False, include_book: bool = False) -> list[tuple[str, str]]:
    cols = list(BASE_COLUMNS)
    insert_at = next(
        i for i, (key, _) in enumerate(cols) if key == "ngay_gio_thu_thap"
    )
    extras: list[tuple[str, str]] = []
    if include_book:
        extras.extend(BOOK_EXTRA_COLUMNS)
    elif include_pdf:
        extras.extend(PDF_EXTRA_COLUMNS)
    for offset, col in enumerate(extras):
        cols.insert(insert_at + offset, col)
    return cols


def _col_widths(columns: list[tuple[str, str]]) -> dict[int, float]:
    return {
        idx: BASE_COL_WIDTHS.get(key, 20)
        for idx, (key, _) in enumerate(columns, start=1)
    }

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="4472C4")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
CELL_ALIGN = Alignment(vertical="top", wrap_text=True)


def _write_header(ws, columns: list[tuple[str, str]]) -> None:
    labels = [label for _, label in columns]
    for col_idx, label in enumerate(labels, start=1):
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
    ws.row_dimensions[1].height = 22
    ws.freeze_panes = "A2"


def _apply_column_widths(ws, widths: dict[int, float]) -> None:
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _estimate_row_height(
    values: list,
    widths: dict[int, float],
    min_height: float = 18,
    max_height: float = 90,
) -> float:
    lines = 1
    for col_idx, value in enumerate(values, start=1):
        if value is None or value == "":
            continue
        text = str(value)
        width = widths.get(col_idx, 20)
        wrapped = 0
        for part in text.splitlines() or [""]:
            wrapped += max(1, (len(part) // max(int(width), 1)) + 1)
        lines = max(lines, wrapped)
    return min(max_height, max(min_height, lines * 15))


def _row_values(doc: dict, stt: int, columns: list[tuple[str, str]]) -> list:
    row = []
    for key, _ in columns:
        if key == "stt":
            row.append(stt)
            continue
        row.append(doc.get(key, ""))
    return row


def _get_or_create_sheet(wb, sheet_name: str):
    """Trùng tên sheet thì xóa dữ liệu cũ, chỉ giữ sheet trống để ghi mới."""
    if sheet_name in wb.sheetnames:
        del wb[sheet_name]
    return wb.create_sheet(title=sheet_name)


def resolve_package_dir(filename: str) -> Path:
    """
    Khi pdf=true: tạo thư mục download/<tên_file_không_đuôi>/
    chứa Excel + các PDF.
    """
    folder_name = Path(filename).stem
    package_dir = DOWNLOAD_DIR / folder_name
    package_dir.mkdir(parents=True, exist_ok=True)
    return package_dir


def export_to_excel(
    documents: list[dict],
    filename: str,
    sheet_name: str,
    include_pdf: bool = False,
    include_book: bool = False,
    output_dir: Path | None = None,
) -> Path:
    if include_pdf or include_book:
        out_dir = output_dir or resolve_package_dir(filename)
    else:
        out_dir = output_dir or DOWNLOAD_DIR
        out_dir.mkdir(parents=True, exist_ok=True)

    path = out_dir / filename
    columns = _columns(include_pdf=include_pdf, include_book=include_book)
    widths = _col_widths(columns)

    if path.exists():
        wb = load_workbook(path)
        ws = _get_or_create_sheet(wb, sheet_name)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name

    _write_header(ws, columns)

    for offset, doc in enumerate(documents, start=1):
        row_idx = offset + 1  # hàng 1 là header
        values = _row_values(doc, stt=offset, columns=columns)
        for col_idx, value in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = CELL_ALIGN
        ws.row_dimensions[row_idx].height = _estimate_row_height(values, widths)

    _apply_column_widths(ws, widths)
    wb.save(path)
    return path.resolve()
