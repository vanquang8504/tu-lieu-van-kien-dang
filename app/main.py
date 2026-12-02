from fastapi import FastAPI

from app.api.routes.crawl_book import router as crawl_book_router
from app.api.routes.crawl_excel import router as crawl_excel_router

app = FastAPI(title="Crawl Tu Lieu Van Kien Dang")
app.include_router(crawl_excel_router)
app.include_router(crawl_book_router)


@app.get("/health")
def health():
    return {"status": "ok"}
