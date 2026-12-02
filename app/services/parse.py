from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

BASE_URL = "https://tulieuvankien.dangcongsan.vn"
VN_TZ = timezone(timedelta(hours=7))


def parse_documents(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    rows = soup.select("#module19 article.Article-News")
    documents = []

    for row in rows:
        link = row.select_one(".article-title a")
        if link is None:
            continue

        detail_href = link.get("href", "").strip()
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title or not detail_href:
            continue

        documents.append(
            {
                "ten_van_kien": title,
                "url": urljoin(BASE_URL, detail_href),
                "ngay_gio_thu_thap": datetime.now(VN_TZ).strftime("%d/%m/%Y %H:%M:%S"),
            }
        )

    return documents


def parse_books(html: str) -> list[dict]:
    """Parse danh sách sách trong #module19 (.post-title a)."""
    soup = BeautifulSoup(html, "lxml")
    links = soup.select("#module19 .post-title a, #module19 .item-block .post-title a")
    books: list[dict] = []
    seen: set[str] = set()

    for link in links:
        detail_href = (link.get("href") or "").strip()
        title = " ".join(
            (link.get("title") or link.get_text(" ", strip=True) or "").split()
        )
        if not title or not detail_href:
            continue
        url = urljoin(BASE_URL, detail_href)
        if url in seen:
            continue
        seen.add(url)
        books.append(
            {
                "ten_van_kien": title,
                "url": url,
                "ngay_gio_thu_thap": datetime.now(VN_TZ).strftime("%d/%m/%Y %H:%M:%S"),
            }
        )

    return books


def parse_book_detail(html: str) -> dict:
    """
    Parse trang chi tiết sách (#module19):
    - xem_sach: nút "Xem sách"
    - tap_tin: nút "Tải về" (PDF)
    """
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one("#module19") or soup

    xem_sach = ""
    xem_a = root.select_one(
        'a.btn-action-primary[title="Xem sách"], a.btn.btn-action-primary'
    )
    if xem_a and xem_a.get("href"):
        xem_sach = urljoin(BASE_URL, xem_a["href"].strip())

    tap_tin = ""
    pdf_a = root.select_one(
        'a.btn-action-info[download], a.btn.btn-action-info[href*=".pdf"]'
    )
    if pdf_a and pdf_a.get("href"):
        tap_tin = urljoin(BASE_URL, pdf_a["href"].strip())

    return {"xem_sach": xem_sach, "tap_tin": tap_tin}
