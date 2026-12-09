# Office 365 & Prose Agent Skills

Bộ kỹ năng (Agent Skills) chạy hoàn toàn **local** để tạo, đọc, chỉnh sửa và kiểm định tài liệu **Microsoft Office 365 / PDF** (`.docx`, `.xlsx`, `.pptx`, `.pdf`) kết hợp với kỹ năng viết & biên tập văn xuôi song ngữ **Anh – Việt (`prose`)** chống AI slop có script kiểm chứng tự động.

Tương thích với **Antigravity**, **Claude Code**, **Codex**, và **Gemini CLI**.

---

## 1. Danh sách Skills trong repo

| Skill | Chức năng chính | Script chính |
| :--- | :--- | :--- |
| [`skills/office-word`](skills/office-word/SKILL.md) | Đọc, sửa placeholder giữ nguyên định dạng, tạo `.docx` chuẩn in ấn từ Markdown và render ảnh kiểm định | `scripts/word_tool.py` |
| [`skills/office-excel`](skills/office-excel/SKILL.md) | Đọc nhanh workbook lớn, cắt vùng dữ liệu, tạo bảng `.xlsx` có định dạng và cập nhật ô/công thức | `scripts/excel_tool.py` |
| [`skills/office-powerpoint`](skills/office-powerpoint/SKILL.md) | Đọc sâu (kể cả speaker notes & comments), dựng slide 16:9 từ thư viện template học thuật/kỹ thuật, kiểm tra lỗi & render PNG | `scripts/pptx_tool.py` |
| [`skills/office-pdf`](skills/office-pdf/SKILL.md) | Trích xuất Markdown có bảng, gộp/tách/xoay/đóng dấu PDF, biên dịch báo cáo đẹp bằng Typst và render PNG | `scripts/pdf_tool.py` |
| [`skills/prose`](skills/prose/SKILL.md) | Viết và biên tập tiếng Anh / tiếng Việt tự nhiên (chat, bài luận, báo cáo, bài báo học thuật Stage 6), kiểm định nhịp điệu & bảo toàn dữ kiện | `scripts/prose_verify.py` |

---

## 2. Yêu cầu cài đặt (Tool & Thư viện cần tải)

### A. Python (bắt buộc)
- **Python 3.10+** (khuyến nghị quản lý bằng [`uv`](https://docs.astral.sh/uv/) hoặc `venv`).
- Cài toàn bộ thư viện Python cho cả 5 skill bằng 1 lệnh:

```bash
pip install -r requirements.txt
```

Hoặc dùng `uv`:

```bash
uv pip install -r requirements.txt
```

> **Trên Windows (khuyến nghị thêm để render Word/PowerPoint bằng Microsoft Office COM thay vì LibreOffice):**
> ```powershell
> pip install pywin32 comtypes
> ```

**Chi tiết thư viện theo từng skill:**

| Skill | Thư viện Python (`pip`) | Công cụ hệ thống (CLI) |
| :--- | :--- | :--- |
| `office-word` | `python-docx`, `pymupdf` *(+ `pywin32` trên Windows)* | **Pandoc**, **LibreOffice** *(hoặc MS Word trên Windows)* |
| `office-excel` | `openpyxl`, `python-calamine` | Không cần |
| `office-powerpoint` | `python-pptx`, `lxml`, `Pillow`, `pymupdf`, `matplotlib`, `numpy` *(+ `pywin32`, `comtypes` trên Windows)* | **Pandoc**, **LibreOffice** *(hoặc MS PowerPoint trên Windows)*, tùy chọn **`officecli`** |
| `office-pdf` | `pymupdf`, `pymupdf4llm`, `typst` | Không cần *(gói Python `typst` đã tích hợp sẵn compiler)* |
| `prose` | **Không cần thư viện ngoài** (chỉ dùng Python standard library) | Không cần |

---

### B. Công cụ hệ thống (System CLI Tools)

1. **Pandoc** *(bắt buộc cho `office-word` và `office-powerpoint` khi chuyển Markdown → `.docx` / `.pptx`)*
   - **Windows (winget):** `winget install --id JohnMacFarlane.Pandoc -e`
   - **macOS (Homebrew):** `brew install pandoc`
   - **Ubuntu/Debian:** `sudo apt install pandoc`

2. **LibreOffice** *(dùng để render `.docx` / `.pptx` sang PDF/PNG phục vụ bước Vision QA; trên Windows nếu đã cài Microsoft Office 365 thì script tự ưu tiên Word/PowerPoint COM)*
   - **Windows (winget):** `winget install --id TheDocumentFoundation.LibreOffice -e`
   - **macOS (Homebrew):** `brew install --cask libreoffice`
   - **Ubuntu/Debian:** `sudo apt install libreoffice`

3. **`officecli` *(tùy chọn — cho chỉnh sửa OOXML/XML tinh vi trên `.pptx` / `.docx` / `.xlsx`)***
   - Chỉ cần cài khi dùng các lệnh chỉnh sửa trực tiếp `officecli` trong `office-powerpoint` hoặc chỉnh biểu đồ/tracked changes nâng cao.

4. **Kiểm tra nhanh môi trường sau khi cài:**
   ```bash
   python --version
   pandoc --version
   soffice --version   # nếu dùng LibreOffice
   ```

---

## 3. Cài đặt Skills vào Agent của bạn

Clone repo và copy các thư mục bên trong `skills/` vào thư mục skills toàn cục của agent:

```bash
git clone https://github.com/nguyendoanhcmut/office-prose-skills.git
cd office-prose-skills
```

- **Antigravity (Windows PowerShell):**
  ```powershell
  Copy-Item -Recurse -Force .\skills\* "$HOME\.gemini\config\skills\"
  ```
- **Antigravity (macOS / Linux):**
  ```bash
  cp -r skills/* ~/.gemini/config/skills/
  ```
- **Claude Code:**
  ```bash
  cp -r skills/* ~/.claude/skills/
  ```

---

## 4. Ghi chú

- Thư mục ảnh preview render sẵn (`skills/office-powerpoint/templates/previews/`) được lược bỏ để giữ repo nhẹ (~51 MB); toàn bộ file `.pptx` template và script render vẫn có đầy đủ.
- Kiểm thử nhanh `prose_verify.py` trên bất kỳ file Markdown nào:
  ```bash
  python skills/prose/scripts/prose_verify.py lint your-draft.md
  python skills/prose/scripts/prose_verify.py telemetry your-draft.md
  ```
