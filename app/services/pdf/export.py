import re
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xhtml2pdf import pisa

from app.services.fetch import download_file, fetch_data

DOWNLOAD_DIR = Path("download")
BASE_ORIGIN = "https://tulieuvankien.dangcongsan.vn"

_BUNDLED_FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
_BUNDLED_REGULAR = _BUNDLED_FONT_DIR / "NotoSans-Regular.ttf"
_BUNDLED_BOLD = _BUNDLED_FONT_DIR / "NotoSans-Bold.ttf"
_FONT_REGISTERED = False

_ALLOWED_TAGS = {
    "p",
    "br",
    "div",
    "em",
    "i",
    "strong",
    "b",
    "u",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "table",
    "thead",
    "tbody",
    "tr",
    "td",
    "th",
    "img",
}


def _register_fonts() -> tuple[str, str]:
    global _FONT_REGISTERED
    if not _BUNDLED_REGULAR.exists():
        raise FileNotFoundError(
            f"Thiếu font {_BUNDLED_REGULAR}. Hãy giữ app/assets/fonts/NotoSans-*.ttf."
        )
    regular_name = "NotoSans"
    bold_name = "NotoSans-Bold"
    if not _FONT_REGISTERED:
        pdfmetrics.registerFont(TTFont(regular_name, str(_BUNDLED_REGULAR)))
        bold_path = _BUNDLED_BOLD if _BUNDLED_BOLD.exists() else _BUNDLED_REGULAR
        pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
        _FONT_REGISTERED = True
    return regular_name, bold_name


def _safe_filename(title: str, max_len: int = 80) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "_", title).strip()
    name = re.sub(r"\s+", " ", name)
    if not name:
        name = "van-kien"
    return name[:max_len]


def _pdf_path(out_dir: Path, title: str) -> Path:
    return out_dir / f"{_safe_filename(title)}.pdf"


def _html_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _extract_vhv_ids(html: str) -> tuple[str, str]:
    """Lấy itemId + site từ khối $.extend(VHV, {...})."""
    blocks = re.findall(
        r"\$\.extend\(\s*VHV\s*,\s*\{(.*?)\}\s*\)\s*;",
        html,
        flags=re.S,
    )
    for body in blocks:
        item = re.search(r'itemId\s*:\s*"([^"]+)"', body)
        site = re.search(r"""site\s*:\s*['"]?(\d+)['"]?""", body)
        if item and site:
            return item.group(1), site.group(1)
    raise ValueError("Không tìm thấy itemId/site trong $.extend(VHV, {...})")


def _print_url(item_id: str, site: str) -> str:
    return f"{BASE_ORIGIN}/?&page=Article.Print.detail&id={item_id}&site={site}"


def _abs_url(src: str | None) -> str:
    if not src:
        return ""
    return urljoin(BASE_ORIGIN + "/", src)


def _extract_text_align(style: str | None) -> str | None:
    if not style:
        return None
    match = re.search(r"text-align\s*:\s*([a-zA-Z%-]+)", style, flags=re.I)
    if not match:
        return None
    align = match.group(1).strip().lower()
    if align in {"left", "right", "center", "justify"}:
        return align
    return None


def _clean_fragment(node: Tag | None) -> str:
    """Làm sạch HTML nội dung cho xhtml2pdf."""
    if node is None:
        return ""

    clone = BeautifulSoup(str(node), "lxml")
    root = clone.body if clone.body else clone

    for bad in root.find_all(
        ["script", "style", "noscript", "iframe", "svg", "button", "a"]
    ):
        if bad.name == "a":
            bad.unwrap()
        else:
            bad.decompose()

    for _ in range(20):
        wrappers = root.find_all(["span", "font"])
        if not wrappers:
            break
        for el in wrappers:
            el.unwrap()

    for el in list(root.find_all(True)):
        if not isinstance(el, Tag):
            continue
        if el.name not in _ALLOWED_TAGS:
            el.unwrap()
            continue
        if el.name == "img":
            src = _abs_url(el.get("src"))
            alt = el.get("alt", "")
            el.attrs = {"src": src, "alt": alt}
            if src:
                el["style"] = "max-width: 100%; height: auto;"
            continue
        align = _extract_text_align(el.get("style"))
        el.attrs = {}
        if align:
            el["style"] = f"text-align: {align};"

    parts: list[str] = []
    for child in root.contents:
        if isinstance(child, NavigableString):
            text = str(child).strip()
            if text:
                parts.append(f"<p>{_html_escape(text)}</p>")
        else:
            parts.append(str(child))
    return "".join(parts)


