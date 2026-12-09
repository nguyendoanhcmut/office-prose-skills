# Nguyên tắc nền & Quy trình chi tiết Step 0–2

## Nguyên tắc nền và liên kết skill

- **Văn phong và độ rõ khi đọc lần đầu:** Áp dụng [`prose`](~/.gemini/config/skills/prose/SKILL.md) (Mode 2 khi soạn mới, Mode 3 khi biên tập; kèm [quy tắc tiếng Việt](~/.gemini/config/skills/prose/references/vietnamese-rules.md)) để giữ mạch tự nhiên và sạch từ sáo AI. Tránh kiểu viết song ngữ thừa kiểu `Tiếng Việt (Tiếng Anh)` (AI slop): nếu thuật ngữ tiếng Anh đã phổ thông thì giữ thẳng tiếng Anh, bỏ cụm dịch tiếng Việt phía trước (ví dụ viết thẳng `Flow`, không viết `Mạch dòng chảy (Flow)`).
- **Giải thích cơ chế gốc:** Khi giải thích *vì sao* một quy luật, giới hạn vận hành hay phương trình hoạt động, chạy trục dẫn xuất nhân quả của [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md) trước khi viết thành đoạn văn.
- **Tách riêng nội dung khỏi định dạng xuất:** Quy trình áp dụng đồng nhất cho LaTeX, Markdown và Word; chỉ chọn cú pháp khung, bảng và công thức tương ứng ở bước trình bày.
- **Template LaTeX mặc định cho tài liệu ôn thi:** Khi xuất PDF tài liệu ôn thi hoặc đề cương học phần (mặc định trừ khi người dùng yêu cầu định dạng khác), luôn dùng **HCMUT Vietnamese Report Template** tại [`hcmut-report.tex`](~/.gemini/config/skills/latex-compiler/assets/templates/hcmut/hcmut-report.tex) (copy thư mục `assets/templates/hcmut/image/` gồm `logobk.png` và `bg.png`, biên dịch 2 lượt bằng `pdflatex` theo [`latex-compiler`](~/.gemini/config/skills/latex-compiler/SKILL.md), dùng `notebox`/`tipbox`/`warnbox`/`quizbox` cho hộp kiến thức và lưu ý trắc nghiệm; phần trắc nghiệm dài dùng `\footnotesize` (`9pt`) + `ansbox` gọn (`enhanced`, bỏ `breakable`)).
- **Luôn kích hoạt `/grill-me` & đề xuất trình bày trực quan trước khi soạn:** Trước khi bắt tay soạn mới tài liệu ôn thi hay bài giảng, luôn khám phá trước kho file/Drive sẵn có rồi phỏng vấn người dùng từng câu một qua `ask_question` (kèm phương án `(Recommended)`) để chốt hình thức thi, độ dài, nguồn bài tập, **mục đích xuất (màu đọc màn hình hay in trắng đen gọn trang)** và **chủ động đề xuất cách trình bày trực quan mới phù hợp đặc thù môn học** (ví dụ: thanh mốc thời gian, sơ đồ dòng chảy nhân quả, cây quyết định công thức, bảng phân loại dạng bài) giúp học nhanh và dễ nhớ hơn.
- **Đặc thù môn Chính trị – Lịch sử (LSĐCSVN, Tư tưởng HCM, Triết học, KTCT, CNXHKH):** Bổ sung **Flow 2 tầng** (1 trang Flow tổng thể toàn môn ngay sau Mục lục + 1 hộp `notebox[Flow]` đầu mỗi Phần) kèm **thanh mốc thời gian vector TikZ so le trên–dưới** (`deepblue`/`tealgreen`, kiểm tra trực quan 0 đè chữ) ở tổng thể và đầu từng chương/phần; cuối mỗi phần gom câu hỏi trắc nghiệm nguyên bản (không tự chế) cỡ `\footnotesize` (`9pt`), sạch spoiler kèm khung `quizbox` **Đáp án & Giải thích nhanh** đã kiểm chứng 100% theo giáo trình gốc.

