# Quy trình Trọn gói Tài liệu Ôn thi Chuẩn HCMUT (Drive / Thư mục -> PDF LaTeX)

Tài liệu tham chiếu cho [`exam-lecture-authoring`](../SKILL.md) khi người dùng cung cấp **link Google Drive môn học**, **thư mục tài liệu học phần** hoặc yêu cầu **soạn bộ tài liệu ôn thi PDF/LaTeX chuẩn Bách Khoa (HCMUT)** cho bất kỳ môn học nào.

## 1. Tiếp nhận & Phân loại 4 rổ nguồn (Drive hoặc Local)

1. **Tải nguồn từ Google Drive (nếu có):** Dùng plugin `gdrive` liệt kê toàn bộ cây thư mục chia sẻ và tải về thư mục làm việc cục bộ của môn học (bỏ qua file tạm hoặc file trùng).
2. **Phân loại tự động bằng script:** Chạy:
   ```text
   python ~/.gemini/config/skills/exam-lecture-authoring/scripts/intake_course_folder.py "<course_dir>"
   ```
   Script tự gom toàn bộ tài liệu vào **4 rổ nguồn** và gắn cờ `[VISION]` cho ảnh chụp bảng/đề:
   - **Rổ 1 — Đề cương học phần (`syllabus` / DCMH):** Đọc đầu tiên để trích xuất chính xác **Tên Khoa**, **Mã học phần**, **Số tín chỉ**, **Hình thức thi** (tự luận / trắc nghiệm / tài liệu mở / đóng), **Thời lượng** và **Chuẩn đầu ra**.
   - **Rổ 2 — Slide & Giáo trình (`lectures`):** Khi có nhiều file `.pdf`/`.pptx`/`.docx` hoặc tổng `> 50` trang, chuẩn hóa sang `_normalized/*.md` và lập kho FTS5 tại `_index/` bằng `local-book-retrieval` để tra nguyên văn định nghĩa, số liệu, công thức.
   - **Rổ 3 — Bài tập cá nhân / Tình huống lớp (`exercises`):** Bóc đủ cả file `.docx`/`.pdf` lẫn ảnh `[VISION]` kèm theo.
   - **Rổ 4 — Đề thi cũ, Đáp án & Ghi chú thi (`past_exams_notes`):** Đọc toàn bộ ghi chú (`.txt`, ảnh chụp `[VISION]`) và đề thi năm trước để rút ra **cấu trúc đề**, **trọng tâm điểm số** (mảng nào chiếm nhiều điểm nhất) và **kiểm tra lọc file lạc môn** (nếu thư mục Drive chứa nhầm đề của môn khác, xác nhận loại khỏi phạm vi ôn thi).

## 2. Cấu trúc chuẩn của Bộ tài liệu Ôn thi HCMUT (`on_thi/<MA_MON>_HCMUT.tex`)

Khởi tạo từ mẫu `~/.gemini/config/skills/latex-compiler/assets/templates/hcmut/hcmut-report.tex` và sao chép thư mục `assets/templates/hcmut/image/` (`logobk.png`, `bg.png`) sang `on_thi/image/`.

**Bắt buộc ghi đè sạch placeholder & giữ bìa/header tối giản:**
- Thay `Khoa Môi trường & Tài nguyên` trong `\lhead` và trang bìa bằng **đúng tên Khoa** đọc từ DCMH (ví dụ `Khoa Cơ khí`, `Khoa Khoa học & Kỹ thuật Máy tính`).
- Giữ `\rhead` gọn **1 dòng** (chỉ ghi `Mã học phần -- Tên môn học` hoặc `Tên môn học`, đồng bộ cả `fancy` và `plain`); trang bìa chỉ ghi Tiêu đề gọn (bỏ chữ thừa như *Chi tiết*), Tên môn và bảng thông tin tối giản (bỏ phụ đề lặp và dòng mô tả quy chuẩn/công cụ nội bộ).

**Chế độ In Trắng Đen Gọn Trang (`B&W Print-Compact Preset`):** Khi người dùng in trắng đen hoặc cần nén số trang cho sách bài tập nhiều chương:
- Dùng `\documentclass[a4paper,9pt]{extreport}` (hoặc `extarticle`, kiểm tra `kpsewhich extreport.cls`), giãn lề rộng (`left/right=1.0cm, top=1.55cm, bottom=1.25cm`), thu gọn khoảng cách công thức (`\abovedisplayskip=3pt`, `\belowdisplayskip=3pt`).
- Chuyển toàn bộ bảng màu sang đơn sắc (`black`, viền `black!75`, thanh tiêu đề `black!8` chữ đen), bỏ khung dọc/nền màu ở `solbox` (chỉ để `\noindent\textbf{Giải.}`), và dùng ký hiệu hình học đơn sắc (`\bullet`, `\blacksquare`, `\blacktriangle`) thay cho màu phân loại.
- Dải ảnh đề gốc cắt từ slide PDF 2-up (auto-trim viền trắng, ghép ngang) hiển thị qua `\slidestrip` (`width=0.98\linewidth, height=0.17\textheight, keepaspectratio`), cấm nhúng ảnh chụp tay/máy chiếu; bài nhiều chương tách vào `shards/s_*.tex` (`<= 3` bài/writer) và ghép bằng `\input{}`.