def _parse_print_html(html: str) -> tuple[str, str, str, str, str]:
    """
    Parse trang Article.Print.detail.
    Trả về (title, ngay_dang, short_intro_html, content_html, logo_url).
    """
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one("#box_details_news .w670, #print_page, .main_content_detail")
    if root is None:
        root = soup

    logo_tag = soup.select_one(
        "#print_page .header_left_logo img, .header_left_logo img"
    )
    logo_url = _abs_url(logo_tag.get("src") if logo_tag else None)

    title_tag = root.select_one("h1.article-title, h1.title-detail, .title_news h1")
    title = (
        " ".join(title_tag.get_text(" ", strip=True).split())
        if title_tag
        else "Van kien"
    )

    date_tag = root.select_one(".block_timer, .post-date")
    ngay_dang = (
        " ".join(date_tag.get_text(" ", strip=True).split()) if date_tag else ""
    )

    intro_tag = root.select_one(".short_intro")
    short_intro = ""
    if intro_tag:
        text = " ".join(intro_tag.get_text(" ", strip=True).split())
        if text:
            short_intro = f"<p class='short-intro'>{_html_escape(text)}</p>"

    content = root.select_one(
        ".fck_detail .manazine-content, .fck_detail, .manazine-content, .article-content"
    )
    content_html = _clean_fragment(content)
    if not content_html and content is not None:
        paragraphs = []
        for p in content.find_all("p"):
            text = " ".join(p.get_text(" ", strip=True).split())
            if text:
                paragraphs.append(
                    f"<p style='text-align: justify;'>{_html_escape(text)}</p>"
                )
        content_html = "".join(paragraphs) or (
            f"<p>{_html_escape(content.get_text(' ', strip=True))}</p>"
        )

    return title, ngay_dang, short_intro, content_html, logo_url


def _build_print_html(
    title: str,
    ngay_dang: str,
    short_intro: str,
    content_html: str,
    logo_url: str,
) -> str:
    regular, bold = _register_fonts()
    regular_uri = _BUNDLED_REGULAR.resolve().as_uri()
    bold_uri = (
        _BUNDLED_BOLD if _BUNDLED_BOLD.exists() else _BUNDLED_REGULAR
    ).resolve().as_uri()

    logo_html = (
        f'<img class="logo" src="{_html_escape(logo_url)}" alt="logo"/>'
        if logo_url
        else ""
    )
    ngay_html = (
        f'<div class="meta">{_html_escape(ngay_dang)}</div>' if ngay_dang else ""
    )
    body_html = content_html or "<p>(Không lấy được nội dung bài viết)</p>"
    safe_title = _html_escape(title)

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8"/>
  <style>
    @font-face {{
      font-family: "{regular}";
      src: url("{regular_uri}");
    }}
    @font-face {{
      font-family: "{bold}";
      src: url("{bold_uri}");
    }}
    @page {{
      size: A4;
      margin: 1.5cm 2cm;
    }}
    body {{
      font-family: "{regular}";
      font-size: 12pt;
      line-height: 1.6;
      color: #111;
      margin: 0;
      padding: 0;
    }}
    .header {{
      width: 100%;
      margin-bottom: 8px;
    }}
    .logo {{
      height: 64px;
      width: auto;
    }}
    .divider {{
      border-top: 1px solid #ccc;
      margin: 8px 0 12px 0;
    }}
    .meta {{
      font-size: 10pt;
      color: #666;
      margin-bottom: 8px;
    }}
    h1.title {{
      font-family: "{bold}";
      font-size: 16pt;
      line-height: 1.35;
      color: #333;
      margin: 0 0 12px 0;
    }}
    .short-intro {{
      font-size: 11pt;
      color: #444;
      margin: 0 0 14px 0;
      line-height: 1.5;
    }}
    p {{
      margin: 0 0 10px 0;
    }}
    em, i {{
      font-style: italic;
    }}
    strong, b {{
      font-family: "{bold}";
    }}
  </style>
