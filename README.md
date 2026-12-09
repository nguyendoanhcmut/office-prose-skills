# Office 365, LaTeX & Prose Agent Skills

Bộ kỹ năng (Agent Skills) chạy hoàn toàn **local** để soạn thảo, tạo, chỉnh sửa và kiểm định tài liệu **Microsoft Office 365 / PDF**, **LaTeX / Bài báo học thuật / Đề cương–Bài giảng / Hình vẽ khoa học Q1**, kết hợp với kỹ năng viết & biên tập văn xuôi song ngữ **Anh – Việt (`prose`)** chống AI slop có script kiểm chứng tự động.

Tương thích với **Antigravity**, **Claude Code**, **Codex**, và **Gemini CLI**.

---

## 1. Danh sách Skills trong repo (11 skills)

### A. Nhóm Microsoft Office 365 & PDF
| Skill | Chức năng chính | Script chính |
| :--- | :--- | :--- |
| [`skills/office-word`](skills/office-word/SKILL.md) | Đọc, sửa placeholder giữ nguyên định dạng, tạo `.docx` chuẩn in ấn từ Markdown và render ảnh kiểm định | `scripts/word_tool.py` |
| [`skills/office-excel`](skills/office-excel/SKILL.md) | Đọc nhanh workbook lớn, cắt vùng dữ liệu, tạo bảng `.xlsx` có định dạng và cập nhật ô/công thức | `scripts/excel_tool.py` |
| [`skills/office-powerpoint`](skills/office-powerpoint/SKILL.md) | Đọc sâu (kể cả speaker notes & comments), dựng slide 16:9 từ thư viện template học thuật/kỹ thuật, kiểm tra lỗi & render PNG | `scripts/pptx_tool.py` |
| [`skills/office-pdf`](skills/office-pdf/SKILL.md) | Trích xuất Markdown có bảng, gộp/tách/xoay/đóng dấu PDF, biên dịch báo cáo đẹp bằng Typst và render PNG | `scripts/pdf_tool.py` |

### B. Nhóm LaTeX, Bài báo & Hình vẽ Khoa học
| Skill | Chức năng chính |
| :--- | :--- |
| [`skills/latex-compiler`](skills/latex-compiler/SKILL.md) | Biên dịch (`pdflatex`/`xelatex`/`latexmk`), chuyển đổi, lint (`chktex`), so sánh (`latexdiff`) và soạn bài báo, luận văn, slide Beamer, CV bằng LaTeX |
| [`skills/exam-lecture-authoring`](skills/exam-lecture-authoring/SKILL.md) | Soạn đề cương ôn thi, bài giảng và bộ bài tập chuẩn LaTeX/PDF (mẫu HCMUT), Markdown hoặc Word từ syllabus và slide |
| [`skills/paper-storyboard`](skills/paper-storyboard/SKILL.md) | Quy trình 8 giai đoạn viết bài báo học thuật: đánh giá ý tưởng, Figure-First storyboarding, soạn thảo, biên tập Stage 6 và rebuttal |
| [`skills/scientific-figure-making`](skills/scientific-figure-making/SKILL.md) | Vẽ hình khoa học chuẩn tạp chí Q1 bằng Python (`matplotlib`/`scienceplots`), R (`ggplot2`), OriginPro (`.opju`) và phổ XPS/XRD |
| [`skills/ocr-vision-v2`](skills/ocr-vision-v2/SKILL.md) | Chuyển PDF scan, bài báo STEM và sách tiếng Việt sang Markdown (công thức KaTeX, tự cắt ảnh hình vẽ, kiểm tra checksum) |

### C. Nhóm Văn phong & Tư duy cốt lõi
| Skill | Chức năng chính |
| :--- | :--- |
| [`skills/prose`](skills/prose/SKILL.md) | Viết và biên tập tiếng Anh / tiếng Việt tự nhiên (chat, bài luận, báo cáo, bài báo học thuật Stage 6), chống AI slop kèm `scripts/prose_verify.py` |
| [`skills/first-principles`](skills/first-principles/SKILL.md) | Giải thích bản chất từ nguyên lý gốc (*vì sao*), cấu trúc vấn đề baseline–limit và phản biện trực giác |

