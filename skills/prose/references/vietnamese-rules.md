# Quy tắc Văn phong, Nhịp điệu `UID` & Bảo toàn Mệnh đề Tiếng Việt

Tài liệu tham chiếu cho hội thoại, giải thích cơ chế (`Mode 1`), sáng tác đơn/đa tác tử (`Mode 2`) và biên tập hậu kỳ (`Mode 3`) bằng tiếng Việt.

## 1. Sáu nguyên tắc viết tiếng Việt tự nhiên ngay từ bản nháp (`Mode 1` & `Mode 2`)

1. **Khóa `ngôi xưng` ngay từ câu đầu tiên (`pronoun_lock`):**
   - Chọn một cặp ngôi xưng phù hợp với ngữ cảnh (`tôi - bạn` cho tiểu luận/hướng dẫn chuyên môn, `mình - bạn` cho trao đổi gần gũi, `chúng ta` cho bài dẫn dắt suy diễn chung, hoặc vô nhân xưng khách quan với chủ ngữ tác nhân cụ thể cho báo cáo kỹ thuật/học thuật) và giữ cố định xuyên suốt toàn bài.
   - Lỗi lộ vết ghép đa tác tử (`multi-agent seam`) nặng nhất trong tiếng Việt là Phần 1 xưng `tôi`, Phần 2 nhảy sang `chúng ta`, Phần 3 tự gọi là `người viết` hoặc đổi cách gọi `bạn` thành `độc giả`.
2. **Giữ hư từ giảm xóc cú pháp (`UID`) nhưng cấm lặp danh từ chính trong một mệnh đề:**
   - Khôi phục `mà`, `do`, `của`, `cho`, `khi`, `để` trước mệnh đề phụ để người đọc hiểu ngay ở lần đọc đầu (`Clark et al., arXiv:2610.29162`), nhưng dùng hai danh từ khác nhau ở hai vế:
     - *Sai (nén RLVR gây đọc vấp):* `Hàm kiểm tra rỗng kết quả bộ phân tích trả về.`
     - *Sai (lặp danh từ khi bung nén):* `Hàm kiểm tra giá trị rỗng đối với giá trị mà bộ phân tích trả về.`
     - *Đúng:* `Hàm kiểm tra rỗng cho kết quả mà bộ phân tích trả về.`
3. **Tách chuỗi 5+ âm tiết danh từ Hán-Việt / danh từ ghép liên tiếp:**
   - Dùng giới từ (`cho`, `của`, `giữa`, `trong`, `bằng`) hoặc động từ cụ thể để ngắt cụm danh từ dài:
     - *Sai:* `cơ chế đồng bộ trạng thái phiên người dùng từ xa định kỳ`
     - *Đúng:* `cơ chế đồng bộ trạng thái định kỳ cho các phiên làm việc từ xa của người dùng`
4. **Đặt động từ chính gần chủ ngữ và dùng động từ nghĩa đen cho vật vô tri:**
   - Giữ vị ngữ chính trong vòng `<= 18` âm tiết tính từ đầu chủ ngữ; đẩy mệnh đề điều kiện dài lên đầu câu (`Khi mật độ dòng vượt ngưỡng khuếch tán, liti kim loại bắt đầu bám lên cực âm.`).
   - Thay các lối dịch máy bạo lực, quảng cáo hoặc danh từ hóa hành chính (`nuốt mất ngoại lệ`, `cắn vào hiệu năng`, `chảy máu sang`, `sở hữu tốc độ`, `đóng vai trò là`, `thực hiện việc kiểm tra`, `tiến hành phân tích`) bằng động từ trực tiếp, tự nhiên (`bỏ qua ngoại lệ`, `làm giảm hiệu năng`, `lan sang`, `đạt tốc độ`, `là`, `kiểm tra`, `phân tích`).
5. **Nhịp câu co giãn tự nhiên (`CV_len >= 0.30`, hệ số quy đổi từ `0.72`):**
   - Một từ ghép tiếng Việt trung bình gồm `~1.38` âm tiết phân tách bằng khoảng trắng (`1,200` từ tiếng Anh tương đương `~1,650` âm tiết tiếng Việt theo hệ số `0.72`). Không áp trần `20–25` chữ của tài liệu vận hành tiếng Anh (`ASD-STE100`) lên văn xuôi tiếng Việt.
   - Xen kẽ câu ngắn chốt ý (`6–12` âm tiết: `Từ ngưỡng này, cực âm bắt đầu mạ liti.`) với câu giải thích nhân quả kèm điều kiện biên (`20–36` âm tiết nối bằng `vì ... nên ...`, `nhờ ... mà ...`, `thành ra`, `lúc đó`, `trừ khi`); liệt kê đúng số ý thực tế (1, 2 hoặc 4), không ép thành bộ ba đồng dạng.
