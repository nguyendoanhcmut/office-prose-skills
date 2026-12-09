# Failure Modes & Worked `Before / After` Examples (Pilot Chương 6)

Tài liệu này tổng hợp 7 ca lỗi mạch trình bày (flow) và cấu trúc bài tập thực tế rút ra từ bản thảo Pilot Chương 6 (`ch06` v1/v2) kèm mẫu sửa `Before / After`. Các ví dụ dùng ngữ cảnh môn Kỹ thuật Xử lý Nước thải để minh họa cụ thể, nhưng quy tắc sửa áp dụng chung cho mọi môn học và mọi định dạng (LaTeX, Markdown, Word).

---

## Bảng định tuyến nhanh lỗi -> Bước kiểm soát

| Ca lỗi | Triệu chứng nhận diện | Bước gốc | Reviewer phụ trách |
| --- | --- | --- | --- |
| (a) Mở khái niệm kỹ thuật không đặt vấn đề | Nhảy thẳng vào định nghĩa/điều kiện đo chuẩn (như SOTR) | Step 2 | Reviewer A |
| (b) Thả hệ công thức không nối chương trước | Đổ khối phương trình (CMAS) mà không nối về chương động học gốc | Step 0, Step 2 | Reviewer A |
| (c) Hộp cơ chế nhảy thẳng câu hỏi + nhãn *"Cảnh báo..."* | `mechbox` đặt câu hỏi lơ lửng không có dẫn nhập; `trapbox` giật tít *"Cảnh báo..."* | Step 2 | Reviewer A |
| (d) Bước tiền xử lý vô mục đích & đứt cầu nối lý thuyết cũ | Đổ công thức phân đoạn đầu vào không giải thích *để làm gì*; lặp hoặc bỏ lửng bể lắng thứ cấp | Step 0, Step 2 | Reviewer A |
| (e) Đứt cầu nối phương án thay thế & bỏ lửng hình/bảng tra | Nhảy sang MBR không xuất phát từ nút thắt CMAS; chèn hình bảng $C_s^*$ không chỉ cách tra, hoặc ghi $R X_m = (1+R) X_A$ không dẫn từ sơ đồ | Step 1, Step 2 | Reviewer A |
| (f) Đóng khung bài tập theo tên công nghệ thay vì chiều giải | Bảng hướng dẫn gán cứng 1 công thức khởi đầu cho mọi bài CMAS nitrat hóa, gãy khi đề cho sẵn $\text{SRT}, \text{HRT}$ | Step 3 | Reviewer B |
| (g) Lặp nhãn bài tập kiểu template & bước giải thiếu mục đích | Lặp `\solflow` (*Mạch bấm máy / Tại sao đi thứ tự này*) ở mọi bài; bảng đề rườm rà; bước giải không nêu đầu ra cho bước sau | Step 3 | Reviewer B |

---

## (a) Mở khái niệm kỹ thuật mới (6.1.2 — SOTR)

**Lỗi gốc:** Mở mục bằng câu mô tả cách nhà sản xuất đo $\text{SOTR}$ trong nước sạch, khiến người học không hiểu vì sao phải cần đại lượng $\text{SOTR}$ trước khi chọn máy thổi khí.

**Before:**
> Nhà sản xuất đo thông số *tốc độ truyền oxy tiêu chuẩn* ($\text{SOTR}$, $\text{kg O}_2/\text{h}$) trong nước sạch ở $20^\circ\text{C}$, $1\text{ atm}$ và $\text{DO} = 0\text{ mg/L}$. Ngoài hiện trường, nước thải chứa chất hoạt động bề mặt, muối hòa tan, đĩa khí bám bẩn, nhiệt độ $t$, cao trình $z$ và nồng độ $\text{DO}$ duy trì $C > 0$ đều làm giảm tốc độ truyền oxy thực tế ($\text{OTR}_f$), nên phải quy đổi ngược về $\text{SOTR}$ trước khi chọn máy thổi khí.

