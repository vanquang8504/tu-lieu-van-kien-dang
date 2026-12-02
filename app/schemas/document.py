import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel, Field, HttpUrl, field_validator


class CrawlRequest(BaseModel):
    url: HttpUrl = Field(
        ...,
        description="URL trang danh sách văn kiện cần crawl",
    )
    filename: str = Field(
        default="van-ban.xlsx",
        description="Tên file Excel (lưu trong thư mục download/)",
    )
    sheet: str = Field(
        default="VanBan",
        min_length=1,
        max_length=31,
        description="Tên sheet cần ghi",
    )
    pdf: bool = Field(
        default=False,
        description="true = tải/tạo PDF từng bài và thêm cột Tập tin vào Excel",
    )

    @field_validator("filename")
    @classmethod
    def normalize_filename(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("filename không được để trống")
        # chặn path traversal: chỉ lấy tên file
        name = name.replace("\\", "/").split("/")[-1]
        if not name.lower().endswith(".xlsx"):
            name = f"{name}.xlsx"
        return name

    @field_validator("sheet")
    @classmethod
    def normalize_sheet(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("sheet không được để trống")
        # Excel không cho phép: \ / ? * [ ]
        for ch in r"\/?*[]":
            name = name.replace(ch, "_")
        return name[:31]


_TAP_RE = re.compile(r"t[ậàảãá]p\s*(\d+)", re.IGNORECASE)


def extract_tap_number(title: str) -> int | None:
    """Lấy số tập từ tiêu đề, ví dụ 'Văn kiện Đảng toàn tập - Tập 47' → 47."""
    match = _TAP_RE.search(title or "")
    if not match:
        return None
    return int(match.group(1))


class CrawlBookRequest(BaseModel):
    page_no: int = Field(
        default=1,
        ge=1,
        alias="pageNo",
        description="pageNo bắt đầu; API sẽ tự tăng đến khi hết sách",
    )
    start: int = Field(
        default=1,
        ge=1,
        description="Chỉ lấy sách từ số tập này trở đi (ví dụ 20 → Tập 20, 21, ...)",
    )
    filename: str = Field(
        default="van-kien-dang-toan-tap.xlsx",
        description="Tên file Excel (lưu trong thư mục download/)",
    )
    sheet: str = Field(
        default="Sach",
        min_length=1,
        max_length=31,
        description="Tên sheet cần ghi",
    )
    url: str = Field(
        default="https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap",
        description="URL danh sách sách (không cần ?pageNo=...)",
    )

    model_config = {"populate_by_name": True}

    def page_url(self, page_no: int) -> str:
        parts = urlsplit(self.url.strip())
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        query["pageNo"] = str(page_no)
        return urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
        )

    @field_validator("filename")
    @classmethod
    def normalize_filename(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("filename không được để trống")
        name = name.replace("\\", "/").split("/")[-1]
        if not name.lower().endswith(".xlsx"):
            name = f"{name}.xlsx"
        return name

    @field_validator("sheet")
    @classmethod
    def normalize_sheet(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("sheet không được để trống")
        for ch in r"\/?*[]":
            name = name.replace(ch, "_")
        return name[:31]


class CrawlResponse(BaseModel):
    success: bool
    message: str
    file_path: str | None = None
    sheet: str | None = None
    row_count: int = 0