</head>
<body>
  <div class="header">{logo_html}</div>
  <div class="divider"></div>
  {ngay_html}
  <h1 class="title">{safe_title}</h1>
  {short_intro}
  <div class="content">
    {body_html}
  </div>
</body>
</html>
"""


def _fetch_print_page(article_url: str) -> tuple[str, str]:
    """
    Fetch bài chi tiết → lấy itemId/site từ VHV → fetch trang in.
    Trả về (print_html, print_url).
    """
    article_html = fetch_data(article_url)
    item_id, site = _extract_vhv_ids(article_html)
    print_url = _print_url(item_id, site)
    print_html = fetch_data(print_url)
    return print_html, print_url


def export_article_to_pdf(
    url: str,
    title: str | None = None,
    output_dir: Path | None = None,
) -> tuple[Path, str]:
    """
    Lấy trang Article.Print.detail → render PDF bố cục giống trang in.
    Trả về (đường_dẫn_pdf, ngay_dang).
    """
    out_dir = output_dir or DOWNLOAD_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    print_html, print_url = _fetch_print_page(url)
    parsed_title, ngay_dang, short_intro, content_html, logo_url = _parse_print_html(
        print_html
    )
    final_title = title or parsed_title
    path = _pdf_path(out_dir, final_title)
    html_doc = _build_print_html(
        final_title, ngay_dang, short_intro, content_html, logo_url
    )

    tmp_path = path.with_suffix(".pdf.tmp")
    try:
        with open(tmp_path, "wb") as output:
            result = pisa.CreatePDF(
                src=BytesIO(html_doc.encode("utf-8")),
                dest=output,
                encoding="utf-8",
            )
        if result.err:
            raise RuntimeError(f"Tạo PDF thất bại cho URL in: {print_url}")
        tmp_path.replace(path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return path.resolve(), ngay_dang


def export_documents_to_pdf(
    documents: list[dict],
    output_dir: Path,
) -> list[dict]:
    """Tạo PDF vào output_dir; gắn tên file + ngày đăng vào từng document."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for doc in documents:
        url = doc.get("url", "")
        title = doc.get("ten_van_kien", "")
        if not url:
            doc["tap_tin"] = ""
            doc["ngay_dang"] = ""
            continue
        try:
            pdf_path, ngay_dang = export_article_to_pdf(
                url, title, output_dir=output_dir
            )
            doc["tap_tin"] = str(pdf_path.resolve())
            doc["ngay_dang"] = ngay_dang
        except Exception as exc:
            doc["tap_tin"] = f"Lỗi: {exc}"
            doc["ngay_dang"] = ""
    return documents


def _tap_folder_name(title: str) -> str:
    """Tên thư mục từng tập: 'Tập 47' (fallback = tiêu đề)."""
    from app.schemas.document import extract_tap_number

    tap = extract_tap_number(title)
    if tap is not None:
        return f"Tập {tap}"
    return _safe_filename(title) or "sach"


def download_book_pdfs(
    books: list[dict],
    output_dir: Path,
) -> int:
    """
    Tải PDF từ book['tap_tin'] (URL remote) vào
    output_dir/Tập N/<tiêu đề>.pdf
    Giữ nguyên tap_tin = URL tải về trong Excel.
    Gắn _pdf_path (local) để bước cắt mục lục dùng.
    Trả về số file tải thành công.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    ok = 0
    for book in books:
        pdf_url = (book.get("tap_tin") or "").strip()
        title = book.get("ten_van_kien", "") or "sach"
        book.pop("_pdf_path", None)
        if not pdf_url or not pdf_url.startswith("http"):
            continue
        tap_dir = output_dir / _tap_folder_name(title)
        tap_dir.mkdir(parents=True, exist_ok=True)
        dest = tap_dir / f"{_safe_filename(title)}.pdf"
        try:
            path = download_file(pdf_url, dest)
            book["_pdf_path"] = str(path)
            ok += 1
        except Exception:
            continue
    return ok