**After (`Problem -> Cause -> Mechanism -> Formula`):**
> **Bài toán thực tế:** Từ tính toán sinh học, kỹ sư biết nhu cầu oxy thực tế cần cấp vào bể nước thải ($\text{OTR}_f$, $\text{kg O}_2/\text{h}$), nhưng không thể đem thẳng con số này đi tra catalogue chọn máy thổi khí. Lý do là mỗi trạm có nhiệt độ $t$, cao trình $z$, độ mặn, chất hoạt động bề mặt và mức $\text{DO}$ vận hành $C > 0$ khác nhau, tất cả đều làm giảm tốc độ hòa tan oxy so với thử nghiệm trong phòng thí nghiệm. Để so sánh và định cỡ thiết bị trên cùng một mặt bằng, ngành xử lý nước quy ước một chuẩn thử nghiệm duy nhất là *tốc độ truyền oxy tiêu chuẩn* ($\text{SOTR}$, $\text{kg O}_2/\text{h}$): lượng oxy thiết bị hòa tan được vào nước sạch ở $20^\circ\text{C}$, $1\text{ atm}$ và $\text{DO} = 0\text{ mg/L}$. Khi thiết kế, ta quy đổi ngược từ $\text{OTR}_f$ ngoài hiện trường về $\text{SOTR}$ theo phương trình bên dưới để tính lưu lượng khí $Q_{\text{air}}$.

---

## (b) Nối mạch chương trước khi đưa hộp công thức (6.2.1 — Hệ phương trình CMAS)

**Lỗi gốc:** Thả nguyên khối 10 phương trình CMAS (`r_su`, `S`, `X`, `P_{X,bio}`, `R_o`) mà không nhắc lại mối liên hệ với Chương 5 (nơi đã chứng minh động học Monod và cân bằng khối lượng bùn), đồng thời dùng tiêu đề hộp lưu ý mang sắc thái hô hào (*"Cảnh báo..."*).

**Before:**
> Bể bùn hoạt tính khuấy trộn hoàn toàn (CMAS) giữ nồng độ cơ chất và sinh khối đồng nhất khắp thể tích bể. Biến điều khiển trung tâm là *thời gian lưu bùn* ($\text{SRT}$, ngày), tức thời gian lưu trung bình của vi sinh vật trong hệ thống.
>
> `[formulabox: Hệ phương trình thiết kế bể CMAS]`
> `[trapbox: Cảnh báo về đồng nhất đơn vị g/d và kg/d]`

**After (Nối mạch Step 0 + tiêu đề hộp trực diện):**
> Ở Chương 5, ta đã thiết lập động học sinh trưởng Monod và phương trình cân bằng cơ chất và sinh khối cho bể khuấy trộn hoàn toàn có tuần hoàn bùn, từ đó chứng minh nồng độ cơ chất đầu ra $S$ chỉ phụ thuộc vào *thời gian lưu bùn* ($\text{SRT}$). Chương 6 giữ nguyên khung cân bằng đó và mở rộng sang bài toán thiết kế hoàn chỉnh bằng cách bổ sung ba thành phần thực tế: xác tế bào trơ sinh ra từ phân hủy nội bào ($f_d b_H$), quần thể tự dưỡng nitrat hóa ($\text{AOB}$) khi cần khử amoni, và các chất rắn không phân hủy sinh học ($\text{nbVSS}, \text{iTSS}$) đi cùng nước thải đầu vào.
>
> `[formulabox: Hệ phương trình thiết kế bể CMAS (kế thừa Chương 5, mở rộng cho nitrat hóa và cặn trơ)]`
> `[notebox: Đồng nhất đơn vị g/d và kg/d trong hệ phương trình CMAS]`

---

## (c) Đặt vấn đề trước hộp cơ chế (6.2.1 — SRT dài & Bảo toàn COD trong $R_o$)

**Lỗi gốc:** Đặt một `mechbox` với tiêu đề câu hỏi trực tiếp (*"Vì sao nitrat hóa buộc dùng SRT dài, tăng gấp 3 lần thể tích bể và tăng oxy khử COD?"*) ngay sau bảng hệ số động học mà đoạn văn phía trên chưa hề giới thiệu sự tồn tại của nghịch lý hay con số chênh lệch này.