6. **Dịch thuật ngữ kỹ thuật theo bản chất vật lý, cấm dịch sát chữ (Anti-Calque):**
   - Dịch ẩn dụ kỹ thuật tiếng Anh theo đúng cơ chế hoặc chức năng vật lý (mở ngoặc từ gốc tiếng Anh in nghiêng ở lần xuất hiện đầu và giữ nguyên ký hiệu công thức), tránh ghép từng chữ kiểu từ điển gây hiểu nhầm:
     - *oxygen credit* ($\text{O}_{2,\text{credit}}$) -> `lượng oxy tiết kiệm` (không viết *"tín dụng oxy"*).
     - *bulk solution / counterion* -> `lòng dung dịch / ion đối dấu` (không viết *"dung dịch khối / ion đối kháng"*).
     - *processing state* -> `trạng thái xử lý` (không viết *"trạng thái chế biến"*).
     - *conservative (assumption/value)* -> `mức an toàn hơn / thiên về an toàn` (không dịch sát chữ thành *"bảo thủ"*).
   - Ưu tiên diễn đạt tiếng Việt mềm mại, tự nhiên theo đúng nghĩa sử dụng thực tế thay vì ghép sát từng từ tiếng Anh.
   - Bảng thuật ngữ Anti-Calque chuyên sâu cho bài giảng & xử lý nước thải lưu tại [failure-modes-and-examples.md](../../exam-lecture-authoring/references/failure-modes-and-examples.md).
7. **Chuẩn số liệu, đơn vị, hóa trị & tránh ẩn dụ kịch tính trong văn bản kỹ thuật/học thuật:**
   - Dùng dấu phẩy thập phân tiếng Việt (`0,01 mg/L`, `6,5 - 8,5`), dấu chấm tách hàng nghìn cho số đếm hoặc tiền tệ (`15.000 đ`), một khoảng trắng trước đơn vị (`185 nm`, `0,001 EU/mL`, `15 TCU`) và không đặt khoảng trắng trước `%` (`99%`).
   - Giữ đúng chỉ số dưới và điện tích hóa trị (`CO₂`, `O₃`, `Na⁺`, `Ca²⁺`, không viết `Co2`, `Na²⁺`).
   - Loại bỏ ẩn dụ kịch tính hoặc quân sự (*"trái tim của hệ thống"*, *"hàng rào phòng vệ kép"*), tuyệt đối hóa thiếu căn cứ (*"tuyệt đối vô trùng"*), tiêu đề câu hỏi tu từ hoặc nhãn hai chấm kiểu dàn ý (*"QCVN ... nói gì?"*, *"Thực trạng: ..."*, *"Vấn đề: ..."*).
   - Không dùng mũi tên `→` trong văn xuôi; chỉ giữ `→` và `⇌` bên trong phương trình phản ứng hoặc sơ đồ cơ chế (`2R-Na + Ca²⁺ → R₂-Ca + 2Na⁺`).
   - Viết hoa đúng chính tả tiếng Việt: không bê kiểu Title Case tiếng Anh viết hoa từng âm tiết cho danh từ chung, tên ngành hay khái niệm (`công nghệ thông tin`, `trí tuệ nhân tạo`, không viết *Công Nghệ Thông Tin*); chỉ viết hoa chữ cái đầu câu/tiêu đề và danh từ riêng hợp thức.
   - Tránh khung đoạn văn rập khuôn kiểu LLM: không lặp lại nguyên văn câu đề ở câu mở đầu (vào thẳng khung cảnh hoặc sự kiện cụ thể), giữ thống nhất một danh xưng cho cùng một đối tượng thay vì xoay 3–4 từ đồng nghĩa, bỏ câu cầu nối tóm ý rỗng trước đoạn kết và tránh khuôn kết hành chính *"Để X..., các [tổ chức] cần A, B và C"*.

## 2. Danh mục từ thừa & cấu trúc dàn cảnh cần cắt ở `Mode 3 (polish)`