**Bố cục 5 khối cố định:**
1. **Trang bìa HCMUT (`titlepage`):** Quốc hiệu/Trường/Khoa, logo `logobk.png`, nền viền `bg.png`, tiêu đề `TÀI LIỆU ÔN THI CUỐI KỲ`, tên môn + mã học phần, và bảng 4 dòng thông tin (*Mã học phần*, *Hình thức thi*, *Phạm vi bao phủ*, *Trọng tâm điểm số*).
2. **Mục lục tra nhanh (`\tableofcontents`):** 1 trang riêng, có chấm dẫn và liên kết bấm được (`\usepackage[unicode, hidelinks]{hyperref}`).
3. **Hộp mở đầu & Bảng ánh xạ nhanh (đầu trang 2):**
   - Một `notebox` nêu cấu trúc đề thi, thời lượng, quy chế tài liệu và cách dùng tài liệu trong phòng thi.
   - Một bảng ánh xạ 3 cột (`Nội dung đề cương / Câu ôn tập / Bài tập / Đề thi cũ` | `Vị trí (\ref{...})` | `Cơ chế cốt lõi cần vận dụng`).
4. **Thân bài theo mạch xuyên suốt (hoặc theo chương) + Mục Bài tập & Đề thi cũ:**
   - Lý thuyết viết văn xuôi mạch lạc theo `prose` + `vietnamese-rules.md`; dùng `notebox` (khung lý thuyết/quy trình cốt lõi), `tipbox` (ví dụ minh họa, mẫu điều khoản/email), `warnbox` (ràng buộc pháp lý, điều kiện biên, lỗi thường gặp).
   - Mọi **Bài tập vận dụng** và **Đề thi cũ năm trước** trình bày bằng **bảng đề 2 cột sạch spoiler (`Dữ kiện bài toán` | `Yêu cầu & Căn cứ`)**, theo sau là lời giải từng bước đã kiểm chứng số học bằng Python. Nếu có nguyên bộ đề thi cũ nhiều năm, gom thành một `\section{Giải đề thi cũ các năm trước}` độc lập hoặc gắn trực tiếp vào từng chuyên đề kèm cột ánh xạ ở đầu sách.
   - **Phần ngân hàng trắc nghiệm (nếu môn có thi trắc nghiệm):** Thu nhỏ cỡ chữ bằng `\footnotesize` (`9pt`, hoặc `\scriptsize` `8pt` khi ngân hàng `> 80` câu cần nén số tờ in), thu hẹp `\parskip=2pt` và `itemsep=1pt`, xếp phương án A/B/C/D gọn (dùng 2 cột hoặc xếp ngang khi lựa chọn ngắn) và dùng `ansbox` gọn (`enhanced`, bỏ `breakable`, `top=1.5pt, bottom=1.5pt`) để chèn được tối đa số câu trên mỗi mặt A4.
5. **Phụ lục công thức & Dạng bài tính toán trọng tâm:**
   - Dùng môi trường `amsmath` (`equation*`, `align*`), kèm mục `Trong đó:` ghi đủ ký hiệu, đơn vị đo và ví dụ số minh họa.

## 3. Quy chuẩn kỹ thuật `pdflatex` & Cổng nghiệm thu 4 lớp

- **Biên dịch:** Luôn chạy `pdflatex` 2 lượt (`compile_latex.py <doc.tex> --engine pdflatex --passes 2 --clean`).
- **Ký tự & Bảng an toàn cho `pdflatex`:**
  - Mọi ký hiệu toán học (`\pm`, `\times`, `\le`, `\ge`, `\approx`, `\rightarrow`, `\text{m}^3`) phải đặt trong chế độ toán `$ ... $`; trong `\section`/`\subsection` bắt buộc bọc `\texorpdfstring{...}{...}`.
  - Bảng ngắn ($\le 8$ hàng dữ liệu) dùng `\noindent{\small\setlength{\tabcolsep}{...}%\begin{tabular}...\end{tabular}}` để giữ nguyên khối không cắt lẻ dòng; chỉ dùng `longtable` cho bảng dài $> 8$ hàng và tô màu xen kẽ bằng `\rowcolor{rowalt}` tường minh (tránh `\rowcolors` trên `longtable`).
  - Dùng `\needspace{5\baselineskip}` trước `\section` để không bao giờ rớt tiêu đề lẻ cuối trang.
- **Cổng nghiệm thu 4 lớp (tất cả phải đạt 0 lỗi trước khi giao):**
  1. `compile_latex.py --engine pdflatex --passes 2 --clean` -> `errors=0`, `undef_refs=0`, `pdfstring=0`, `overfull>3pt=0`.
  2. `audit_manuscript.py <doc.tex>` -> `AUDIT PASS (0 finding(s))`.
  3. `prose_verify.py lint <doc.tex>` -> `"passed": true, "issue_count": 0` (không em-dash `—`, không mũi tên `→` trong văn xuôi, không nhãn cảm tính, không vượt trần ngoặc đơn).
  4. `validate_latex.py <doc.tex> --render-grid <doc.pdf>` -> mở xem trực quan ảnh lưới trang bìa, mục lục, bảng nhiều cột và phụ lục công thức để xác nhận không đè chữ hay tràn lề.