**Before:**
> `[Bảng hệ số động học tiêu chuẩn ở 20°C]`
>
> `[mechbox: Vì sao nitrat hóa buộc dùng SRT dài, tăng gấp 3 lần thể tích bể và tăng oxy khử COD?]`
> 1. Chênh lệch sinh trưởng và tác động kép ở $12^\circ\text{C}$...
> 2. Bảo toàn COD trong $R_o$...

**After (Đặt tình huống trước rồi mới mở hộp giải thích cơ chế):**
> `[Bảng hệ số động học tiêu chuẩn ở 20°C]`
>
> Khi nâng cấp một bể CMAS từ chỉ khử $\text{BOD}$ sang kết hợp nitrat hóa trên cùng lưu lượng nước thải, kết quả thiết kế cho thấy hai thay đổi lớn: thể tích bể tăng xấp xỉ $3$ lần (từ $4{,}446$ lên $13{,}418\text{ m}^3$) và ngay cả lượng oxy dành riêng cho khử $\text{COD}$ cũng tăng lên (từ $2{,}671$ lên $3{,}586\text{ kg O}_2/\text{d}$) dù tải $\text{COD}$ đầu vào không đổi. Hai hệ quả này xuất phát trực tiếp từ chênh lệch tốc độ sinh trưởng giữa hai nhóm vi khuẩn và định luật bảo toàn $\text{COD}$:
>
> `[mechbox: Cơ chế tăng thể tích bể và tăng nhu cầu oxy khử COD khi kéo dài SRT]`
> 1. **Giới hạn rửa trôi vi khuẩn AOB ở nhiệt độ thấp:** ...
> 2. **Phân chia dòng COD giữa hô hấp và xả bùn dư:** ...

---

## (d) Giải thích mục đích bước tiền xử lý & nối về chương cũ (6.2.2 — Phân đoạn nước thải & Bể lắng thứ cấp)

**Lỗi gốc:** (1) Đổ 4 công thức phân đoạn (`S_0`, `bpCOD/pCOD`, `nbVSS`, `iTSS`) sau đúng 1 dòng nhãn mà không giải thích vì sao phải tách các thành phần này; (2) viết phần bể lắng thứ cấp như kiến thức hoàn toàn mới, đứt liên kết với Chương 3.3 (cơ sở lắng và tải trọng bề mặt $\text{OFR}$).

**Before:**
> Phân đoạn sinh hóa nước thải đầu vào (Slide 16):
> $$S_0 = \text{bCOD} = 1.6\,\text{BOD}_0, \qquad \frac{\text{bpCOD}}{\text{pCOD}} = \frac{1.6(\text{BOD}_0 - \text{sBOD}_0)}{\text{COD}_0 - \text{sCOD}_0}, \qquad \text{nbVSS} = \left(1 - \frac{\text{bpCOD}}{\text{pCOD}}\right)\text{VSS}_0, \qquad \text{iTSS} = \text{TSS}_0 - \text{VSS}_0.$$
> ...
> 2. **Bể lắng thứ cấp và tuần hoàn bùn $R$:** Chọn tải trọng bề mặt $\text{OFR}$ (thường $24\text{ m}^3/(\text{m}^2\cdot\text{d})$) tính diện tích $A = Q/\text{OFR}$, rồi kiểm tra $\text{SLR} = (1+R)QX/(10^3 A)$...