---

## 2. Yêu cầu cài đặt (Tool & Thư viện cần tải)

### A. Python (bắt buộc)
- **Python 3.10+** (khuyến nghị quản lý bằng [`uv`](https://docs.astral.sh/uv/) hoặc `venv`).
- Cài toàn bộ thư viện Python cho cả 10 skill bằng 1 lệnh:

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
| `latex-compiler` | `Pillow`, `jinja2`, `matplotlib`, `numpy`, `pandas`, `pypdf` | **TeX Live** *(hoặc MiKTeX)* gồm `pdflatex`, `xelatex`, `latexmk`, `chktex`, `latexdiff`; **Pandoc** |
| `exam-lecture-authoring` | `Pillow` | **TeX Live / MiKTeX** (`xelatex` / `pdflatex`) |
| `paper-storyboard` | `numpy` | Phối hợp với `latex-compiler` & `prose` |
| `scientific-figure-making` | `matplotlib`, `numpy`, `pandas`, `scipy`, `scienceplots` | Tùy chọn **R + `ggplot2`** *(nếu dùng nhánh R)* |
| `ocr-vision-v2` | `pymupdf`, `Pillow` | Không cần *(tùy chọn key API Datalab Chandra lưu cục bộ tại `.secrets/datalab_keys.json`)* |
| `prose` | **Không cần thư viện ngoài** (Python standard library) | Không cần |
| `first-principles` | **Không cần thư viện ngoài** | Không cần |

---

### B. Công cụ hệ thống (System CLI Tools)

1. **TeX Live / MiKTeX** *(bắt buộc cho `latex-compiler` và `exam-lecture-authoring`)*
   - **Windows (winget):** `winget install --id MiKTeX.MiKTeX -e` *(hoặc cài TeX Live từ [tug.org/texlive](https://tug.org/texlive/) — hỗ trợ tốt nhất `latexmk`, `chktex`, `latexdiff` và tiếng Việt `xelatex`)*
   - **macOS (Homebrew):** `brew install --cask mactex-no-gui` *(hoặc `basictex`)*
   - **Ubuntu/Debian:** `sudo apt install texlive-full latexmk chktex latexdiff`

2. **Pandoc** *(bắt buộc cho `office-word`, `office-powerpoint` và chuyển đổi LaTeX ↔ Word/Markdown)*
   - **Windows (winget):** `winget install --id JohnMacFarlane.Pandoc -e`
   - **macOS (Homebrew):** `brew install pandoc`
   - **Ubuntu/Debian:** `sudo apt install pandoc`

3. **LibreOffice** *(dùng để render `.docx` / `.pptx` sang PDF/PNG phục vụ bước Vision QA; trên Windows nếu đã cài Microsoft Office 365 thì script tự ưu tiên Word/PowerPoint COM)*
   - **Windows (winget):** `winget install --id TheDocumentFoundation.LibreOffice -e`
   - **macOS (Homebrew):** `brew install --cask libreoffice`
   - **Ubuntu/Debian:** `sudo apt install libreoffice`

4. **Tùy chọn nâng cao:**
   - **`officecli`**: chỉnh sửa trực tiếp OOXML/XML tinh vi trên `.pptx` / `.docx` / `.xlsx`.
   - **R + `ggplot2`**: chỉ cần nếu vẽ hình khoa học theo nhánh R trong `scientific-figure-making`.

5. **Kiểm tra nhanh môi trường sau khi cài:**
   ```bash
   python --version
   pandoc --version
   xelatex --version
   latexmk --version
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

- Thư mục ảnh preview render sẵn (`skills/office-powerpoint/templates/previews/`) được lược bỏ để giữ repo nhẹ (~65 MB); toàn bộ file `.pptx` template, mẫu LaTeX và script render vẫn có đầy đủ.
- Kiểm thử nhanh `prose_verify.py` trên bất kỳ file Markdown nào:
  ```bash
  python skills/prose/scripts/prose_verify.py lint your-draft.md
  python skills/prose/scripts/prose_verify.py telemetry your-draft.md
  ```
