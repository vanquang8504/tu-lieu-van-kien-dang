# Crawl Tư liệu – Văn kiện Đảng

API FastAPI dùng để thu thập dữ liệu từ cổng [tulieuvankien.dangcongsan.vn](https://tulieuvankien.dangcongsan.vn): danh sách văn kiện (Excel ± PDF) và *Văn kiện Đảng toàn tập* (Excel + PDF đầy đủ + PDF mục lục theo từng tập).

> **Mốc đóng băng nghiên cứu:** 01–02/12/2026  
> **Hướng dẫn tái lập chi tiết (A→Z + ảnh):** `docs/HUONG-DAN-TAI-LAP-THU-THAP.docx`

### Tính năng chính

- Crawl theo URL danh sách văn kiện (`POST /crawl/excel`)
- Crawl *Văn kiện Đảng toàn tập*: phân trang `pageNo`, lọc số tập `start`, tải PDF, cắt mục lục (`POST /crawl/book`)
- Xuất Excel; kết quả nằm trong thư mục `download/` (cùng cấp với `app/`)
- Mỗi tập sách → folder riêng `Tập N/` chứa PDF đầy đủ + PDF mục lục

---

## Yêu cầu trước khi bắt đầu

Cài sẵn trên máy:

| Công cụ | Mục đích | Kiểm tra đã cài chưa |
|---------|----------|----------------------|
| **Python 3.10+** | Chạy dự án | `python --version` (Windows) hoặc `python3 --version` (macOS/Linux) |
| **pip** | Cài thư viện Python | `pip --version` |
| **Git** | Clone code từ repo | `git --version` |

Nếu chưa có Python: tải tại [https://www.python.org/downloads/](https://www.python.org/downloads/).  
Trên Windows, khi cài nhớ tick **“Add python.exe to PATH”**.

---

## Cài đặt & chạy (làm lần lượt)

> **Quan trọng:** Hầu hết lệnh bên dưới phải chạy khi bạn đang **đứng trong thư mục gốc của dự án**  
> (thư mục có file `requirements.txt`, `README.md` và thư mục `app/`).  
> Ví dụ đường dẫn Windows: `D:\...\crawl-tu-lieu-van-kien-dang`

### 0) Mở terminal ở đúng thư mục dự án

Cách nhanh trên Windows (Cursor / VS Code):

1. Mở folder dự án trong editor  
2. Menu **Terminal → New Terminal** (hoặc `` Ctrl+` ``)  
3. Terminal sẽ mở sẵn đúng thư mục dự án  

Hoặc mở **PowerShell / CMD** rồi `cd` vào thư mục dự án:

```powershell
cd D:\myProject\crawl-v2\crawl-tu-lieu-van-kien-dang
```

Kiểm tra đang đúng chỗ: gõ `dir` (Windows) hoặc `ls` (macOS/Linux) — phải thấy `app`, `requirements.txt`, `README.md`.

---

### 1) Clone dự án về máy

Chỉ làm lần đầu. Có thể chạy ở thư mục cha:

```bash
git clone https://github.com/vanquang8504/tu-lieu-van-kien-dang.git
cd tu-lieu-van-kien-dang
```

Nếu đã có sẵn code trên máy, bỏ qua bước này và chỉ `cd` vào thư mục dự án.

---

### 2) Tạo môi trường ảo & cài thư viện

#### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

| Lệnh | Ý nghĩa |
|------|---------|
| `python -m venv .venv` | Tạo thư mục `.venv` (chỉ cần 1 lần) |
| `.\.venv\Scripts\Activate.ps1` | Bật môi trường ảo — đầu dòng có `(.venv)` |
| `pip install -r requirements.txt` | Cài FastAPI, uvicorn, openpyxl, pymupdf, … |

Nếu PowerShell chặn script:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**CMD:**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

#### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Mỗi lần mở terminal mới

Phải **activate lại** `.venv` trước khi chạy server:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- Windows CMD: `.venv\Scripts\activate.bat`
- macOS/Linux: `source .venv/bin/activate`

---

### 3) Chạy server API

```bash
uvicorn app.main:app --reload
```

Thành công sẽ thấy khoảng:

```text
Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
Application startup complete.
```

**Giữ cửa sổ terminal này mở.** Tắt server: `Ctrl + C`.

| Địa chỉ | Mục đích |
|---------|----------|
| [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) | Kiểm tra sống → `{"status":"ok"}` |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI |
| `POST /crawl/excel` | Crawl danh sách văn kiện |
| `POST /crawl/book` | Crawl Văn kiện Đảng toàn tập |

---

## Lấy URL nguồn trên website (tóm tắt)

1. Mở [https://tulieuvankien.dangcongsan.vn/](https://tulieuvankien.dangcongsan.vn/)  
2. Vào **Tư liệu Văn kiện Đảng** → **Văn kiện Đảng toàn tập**  
3. Copy URL thanh địa chỉ, ví dụ:

```text
https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap
```

4. Dán vào field `url` của body `POST /crawl/book`  

Chi tiết từng bước + ảnh có khoanh vùng URL: xem file Word trong `docs/`.

---

## API `POST /crawl/excel`

Crawl trang danh sách văn kiện (Article-News) → Excel; tùy chọn tạo PDF từng bài.

### Body JSON

| Field | Kiểu | Bắt buộc | Mặc định | Mô tả |
|-------|------|----------|----------|--------|
| `url` | string (URL) | **Có** | — | URL trang danh sách văn kiện (copy từ trình duyệt) |
| `filename` | string | Không | `van-ban.xlsx` | Tên file Excel trong `download/` (thiếu `.xlsx` thì tự thêm) |
| `sheet` | string | Không | `VanBan` | Tên sheet Excel (1–31 ký tự) |
| `pdf` | bool | Không | `false` | `true` = tạo PDF từng bài + cột Tập tin; lưu trong `download/<tên_file>/` |

### Ví dụ body

```json
{
  "url": "https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/dieu-le-dang",
  "filename": "dieu-le-dang.xlsx",
  "sheet": "VanBan",
  "pdf": false
}
```

---

## API `POST /crawl/book`

Crawl danh sách sách *Văn kiện Đảng toàn tập*, lọc theo số tập, tải PDF, cắt mục lục, ghi Excel.

### Body JSON

| Field | Kiểu | Bắt buộc | Mặc định | Mô tả |
|-------|------|----------|----------|--------|
| `pageNo` | int (≥1) | Không | `1` | Trang danh sách bắt đầu; API **tự tăng** đến hết |
| `start` | int (≥1) | Không | `1` | Chỉ lấy sách có số tập ≥ giá trị này (vd `47` → Tập 47+) |
| `filename` | string | Không | `van-kien-dang-toan-tap.xlsx` | Tên Excel + tên thư mục gốc kết quả |
| `sheet` | string | Không | `Sach` | Tên sheet Excel |
| `url` | string | Không | URL Văn kiện Đảng toàn tập | URL danh sách sách (**không cần** `?pageNo=`) |

### Ví dụ body

```json
{
  "pageNo": 1,
  "start": 47,
  "filename": "van-kien-dang-toan-tap.xlsx",
  "sheet": "Sach",
  "url": "https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap"
}
```

### Ví dụ response

```json
{
  "success": true,
  "message": "Đã ghi 2 sách + tải 2 PDF + cắt 2 mục lục (từ Tập 47+, ...) trong thư mục ...",
  "file_path": "D:\\...\\download\\van-kien-dang-toan-tap\\van-kien-dang-toan-tap.xlsx",
  "sheet": "Sach",
  "row_count": 2
}
```

**Lưu ý:**

- Crawl nhiều tập / tải PDF có thể mất nhiều phút — đợi đến khi có response  
- Đóng file Excel cùng tên nếu đang mở trên Windows  
- Cột **Tải về (PDF)** trong Excel vẫn là **URL remote**; file PDF nằm trong folder `Tập N/`

---

## 3 cách gọi API

> **Điều kiện chung:** server đang chạy (`uvicorn ...`) ở terminal khác.  
> Gọi khi server chưa bật → connection refused.

### Cách 1 — CMD / PowerShell / Terminal

#### PowerShell — `Invoke-RestMethod`

```powershell
$body = @{
  pageNo   = 1
  start    = 47
  filename = "van-kien-dang-toan-tap.xlsx"
  sheet    = "Sach"
  url      = "https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/crawl/book" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

#### PowerShell — `curl.exe`

```powershell
curl.exe -X POST "http://127.0.0.1:8000/crawl/book" `
  -H "Content-Type: application/json" `
  -d "{\"pageNo\":1,\"start\":47,\"filename\":\"van-kien-dang-toan-tap.xlsx\",\"sheet\":\"Sach\",\"url\":\"https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap\"}"
```

> Trên PowerShell, `curl` đôi khi là alias của `Invoke-WebRequest` — nên dùng `curl.exe`.

#### CMD / bash / macOS / Linux

```bash
curl -X POST "http://127.0.0.1:8000/crawl/book" \
  -H "Content-Type: application/json" \
  -d '{"pageNo":1,"start":47,"filename":"van-kien-dang-toan-tap.xlsx","sheet":"Sach","url":"https://tulieuvankien.dangcongsan.vn/tu-lieu-van-kien-dang/van-kien-dang-toan-tap"}'
```

---

### Cách 2 — Swagger UI (`/docs`)

1. Đảm bảo server đang chạy  
2. Mở [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
3. Chọn **`POST /crawl/book`** (hoặc `/crawl/excel`) → **Try it out**  
4. Sửa Request body JSON → **Execute**  
5. Xem Response (`file_path`, `row_count`, …)  
6. Mở thư mục `download/` trong project  

---

### Cách 3 — Postman

1. Import `postman/Crawl-Tu-Lieu-Van-Kien.postman_collection.json` **hoặc** tạo request mới  
2. Method **POST** — URL: `http://127.0.0.1:8000/crawl/book`  
3. Headers: `Content-Type` = `application/json`  
4. Body → **raw** → **JSON** → dán body mẫu ở trên  
5. **Send** → lấy file trong `download/`  

---

## Cấu trúc thư mục kết quả (sách)

```text
download/van-kien-dang-toan-tap/
  van-kien-dang-toan-tap.xlsx
  Tập 47/
    Văn kiện Đảng toàn tập - Tập 47.pdf
    Văn kiện Đảng toàn tập - Tập 47 - Muc luc.pdf
  Tập 48/
    ...
```

---

## Cấu trúc mã nguồn (tóm tắt)

```text
crawl-tu-lieu-van-kien-dang/     ← thư mục gốc (chạy lệnh ở đây)
├── app/
│   ├── main.py                  # Entrypoint FastAPI
│   ├── api/routes/
│   │   ├── crawl_excel.py       # POST /crawl/excel
│   │   └── crawl_book.py        # POST /crawl/book
│   ├── schemas/document.py      # Request / Response
│   ├── services/
│   │   ├── fetch.py             # Tải HTML / PDF
│   │   ├── parse.py             # Parse danh sách & chi tiết sách
│   │   ├── excel/export.py      # Ghi Excel
│   │   └── pdf/
│   │       ├── export.py        # PDF bài viết + tải PDF sách
│   │       └── toc.py           # Cắt trang mục lục (PyMuPDF)
│   └── assets/fonts/            # Noto Sans (PDF tiếng Việt)
├── download/                    # Kết quả chạy (không commit)
├── docs/                        # Tài liệu tái lập + ảnh minh họa
├── postman/                     # Collection Postman
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Vai trò hỗ trợ của AI trong dự án

Dự án được xây dựng trong 01–02/12/2026 với sự hỗ trợ của **AI coding assistant (Cursor / Claude)**:

| Việc AI hỗ trợ | Việc người nghiên cứu quyết định / kiểm chứng |
|----------------|-----------------------------------------------|
| Phân tích HTML website, đề xuất selector (`#module19`, nút Xem sách / Tải về) | Chọn nguồn dữ liệu, phạm vi tập sách, mục tiêu nghiên cứu |
| Viết / chỉnh FastAPI routes, schema body, parse HTML, xuất Excel | Review logic, chạy thử, đối chiếu với website |
| Thiết kế cắt PDF mục lục bằng PyMuPDF (mục lục ở cuối sách, encoding lỗi) | Kiểm tra file PDF mục lục có đúng trang không |
| Soạn README, Postman collection, tài liệu tái lập | Chốt nội dung báo cáo, đóng băng phiên bản |

AI **không thay** bước kiểm chứng thủ công: luôn đối chiếu vài dòng Excel / vài file PDF với trang nguồn trước khi dùng số liệu cho nghiên cứu.

---

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|------------|------------------------|------------|
| `ModuleNotFoundError` / không có `uvicorn` | Chưa activate `.venv` hoặc chưa `pip install` | `cd` dự án → activate → `pip install -r requirements.txt` |
| Connection refused khi gọi API | Server chưa chạy | Activate `.venv`, chạy lại `uvicorn app.main:app --reload` |
| `{"detail":"Not Found"}` | Sai path hoặc dùng GET | Đúng `POST /crawl/book` hoặc `/crawl/excel` |
| `row_count = 0` / không tìm thấy sách | `start` quá cao, URL sai, HTML đổi | Hạ `start`, mở URL trên trình duyệt kiểm tra |
| Không ghi được Excel | File `.xlsx` đang mở | Đóng Excel rồi gọi API lại |
| PowerShell chặn `Activate.ps1` | Execution Policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

---

## Giấy phép / mục đích

Mã nguồn phục vụ **nghiên cứu / học thuật** về quy trình thu thập dữ liệu công khai. Người tái lập cần tuân thủ điều khoản website nguồn và pháp luật hiện hành.