**After (Nêu mục đích tiền xử lý + nối rõ Chương 3.3):**
> **Vì sao phải phân đoạn nước thải trước khi thay vào phương trình động học?** Các phép đo phòng thí nghiệm chỉ trả về chỉ tiêu tổng ($\text{BOD}_0, \text{COD}_0, \text{TSS}_0, \text{VSS}_0$), nhưng vi sinh vật hiếu khí chỉ chuyển hóa được phần hữu cơ phân hủy sinh học ($S_0 = \text{bCOD}$). Phần hữu cơ trơ ($\text{nbVSS}$) và cặn vô cơ ($\text{iTSS}$) không sinh thêm tế bào mới mà tích lũy trực tiếp trong bể, làm tăng tổng khối lượng bùn khô $P_{X,\text{TSS}}$ và kéo tăng thể tích bể. Vì vậy, bước đầu tiên trước mọi phép tính CMAS/SBR là tách các chỉ tiêu tổng thành ba dòng $S_0$, $\text{nbVSS}$ và $\text{iTSS}$:
> *(4 công thức phân đoạn)*
>
> 2. **Bể lắng thứ cấp và tuần hoàn bùn $R$ (nối tiếp Chương 3.3):** Tương tự nguyên lý lắng trọng lực ở Chương 3.3, diện tích bề mặt bể lắng xác định từ tải trọng thủy lực $A = Q/\text{OFR}$ (lấy $\text{OFR} \approx 24\text{ m}^3/(\text{m}^2\cdot\text{d})$). Tuy nhiên, khác với bể lắng sơ cấp chỉ chịu lưu lượng nước vào $Q$, bể lắng thứ cấp còn tiếp nhận thêm dòng bùn đặc tuần hoàn $Q_R = R Q$ từ đáy bể về bể sục khí. Do đó, sau khi chọn $A$ theo $\text{OFR}$, kỹ sư bắt buộc kiểm tra thêm **tải trọng thông lượng chất rắn** $\text{SLR} = (1+R)QX/(10^3 A)$ nằm trong dải $4\text{--}6\text{ kg}/(\text{m}^2\cdot\text{h})$ để tránh quá tải lớp bùn nén.

---

## (e) Cầu nối sang công nghệ thay thế, dẫn xuất từ sơ đồ & hướng dẫn đọc bảng/đồ thị (6.1.2 & 6.3)

**Lỗi gốc:** (1) Sang mục MBR bằng câu định nghĩa khô khan không nối từ nút thắt $\text{MLSS}$ của bể lắng thứ cấp trong CMAS; (2) đặt thẳng $R X_m = (1+R) X_A$ vào `formulabox` mà không dẫn xuất từ các dòng chảy trên sơ đồ cân bằng `fig_19_p10.jpeg`; (3) chèn hình bảng tra $C_s^*$ (`fig_12_p6.jpeg`) nhưng không gọi tên trong văn bản hay giải thích cách tra và xu hướng vật lý.

**Before:**
> Bể MBR (Membrane Bioreactor) thay hoàn toàn bể lắng thứ cấp bằng các mô-đun màng vi lọc hoặc siêu lọc đặt ngập. Nước sạch (permeate) được hút qua màng nên giữ lại toàn bộ cặn ($X_e \approx 0$).
> *(Hình sơ đồ công nghệ và cân bằng sinh khối MBR)*
>
> `[formulabox]` Với tỷ số tuần hoàn nội từ ngăn màng về ngăn hiếu khí $R = Q_R / Q$:
> $$R X_m = (1 + R) X_A \implies X_A = \frac{R}{1+R} X_m.$$