## Step 0 — Cross-Chapter Knowledge Map & Length Mode

Khi nhận link Google Drive môn học, thư mục tài liệu thô (gồm đề cương, slide, bài tập, đề thi cũ) hoặc cần xuất bộ tài liệu ôn thi PDF/LaTeX chuẩn HCMUT -> đọc [hcmut-exam-pack-workflow.md](hcmut-exam-pack-workflow.md) và chạy `scripts/intake_course_folder.py` để phân loại 4 rổ nguồn trước khi lập bản đồ.

Trước khi soạn giáo trình nhiều chương hoặc một chương trong chuỗi môn học, khóa **chế độ độ dài**, lập chỉ mục nguồn nếu cần và dựng bản đồ liên kết kiến thức (`chapter_map.md` hoặc `chapter_map.json`):

1. **Chọn chế độ độ dài & khóa trần từ ngay trong brief:**
   - **Full Textbook Mode** *(mặc định cho giáo trình/bài tập kỹ thuật)*: `10–20` trang/chương, triển khai đầy đủ dẫn xuất và bài tập có lời giải.
   - **Compact Exam Digest Mode** *(ôn thi gọn từ slide/đề cương)*: khóa cứng **`3–4` trang/chương (`1.200–1.700` từ/chương)**. Viết **văn xuôi giảng mạch lạc** có cầu nối nhân quả giữa các đoạn (cấm gạch đầu dòng 1 dòng rời rạc, mở đoạn *"Về..."* lặp và chuỗi `;` dài); in đậm từ khóa mỏ neo, danh sách đóng và số liệu/mốc năm (`(Slide X)` ngoài `**...**`), gom khái niệm đối lập vào bảng so sánh; chỉ đặt **1 Bản đồ tổng quan** tròn chữ ở đầu Phần I (bỏ hộp mục tiêu `tipbox` lặp đầu chương, slide hành chính và tóm tắt lặp cuối chương).
2. **Tiền xử lý nguồn dài bằng `local-book-retrieval` (`0` LLM token):** Khi tài liệu nguồn `> 50` trang hoặc gồm nhiều file `.pptx`/`.md`, bóc text sang `.md` rồi chạy [`local-book-retrieval`](~/.gemini/config/skills/local-book-retrieval/SKILL.md) trước khi chia writer song song theo từng chương.
3. Liệt kê định luật, hệ phương trình và phép chứng minh từng chương **sở hữu** (dạy lần đầu), kèm mũi tên phụ thuộc giữa các chương.
4. Khóa **bảng ký hiệu, đơn vị và quy ước chuẩn** toàn khóa trong bản đồ; khi kế thừa công thức hoặc hằng số từ chương trước, mở đọc trực tiếp tệp chương gốc (không trích theo trí nhớ) và dùng `\ref{...}` thay vì giảng lặp lại (`scripts/audit_manuscript.py` tự chặn số chương cứng trong văn bản).
5. **Đối chiếu hậu-wave cho bản pilot:** Khi một chương hạ lưu được viết pilot trước các chương tiền điều kiện, chạy thêm một vòng kiểm tra giả thiết và thay toàn bộ tham chiếu cứng bằng `\ref{...}` ngay sau khi chương thượng lưu hoàn thành.

**Completion criterion:** Bản đồ liên kết chương kèm bảng ký hiệu chuẩn tồn tại; mọi công thức kế thừa đều trỏ đúng về chương sở hữu; không có phép chứng minh trùng sở hữu hoặc pilot đóng băng tham chiếu cứng.

## Step 1 — Figure-First Mechanism Triage

Trước khi viết đoạn văn đầu tiên, phân loại toàn bộ ảnh/hình nguồn bằng [`scripts/pre_triage_figures.py`](../scripts/pre_triage_figures.py) và đọc thị giác:

1. Chạy `pre_triage_figures.py` để tự lọc icon/logo nhỏ, gắn cờ `[WIDE]`, tạo contact sheet `2x3` hoặc `4x4` khi có nhiều ứng viên và chia lô `3–4` hình/worker; **tuyệt đối không tự loại dải ảnh ngang rộng hay cao hẹp chỉ theo tỷ lệ khung** nếu chưa kiểm tra mắt, vì thường chứa phương trình dẫn xuất hoặc hàng bảng bị cắt.
2. Giao từng lô cho reviewer thị giác đọc nguyên gốc; nếu ảnh bị cắt sát mép hoặc chẻ đôi, đối chiếu trang slide nguyên bản hoặc ghép mảnh (`--stitch`) trước khi kết luận.
3. Ảnh gốc và bảng cắt từ slide là **nguồn chuẩn tối cao** cho mọi ô bảng, số hàng, trích dẫn trang và dữ kiện đề, ưu tiên cao hơn mọi bản tóm tắt `.md` hay báo cáo trung gian.
4. Mỗi worker xuất `figure_notes` gồm 4 trường bắt buộc: (a) nhãn in trực tiếp trên ảnh tách biệt ngữ cảnh ngoài hình; (b) dữ liệu/quy luật đọc trực tiếp từ ảnh; (c) cơ chế hoặc phương trình suy trực tiếp; (d) quyết định `GIỮ`/`BỎ` kèm câu dẫn (chỉ `GIỮ` sơ đồ cấu trúc/bảng biểu thực sự giúp nhớ bài hoặc dẫn xuất; `BỎ` ảnh chân dung, thời sự, trang trí). Mọi hình `GIỮ` phải được gọi tên và giải thích trực tiếp trong đoạn văn lân cận.

**Completion criterion:** `figure_notes` phủ 100% ảnh ứng viên; 0 dải công thức/bảng hợp lệ bị rớt do lọc tỷ lệ thô; mọi hình `GIỮ` khớp nhãn gốc và được gọi giải thích trong bài.

## Step 2 — Mạch lý thuyết `Problem -> Cause -> Mechanism -> Formula -> Transition`

Triển khai mọi mục lý thuyết, khái niệm mới, bước tiền xử lý dữ liệu và hộp cơ chế theo chuỗi 5 nhịp:

1. **Problem:** Mở bằng bài toán, giới hạn hoặc chênh lệch thực tế trước khi nêu thuật ngữ hay công thức; cấm mở hộp cơ chế bằng câu hỏi *"Vì sao..."* lơ lửng khi đoạn văn trên chưa đặt tình huống dẫn tới nó.
2. **Cause:** Chỉ ra yếu tố vật lý, hóa học, sinh học hoặc ràng buộc thiết bị tạo ra vấn đề đó.
3. **Mechanism:** Giải thích bản chất vận hành từ [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md).
4. **Formula:** Dẫn xuất phương trình trực tiếp từ sơ đồ cân bằng (Step 1) hoặc nối nguồn về chương gốc (Step 0), định nghĩa đủ mọi ký hiệu trong `Trong đó:` kèm đơn vị và hệ số quy đổi (`10^{-3}`, `24`, `3,600`), dùng chuẩn số liệu/trích dẫn trực tiếp từ ảnh/slide gốc.
5. **Transition:** Khép mục bằng giới hạn hoặc hệ quả dẫn tự nhiên sang mục kế tiếp.

Phủ đủ 100% bảng so sánh, danh sách đóng và quy trình nhiều bước từ tài liệu nguồn; đặt tiêu đề hộp mô tả đúng đối tượng kỹ thuật thay cho nhãn cảm tính (nhãn cấm như *"Cảnh báo..."* do `audit_manuscript.py` kiểm soát cơ học), và dịch thuật ngữ theo bản chất vật lý kèm chú thích tiếng Anh ở lần đầu (tránh dịch sát chữ như *"tín dụng oxy"*, *"chăn bùn"* hay *"trả rác phía trước"*).

**Completion criterion:** Mọi mục và hộp cơ chế đều có mở đầu đặt vấn đề và cầu nối cuối mục; mọi công thức đủ biến/đơn vị/nguồn gốc; phủ 100% bảng và danh sách đóng từ slide gốc; 0 nhãn hô hào cảm tính.
