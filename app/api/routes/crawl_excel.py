from fastapi import APIRouter, HTTPException

from app.schemas.document import CrawlRequest, CrawlResponse
from app.services.fetch import fetch_data
from app.services.parse import parse_documents
from app.services.excel.export import export_to_excel, resolve_package_dir
from app.services.pdf.export import export_documents_to_pdf

router = APIRouter(prefix="/crawl", tags=["crawl"])


@router.post("/excel", response_model=CrawlResponse)
def crawl_to_excel(body: CrawlRequest) -> CrawlResponse:
    try:
        html = fetch_data(str(body.url))
        documents = parse_documents(html)
        if not documents:
            return CrawlResponse(
                success=False,
                message="Không tìm thấy dữ liệu trong HTML",
                file_path=None,
                sheet=body.sheet,
                row_count=0,
            )

        package_dir = None
        if body.pdf:
            package_dir = resolve_package_dir(body.filename)
            documents = export_documents_to_pdf(documents, output_dir=package_dir)

        path = export_to_excel(
            documents=documents,
            filename=body.filename,
            sheet_name=body.sheet,
            include_pdf=body.pdf,
            output_dir=package_dir,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if body.pdf:
        message = (
            f"Đã ghi {len(documents)} dòng vào Excel và PDF "
            f"trong thư mục {path.parent}"
        )
    else:
        message = f"Đã ghi {len(documents)} dòng vào Excel"

    return CrawlResponse(
        success=True,
        message=message,
        file_path=str(path),
        sheet=body.sheet,
        row_count=len(documents),
    )