1. **Xóa sạch từ tô vẽ mức độ đứng cạnh con số hoặc cơ chế đã đo:**
   - Khi câu đã nêu con số (`tăng từ 28% lên 95%`, `giảm 38 ms`) hoặc cơ chế vật lý rõ ràng, xóa toàn bộ: `rõ rệt`, `rõ nét`, `đáng kể`, `vượt trội`, `then chốt`, `tiên quyết`, `mạnh mẽ`, `triệt để`, `nghiêm trọng`, `đáng chú ý`, `ấn tượng`, `hoàn toàn`, `cực kỳ`, `vô cùng`, `hết sức`, `toàn diện`, `chặt chẽ`, `sâu sắc`, `thiết yếu`, `ưu việt`, `đột phá`, `hơn hẳn`, `tăng vọt`, `vọt lên`, `thắng áp đảo`, `thắng tuyệt đối`, `đắt giá`, `mẫu mực`, `kim chỉ nam`, `bàn đạp`, `tiền đề`.
2. **Cắt cấu trúc dàn cảnh theo mẫu (`§1–§22`):**
   - **§1 (`Not X but Y`):** `không chỉ (đơn thuần) là X, mà còn là Y` / `không phải là X đơn thuần, mà là Y` -> phát biểu thẳng mệnh đề khẳng định, hoặc dùng nhượng bộ thật sự với hai động từ khác nhau (`Dù X giữ ổn định áp suất tĩnh, Y mới quyết định biên nhiệt độ.`).
   - **§2 (`One-line closers`):** `Đó mới chính là điều quan trọng`, `Bức tranh toàn cảnh đã rõ ràng` -> xóa câu kết lên gân đứng riêng.
   - **§3–§5 (`Wrappers & Openers`):** `Về bản chất`, `Xét cho cùng`, `bài học đắt giá về`, `Hãy cùng tìm hiểu...`, `Thành thật mà nói`, `Điều này không có nghĩa là`, `Trong bối cảnh ... hiện nay`, `tối ưu hóa tối đa` -> cắt trọn cụm rào đón, vào thẳng nhận định.
   - **§15 (`Shallow riders`):** `..., qua đó ...`, `..., góp phần ...`, `..., nhằm mục đích ...`, `..., mang lại trải nghiệm ...` -> tách câu độc lập hoặc nối trực tiếp bằng `để` / `vì vậy`, **bắt buộc giữ đủ cả hai nửa lý do chuyên môn** (`về hiệu suất nhiệt và độ bền kết cấu`).
   - **§18 (`Weak copulas`):** `đóng vai trò là`, `được thực hiện bằng cách` -> thay bằng `là` hoặc động từ chủ động.
   - **§22 (`Chatbot residue`):** `Chào bạn!`, `Hy vọng bài viết/bản tóm tắt này giúp ích cho bạn!` -> xóa hoàn toàn.

## 3. Các mỏ neo bắt buộc bảo toàn 100% khi chạy `prose_verify.py diff`

Khi biên tập văn bản tiếng Việt, cấm làm rơi hoặc tự ý đổi cấp độ của:
- **Số liệu, đơn vị & số lượng danh sách đóng:** Con số, phần trăm, đơn vị đo, và số mục đã tuyên bố (`"4 điều kiện"` phải giữ đủ 4 mục).
- **So sánh nhất & thứ hạng (`superlatives_ranks`):** `nhất`, `cao nhất`, `thấp nhất`, `nhanh nhất`, `đầu tiên`, `cuối cùng`, `duy nhất`, `xếp thứ / đứng thứ <k>` (cấm hạ cấp `nhanh nhất` thành `nhanh hơn` hoặc xóa `xếp thứ tư`).
- **Phạm vi, nhịp độ & tính bất thuận nghịch (`scope_cadence`):** `chỉ`, `duy nhất`, `mọi`, `tất cả`, `không bao giờ`, `luôn`, `đồng thời / cùng lúc`, `định kỳ`, `vĩnh viễn / không thể đảo ngược`, `ít nhất`, `tối đa`.
- **Mức độ chắc chắn khoa học (`hedges`):** `có thể`, `dường như`, `cho thấy`, `gợi ý`, `khoảng / xấp xỉ`, `cỡ`, `thường` (cấm tự ý nâng giả thuyết `có thể phản ánh` thành khẳng định tuyệt đối `chứng minh` hoặc `luôn gây ra`).
