from fastapi import APIRouter, HTTPException

from app.schemas.document import CrawlBookRequest, CrawlResponse, extract_tap_number
from app.services.excel.export import export_to_excel, resolve_package_dir
from app.services.fetch import fetch_data
from app.services.parse import parse_book_detail, parse_books
from app.services.pdf.export import download_book_pdfs
from app.services.pdf.toc import extract_books_toc

router = APIRouter(prefix="/crawl", tags=["crawl"])

MAX_PAGES = 100


@router.post("/book", response_model=CrawlResponse)
def crawl_books_to_excel(body: CrawlBookRequest) -> CrawlResponse:
    """
    Crawl danh sách Văn kiện Đảng toàn tập theo pageNo,
    lọc theo start (số tập), vào từng trang chi tiết lấy Xem sách + PDF,
    ghi Excel trong download/<filename>/, mỗi tập 1 folder
    (PDF đầy đủ + PDF mục lục).
    """
    try:
        all_books: list[dict] = []
        seen_urls: set[str] = set()
        page_no = body.page_no
        pages_fetched = 0

        while pages_fetched < MAX_PAGES:
            html = fetch_data(body.page_url(page_no))
            books = parse_books(html)
            if not books:
                break

            new_count = 0
            for book in books:
                url = book["url"]
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                new_count += 1

                tap = extract_tap_number(book.get("ten_van_kien", ""))
                if tap is None or tap < body.start:
                    continue
                all_books.append(book)

            if new_count == 0:
                break

            page_no += 1
            pages_fetched += 1

        if not all_books:
            return CrawlResponse(
                success=False,
                message=(
                    "Không tìm thấy sách phù hợp "
                    f"(start={body.start})"
                ),
                file_path=None,
                sheet=body.sheet,
                row_count=0,
            )

        all_books.sort(
            key=lambda b: extract_tap_number(b.get("ten_van_kien", "")) or 0
        )

        for book in all_books:
            detail_html = fetch_data(book["url"])
            detail = parse_book_detail(detail_html)
            book["xem_sach"] = detail.get("xem_sach", "")
            book["tap_tin"] = detail.get("tap_tin", "")

        package_dir = resolve_package_dir(body.filename)
        pdf_ok = download_book_pdfs(all_books, output_dir=package_dir)
        toc_ok = extract_books_toc(all_books)

        path = export_to_excel(
            documents=all_books,
            filename=body.filename,
            sheet_name=body.sheet,
            include_book=True,
            output_dir=package_dir,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return CrawlResponse(
        success=True,
        message=(
            f"Đã ghi {len(all_books)} sách + tải {pdf_ok} PDF "
            f"+ cắt {toc_ok} mục lục "
            f"(từ Tập {body.start}+, pageNo={body.page_no}→{page_no - 1}) "
            f"trong thư mục {path.parent}"
        ),
        file_path=str(path),
        sheet=body.sheet,
        row_count=len(all_books),
    )