**After (Cầu nối từ nút thắt CMAS + dẫn xuất trực tiếp từ hình vẽ Step 1 + chỉ dẫn đọc bảng tra):**
> **Từ nút thắt của CMAS đến giải pháp MBR:** Ở Mục 6.2, việc kéo dài $\text{SRT}$ cho nitrat hóa buộc tăng thể tích bể CMAS gấp $3$ lần vì bể lắng thứ cấp khống chế nồng độ bùn hoạt tính ở mức $\text{MLSS} \le 4{,}000\text{ g/m}^3$ (vượt ngưỡng này sẽ làm $\text{SLR}$ vượt $6\text{ kg}/(\text{m}^2\cdot\text{h})$ và trôi bùn). Để gỡ bỏ trần nồng độ bùn mà không làm mất cặn đầu ra, hệ thống **bể phản ứng sinh học màng (MBR)** thay bể lắng trọng lực bằng các mô-đun màng vi lọc ($0.1\text{--}10\text{ }\mu\text{m}$) hoặc siêu lọc ($0.01\text{--}0.1\text{ }\mu\text{m}$) đặt ngập, chặn hoàn toàn bùn theo kích thước lỗ màng ($X_e \approx 0$) và cho phép vận hành ở nồng độ $X_m = 8{,}000\text{--}12{,}000\text{ g/m}^3$.
> *(Hình sơ đồ nguyên lý và sơ đồ cân bằng khối lượng quanh ngăn màng)*
>
> **Dẫn xuất quan hệ nồng độ $X_A$ và $X_m$ từ sơ đồ cân bằng (Hình phải):** Xét thể tích kiểm soát bao quanh ngăn màng ở trạng thái ổn định (bỏ qua lượng xả bùn $Q_w \ll Q$ và lấy $X_e = 0$):
> - Dòng hỗn hợp đi từ ngăn hiếu khí vào ngăn màng có lưu lượng $(Q + Q_R)$ và nồng độ $X_A$.
> - Nước thấm qua màng thoát ra với lưu lượng $Q$ không mang bùn ($X_e = 0$), nên toàn bộ lượng bùn đi ra khỏi ngăn màng dồn về dòng tuần hoàn nội có lưu lượng $Q_R$ và nồng độ đặc hơn $X_m$.
> - Cân bằng khối lượng chất rắn vào = ra cho $(Q + Q_R) X_A = Q_R X_m$. Chia hai vế cho $Q$ và đặt tỷ số tuần hoàn nội $R = Q_R / Q$, ta thu được:
> $$(1 + R) X_A = R X_m \implies X_A = \frac{R}{1 + R}\,X_m.$$
>
> *(Đối với hình bảng tra/đồ thị như Bảng $C_s^*$:)* Khi tính $\tau = C_{st}^* / C_{s20}^*$, tra Hình bảng $C_s^*$ bằng cách gióng hàng ngang theo nhiệt độ nước ($0\text{--}40^\circ\text{C}$) và cột dọc theo cao trình ($0\text{--}1{,}800\text{ m}$); giá trị $C_s^*$ giảm dần khi nhiệt độ tăng (độ tan khí giảm theo định luật Henry) và khi lên cao (áp suất khí quyển giảm).

---

## (f) Phân nhóm bài tập theo ẩn số & chiều giải thay cho khung công nghệ cứng (6.6: Hướng dẫn giải bài)

**Lỗi gốc:** Bảng `examguidebox` đặt đầu mục bài tập gán cứng 1 công thức khởi đầu cho mỗi tên công nghệ (buộc mọi bài *CMAS khử BOD + Nitrat hóa* phải tính $\mu_{\text{AOB}}$ để tìm $\text{SRT}_{\text{des}}$ trước). Cách đóng khung này gãy ngay khi gặp bài toán cho sẵn $\text{SRT}, \text{HRT}$ (`proj_ch06_hw02`) và muốn tìm ngược $P_{X,\text{bio}}, R_o, \text{MLVSS}$.

**Before:**
> | Dạng bài & Điểm khởi đầu | ... |
> | --- | --- |
> | **CMAS khử BOD + Nitrat hóa:** Bắt buộc tính $\mu_{\text{AOB}}$ trước để tìm $\text{SRT}_{\text{des}} = \text{SF}/\mu_{\text{AOB}}$. | ... |

