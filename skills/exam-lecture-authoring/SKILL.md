---
name: exam-lecture-authoring
description: Author exam guides, lecture notes, and problem sets in HCMUT LaTeX/PDF, Markdown, or Word from syllabi, slides, exams.
---

# Exam & Lecture Authoring

Soạn tài liệu giảng bài, sách ôn thi và lời giải bài tập trên LaTeX, Markdown hoặc Word theo quy trình 5 bước có nghiệm thu rõ ràng.

## Nguyên tắc cốt lõi

- **Văn phong & cơ chế:** Dùng [`prose`](~/.gemini/config/skills/prose/SKILL.md) (Mode 2 soạn mới, Mode 3 biên tập; [quy tắc tiếng Việt](~/.gemini/config/skills/prose/references/vietnamese-rules.md)), tránh song ngữ thừa `Tiếng Việt (Tiếng Anh)`. Dùng [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md) khi dẫn xuất cơ chế gốc.
- **Template mặc định (HCMUT PDF):** Dùng [`hcmut-report.tex`](~/.gemini/config/skills/latex-compiler/assets/templates/hcmut/hcmut-report.tex) (copy `image/logobk.png`, `bg.png`; biên dịch 2 lượt `pdflatex` theo [`latex-compiler`](~/.gemini/config/skills/latex-compiler/SKILL.md)).
- **`/grill-me` trước khi soạn:** Khám phá kho file/Drive sẵn có rồi phỏng vấn từng câu qua `ask_question` (kèm `(Recommended)`) để chốt hình thức thi, độ dài, nguồn bài tập, mục đích xuất (màu màn hình vs. in trắng đen) và đề xuất trình bày trực quan (timeline, flow, cây quyết định, bảng dạng bài).
- **Môn Chính trị – Lịch sử:** Bổ sung **Flow 2 tầng** + **timeline TikZ so le trên–dưới** (`0` đè chữ) và trắc nghiệm nguyên bản (`\footnotesize` `9pt`, sạch spoiler, kiểm chứng 100% theo giáo trình).

## Quy trình 5 bước

### Step 0 — Cross-Chapter Knowledge Map & Length Mode
1. Nếu đầu vào là thư mục/Drive khóa học, chạy `scripts/intake_course_folder.py` phân loại 4 rổ nguồn.
2. Khóa chế độ độ dài: **Full Textbook Mode** (`10–20` trang/chương) hoặc **Compact Exam Digest Mode** (`3–4` trang / `1.200–1.700` từ/chương).
3. Nguồn `> 50` trang hoặc nhiều `.pptx`/`.md`: tiền xử lý bằng [`local-book-retrieval`](~/.gemini/config/skills/local-book-retrieval/SKILL.md) (`0` LLM token).
4. Dựng `chapter_map.md`/`chapter_map.json` khóa chương sở hữu công thức, bảng ký hiệu chuẩn và `\ref{...}` (không hardcode số chương).

### Step 1 — Figure-First Mechanism Triage
Chạy [`scripts/pre_triage_figures.py`](scripts/pre_triage_figures.py) (không tự loại dải `[WIDE]`/`tall` chỉ theo tỷ lệ khung; ghép mảnh `--stitch` nếu bị chẻ đôi). Ảnh gốc và bảng cắt từ slide là **nguồn chuẩn tối cao**. Xuất `figure_notes` 4 trường (`nhãn`, `dữ liệu`, `cơ chế`, `GIỮ/BỎ`) cho 100% ứng viên; mọi hình `GIỮ` phải được gọi tên và giải thích trực tiếp trong bài.

### Step 2 — Mạch lý thuyết 5 nhịp
Triển khai mọi mục lý thuyết và hộp cơ chế theo chuỗi **`Problem -> Cause -> Mechanism -> Formula -> Transition`**: mở bằng vấn đề thực tế, định nghĩa đủ biến/đơn vị/hệ số quy đổi (`10^{-3}`, `24`, `3,600`), phủ 100% bảng so sánh và danh sách đóng từ slide gốc, cấm tiêu đề cảm tính và dịch sát chữ.

### Step 3 — Mạch bài tập sạch spoiler & khớp đại số
Phân loại theo đầu vào/ẩn số/chiều tính toán; dùng đánh số tiếng Việt tự nhiên (`Bài 1.1`, `BTVN 2.1`) và dải `\slidestrip` hoặc bảng đề 2 cột sạch spoiler. Viết đúng trình tự **`Công thức chữ -> Thế số -> Đáp số`** (0 nhãn dàn ý lặp như `Mục đích:`, cấm `\solflow`), khớp đại số trung gian, gắn nhãn tường minh mọi giả thiết tự chọn khi thiếu ảnh lời giải, và ưu tiên đề thật (cấm tự chế MCQ khi đã có ảnh đề/ngân hàng cũ).

### Step 4 — Dual Independent QA & Kiểm toán Đa tầng
Áp dụng **Pilot-Before-Rollout** (`2–5` bài mẫu -> khóa `STYLE_SPEC.md`, giới hạn cứng `<= 3` bài/Writer ghi vào `shards/s_*.tex`), **Exemplar Gate**, và **QA 2 tầng** (Verifier/chương + Whole-Book Sweeper, cùng Reviewer A Prose/Theory/TikZ & Reviewer B Exercises/Python/Boundary). Chạy bắt buộc [`scripts/audit_manuscript.py`](scripts/audit_manuscript.py) và `prose_verify.py` (0 lỗi), xác minh diff sửa thực tế cho mọi `P0`/`P1`. Giao xong gợi ý luyện tập với [`socratic-tutor`](~/.gemini/config/skills/socratic-tutor/SKILL.md).

## Tra cứu theo bước (Chỉ đọc tệp cần cho bước hiện tại)

| Khi cần... | Đọc tệp tham chiếu |
| --- | --- |
| Nhận Drive/thư mục tài liệu thô & đóng gói bộ ôn thi PDF/LaTeX HCMUT | [`references/hcmut-exam-pack-workflow.md`](references/hcmut-exam-pack-workflow.md) |
| Nguyên tắc nền đầy đủ, cấu hình `hcmut-report.tex`, đặc thù Chính trị–Lịch sử & chi tiết Step 0–2 | [`references/authoring-protocols.md`](references/authoring-protocols.md) |
| Quy cách bài tập Step 3, Pilot/Shard (`<= 3` bài/Writer) & checklist Dual QA Step 4 | [`references/exercises-and-qa-protocols.md`](references/exercises-and-qa-protocols.md) |
| Lỗi thực chiến & ví dụ Before/After khi soạn/soát Step 2–4 | [`references/failure-modes-and-examples.md`](references/failure-modes-and-examples.md) |