**After (Phân nhánh theo dữ kiện cho sẵn và ẩn số cần tìm):**
> | Dạng điều kiện đầu vào | Chiều giải & Điểm khởi đầu | Lưu ý nhận diện biến thể |
> | --- | --- | --- |
> | **Thiết kế xuôi chưa cho $\text{SRT}$ (có $\text{TKN}_0, N_e, \text{SF}$)** | Giải $\mu_{\text{AOB}}$ để chốt $\text{SRT}_{\text{des}} = \text{SF}/\mu_{\text{AOB}}$, rồi tính $S$, lặp $P_{X,\text{bio}} \leftrightarrow \text{NO}_x$, tìm $V$ và cấp khí. | Áp dụng khi kích thước bể và $\text{SRT}$ đều là ẩn số (Bài 6.2). |
> | **Kiểm toán/phân tích khi cho sẵn $\text{SRT}, \text{HRT}, S$** | Bỏ qua bước $\mu_{\text{AOB}}$; tính thẳng $A, B$ và lặp $P_{X,\text{bio}} \leftrightarrow \text{NO}_x$, sau đó suy ra $R_o$ và $\text{MLVSS}$ từ $V = Q\cdot\text{HRT}$. | Gặp ở bài tập kiểm toán hoặc BTVN đã ấn định sẵn bể (BTVN 6.2). |

---

## (g) Bỏ hộp lặp `\solflow`, lồng mục đích vào từng bước giải & gọn bảng đề 2 cột (6.6: Bài tập)

**Lỗi gốc:** (1) Lặp cùng một hộp `\solflow{Mạch bấm máy: ...}{Tại sao đi thứ tự này: ...}` ở cả 6 bài tập gây cảm giác mẫu cứng; (2) tiêu đề cột bảng đề viết dài dòng (*"Đề hỏi & Lấy thêm gì?"*); (3) tiêu đề từng bước giải chỉ gọi tên đại lượng mà không cho biết bước đó phục vụ bước nào tiếp theo.

**Before:**
> **Đề bài `ch06_ex01`**
> | **Đề cho:** | **Đề hỏi & Lấy thêm gì?** |
> | --- | --- |
> | -- Dòng vào & bể: ... <br> -- Nước thải: ... <br> -- Đầu ra & cấp khí: ... | **Cần tìm:** ... <br> **Phải tra / giả sử thêm:** ... |
>
> **Lời giải chi tiết `ch06_ex01` (Bám sát Slide 18--25 Đợt 3)**
> `[solflow]` **Mạch bấm máy:** Phân đoạn $\to$ Chỉnh $\mu_m, b_H \to S \to P_X \to V \to R_o \to Q_{\text{air}}$. **Tại sao đi thứ tự này:** Muốn tính thể tích bể $V$ phải có $\text{Mass}_{\text{MLSS}}$, nên buộc tính $S$ và $P_X$ trước...
>
> **Bước 1 -- Phân đoạn cơ chất và chất rắn đầu vào:** ...
> **Bước 2 -- Hiệu chỉnh hệ số động học về $T = 12^\circ\text{C}$ và tính $S$ đầu ra:** ...
> **Bước 3 -- Tính sản lượng sinh khối và bùn dư hàng ngày:** ...

**After (Không `\solflow`, bảng 2 cột gọn, lồng mục đích ngay từng bước):**
> **Bài 6.1: Thiết kế xuôi bể CMAS chỉ khử BOD** *(Slide 16–25)*
>
> | Dữ kiện | Yêu cầu & Tra thêm |
> | --- | --- |
> | $Q = 22{,}700\text{ m}^3/\text{d}$, $T = 12^\circ\text{C}$, $\text{SRT} = 5\text{ d}$, $\text{MLSS} = 3{,}000\text{ g/m}^3$, $H = 4.9\text{ m}$, $D_f = 4.4\text{ m}$, $C = 2.0\text{ g/m}^3$, $z = 500\text{ m}$. Nước thải ($\text{g/m}^3$): $\text{BOD}_0 = 140$, $\text{sBOD}_0 = 70$, $\text{COD}_0 = 300$, $\text{sCOD}_0 = 132$, $\text{TSS}_0 = 70$, $\text{VSS}_0 = 60$, $\text{bCOD}/\text{BOD} = 1.6$. Cấp khí: $\alpha = 0.50$, $\beta = 0.95$, $F = 0.90$, $E = 35\%$. | **Cần tìm:** $S_0, \text{nbVSS}, S, P_X, V, \text{HRT}, \text{MLVSS}, F/M, L_{\text{org}}, R_o, \text{SOTR}, Q_{\text{air}}$. **Tra thêm:** Bảng hệ số động học (cột COD ở $20^\circ\text{C}$) và bảng $C_s^*$ tại $12^\circ\text{C}, 20^\circ\text{C}$. |
>
> **Bước 1. Tách cơ chất phân hủy ($S_0$) và cặn trơ ($\text{nbVSS}, \text{iTSS}$) để lấy đầu vào cho cân bằng sinh khối:** ...
>
> **Bước 2. Hiệu chỉnh hệ số động học về $12^\circ\text{C}$ để tính nồng độ cơ chất đầu ra $S$:** ...
>
> **Bước 3. Tính sản lượng bùn khô hàng ngày ($P_{X,\text{bio}}, P_{X,\text{TSS}}$) làm cơ sở xác định tổng khối lượng bùn trong bể:** ...
>
> **Bước 4. Quy từ tổng khối lượng bùn sang thể tích bể $V$, $\text{HRT}$ và kiểm tra tải trọng $F/M, L_{\text{org}}$:** ...
>
> **Bước 5. Cân bằng COD để tìm nhu cầu oxy thực $R_o$, quy đổi về $\text{SOTR}$ và định cỡ lưu lượng khí $Q_{\text{air}}$:** ...

---

## (h) Tránh dịch sát chữ thuật ngữ kỹ thuật Anh--Việt (Anti-Calque)

**Lỗi gốc:** Dịch từng chữ các ẩn dụ hoặc tính từ kỹ thuật tiếng Anh (*credit*, *blanket*, *front-return*, *bulk*, *counter-*, *weak*, *breakthrough*, *warm*, *processing*) khiến câu văn mang nghĩa tài chính, đời thường hoặc trái ngược cơ chế vật lý. Quy tắc bắt buộc là dịch theo bản chất quá trình, chú thích `(\textit{English term})` 1 lần ở lần đầu xuất hiện và giữ nguyên ký hiệu chuẩn ($\text{O}_{2,\text{credit}}$, $\text{SLR}$, $\text{TCA}$).

| Thuật ngữ gốc | Dịch sát chữ cần cấm (`Before`) | Tiếng Việt kỹ thuật tự nhiên (`After`) |
| --- | --- | --- |
| *oxygen credit* (`ch07`) | tín dụng oxy / tín dụng khử nitrat | **lượng oxy tiết kiệm** (*oxygen credit*, giữ $\text{O}_{2,\text{credit}}$) |
| *sludge blanket* (`ch08`) | tầng chăn bùn / vùng chăn bùn | **tầng/vùng bùn lơ lửng phân tán** |
| *front-return* (`ch03_1`) | trả rác phía trước | **nhánh hồi phía trước** (*front-return*) |
| *externally fed drum screen* (`ch03_1`) | lưới trống quay cấp nước ngoài | **lưới trống quay cấp nước từ mặt ngoài** |
| *bulk solution* / *counterion* (`ch04_1`) | dung dịch khối / ion đối kháng | **lòng dung dịch** / **ion đối dấu** |
| *nonionic polymer* / *hydrofoil* (`ch04_2`) | polymer không phân cực / cánh thủy lực | **polymer không ion** / **cánh biên dạng thủy động** |
| *turbidity breakthrough* (`ch03_5`) | điểm đột phá độ đục | **cặn xuyên lọc (vượt ngưỡng độ đục)** |
| *weak / high-strength wastewater* (`ch05_2`, `ch09`) | nước thải yếu / nước thải đậm đặc | **nước thải nồng độ hữu cơ thấp / cao** |
| *TCA cycle* / *mesophilic warm digestion* (`ch09`, `ch10`) | vòng TCA / phân hủy ấm | **chu trình TCA** / **phân hủy ưa ấm** |
| *processing state* / *solids flux area* (`ch10`) | trạng thái chế biến / diện tích thông lượng chất rắn | **trạng thái xử lý** / **diện tích xác định theo tải trọng chất rắn SLR** |
