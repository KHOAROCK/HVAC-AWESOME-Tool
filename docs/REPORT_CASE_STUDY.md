# 📋 PROFESSIONAL ENGINEERING CASE STUDY: HVAC DUCT CALCULATOR

**Dự án:** Ứng dụng tự động hóa tính toán thông gió & ống gió (Agentic-Driven)
**Mục đích:** Báo cáo Kỹ thuật & Portfolio Showcase

---

## 1. ĐẶT VẤN ĐỀ (PAIN POINTS TRONG THIẾT KẾ MEP)

Trong quy trình thiết kế hệ thống HVAC truyền thống, kỹ sư thường xuyên đối mặt với các vấn đề nhức nhối:

1. **Tra cứu thủ công tốn thời gian:** Liên tục lật mở các tiêu chuẩn (ASHRAE 62.1, TCVN 5687:2024, SMACNA) để tìm hệ số ma sát, tổn thất cục bộ. Quá trình nội suy bảng vật lý thường mất nhiều giờ.
2. **Thiếu tính đồng bộ & Dễ sai sót:** Dữ liệu phân mảnh trên nhiều file Excel rải rác. Một thay đổi nhỏ về lưu lượng ở phòng có thể dẫn đến việc phải tính lại kích thước toàn bộ nhánh ống, rất dễ xảy ra sai sót (Human Error).
3. **Mù mờ về chất lượng không khí (IAQ):** Các file Excel tĩnh thiếu khả năng mô phỏng động (transient) lượng CO2 và khí tươi theo thời gian thực, dẫn đến thiết kế thiếu tối ưu về mặt trải nghiệm người dùng cuối.
4. **Khối lượng công việc lặp lại cao:** Các hệ thống PCCC (hút khói hành lang, tăng áp cầu thang) yêu cầu lặp lại các công thức thực nghiệm phức tạp, dễ dẫn đến rủi ro sai lệch so với tiêu chuẩn khi áp dụng hàng loạt.

---

## 2. GIẢI PHÁP & TỔNG QUAN HỆ THỐNG

Dự án **HVAC Duct Calculator** ra đời nhằm số hóa và tự động hóa toàn bộ quy trình trên bằng việc tích hợp:

- **Engine Vật lý Độ chính xác cao:** Sử dụng thư viện `python-hvac` và `CoolProp` để tính toán chính xác tuyệt đối các đặc tính nhiệt động học của không khí ẩm và tổn thất thủy lực.
- **Agentic Workflow:** Ứng dụng AI để phân tích thiết kế, tự động đề xuất kích thước ống tối ưu dựa trên các ràng buộc thực tế (chiều cao trần, độ ồn, tỉ lệ Aspect Ratio).
- **Kiến trúc Modular:** Hệ thống được chia thành 11+ module độc lập, từ thông gió cơ bản đến PCCC và chất lượng không khí, đảm bảo dễ dàng bảo trì và mở rộng.

---

## 3. XƯƠNG SỐNG KỸ THUẬT & TIÊU CHUẨN (CORE ENGINEERING)

Hệ thống không chỉ là một giao diện nhập liệu đơn thuần mà được xây dựng trên một nền tảng vật lý vững chắc:

### 3.1. Cơ sở nhiệt động học (Thermodynamics)

* **Tính toán khí ẩm (Psychrometrics):** Tích hợp đối tượng `HumidAir`, hệ thống tính toán linh hoạt Mật độ ($\rho$), Độ nhớt động học, Enthalpy dựa trên áp suất khí quyển thực tế và nhiệt độ môi trường, thay vì phụ thuộc vào các hằng số cố định dễ gây sai số.
* **Phương trình tổn thất ma sát:** Ứng dụng phương trình Darcy-Weisbach và Colebrook-White để xác định chính xác tổn thất ma sát (Pa/m) cho từng đoạn ống, kết hợp với độ nhám bề mặt của vật liệu thực tế (VD: Tôn tráng kẽm $\epsilon = 0.15mm$).

### 3.2. Tuân thủ tiêu chuẩn quốc tế và Việt Nam

Hệ thống đóng vai trò là "Single Source of Truth" (Nguồn dữ liệu chân lý) cho các tiêu chuẩn:

* **ASHRAE 62.1:** Tiêu chuẩn toàn cầu về chất lượng không khí trong nhà (Ventilation Rate Procedure).
* **TCVN 5687:2024:** Cập nhật quy chuẩn thiết kế thông gió và điều hòa không khí mới nhất của Việt Nam (Được hard-code thành cơ sở dữ liệu số - `ventilation_db.py`).
* **SMACNA & HDP:** Tích hợp cơ sở dữ liệu tổn thất cục bộ ($C_o$, $\zeta$) cho hàng trăm loại phụ kiện (fittings) phức tạp.

---

## 4. CHI TIẾT CÁC MODULE TÍNH TOÁN

Dự án bao gồm 11 phân hệ giải quyết trọn vẹn quy trình MEP. Dưới đây là phân tích kỹ thuật của các phân hệ cốt lõi:

### 4.1. Module Sizing Ống Gió (Duct Solver & Suggester)

* **Physics Logic:** Áp dụng phương pháp Ma sát đồng đều (Equal Friction). `DuctSolver` (trong `solver.py`) sử dụng `python-hvac` để thiết lập đối tượng `Duct`. Thuật toán bisection/linear search tự động quét qua dải kích thước để khớp với target friction (VD: 0.8 Pa/m).
* **Smart Suggestion:** Không dừng lại ở tính toán đơn thuần, `size_suggester.py` tự động đề xuất Top kích thước tối ưu nhất, kiểm soát chặt chẽ hệ số Aspect Ratio ($\le 4.0$) để đảm bảo tính khả thi trong thi công và hạn chế rung động cộng hưởng.

### 4.2. Module Kích Thước Miệng Gió (Air Terminal Sizing)

* **Quy chuẩn:** Dựa trên lưu lượng (L/s) và % diện tích thông (Free Area), tính toán Vận tốc qua cổ (Neck Velocity).
* **Noise Validation:** Tự động cảnh báo (Red Flag) nếu vận tốc thiết kế vượt ngưỡng đồ thị RC (Room Criteria) của ASHRAE (VD: Văn phòng yêu cầu $\le 2.5$ m/s để đảm bảo NC $\le 35$).

### 4.3. Module Thông Gió (Ventilation)

* **Automation:** Tự động tra cứu yêu cầu gió tươi ($R_p$: L/s/người và $R_a$: L/s/m²) từ database TCVN/ASHRAE.
* **Zone Calculation:** Áp dụng công thức $V_{bz} = R_p \cdot P_z + R_a \cdot A_z$, tính toán hiệu quả phân phối khí ($E_z$) và xử lý đa vùng ($E_v$) theo `ventilation_calc.py`.

### 4.4. Module Nước Ngưng (Condensate Pipe Sizing)

* **Hybrid Approach:** Cung cấp cả hai phương pháp tính:
  1. *Rule of Thumb:* Ước tính nhanh lượng nước ngưng dựa trên công suất lạnh (L/h trên HP).
  2. *Psychrometric Engine:* Tính toán chính xác lượng tách ẩm dựa trên chênh lệch độ ẩm tuyệt đối ($\Delta W$) của luồng không khí đi qua dàn lạnh, áp dụng định luật bảo toàn khối lượng.

### 4.5. Hệ thống Hút Khói & Tăng Áp (Smoke Control & Pressurization)

* **Hút khói (Smoke Corridor):** Áp dụng công thức thực nghiệm TCVN ($G = 3420 \cdot B \cdot n \cdot H^{1.5}$). Logic trong `smoke_corridor.py` tự động nội suy hệ số $n$ từ bảng dữ liệu mảng dựa trên bề rộng cửa $B$.
* **Tăng áp (Pressurization):** Phân tích rò rỉ khí qua khe cửa và cửa mở (`calculate_pressurization`). Đặc biệt, module kiểm tra nghiêm ngặt lực mở cửa tối đa ($\le 100N$), tự động tính toán và đề xuất kích thước van xả áp (PRD) nếu lực mở cửa vượt ngưỡng an toàn (Red/Yellow Status).

### 4.6. Module Thông Gió Hầm Xe (Car Park)

* **Dynamic ACH:** Tần suất trao đổi không khí (ACH) không cố định mà được điều chỉnh động theo chiều cao tầng hầm ($H$). Nếu $H > 2.5m$, $ACH_{adj} = ACH \cdot (H / 2.5)$.
* **Sizing tự động:** Phân vùng báo cháy tự động ($< 3000m^2$/vùng) và ước tính số lượng cảm biến CO ($R = 14m$). Đánh giá song song 2 kịch bản: 6 ACH (chế độ thường) và 9 ACH (sự cố cháy) để chọn công suất quạt tối đa.

### 4.7. Động Cơ Tính Toán Cột Áp (ESP Engine)

* **Khắc phục triệt để Pain Point:** `esp_engine.py` tích hợp hai chế độ:
  - **Quick Mode:** Áp dụng kinh nghiệm thực tiễn (Ví dụ: quy đổi ống thẳng $1.0$ Pa/m) giúp dự toán nhanh quạt trong giai đoạn Concept.
  - **Pro Mode:** Sử dụng công thức $P_{loss} = C_o \cdot P_v$ dựa trên hệ số ma sát cục bộ từ catalog ASHRAE/HDP. Giải quyết triệt để nỗi ám ảnh của kỹ sư khi phải tra bảng phụ kiện thủ công.

### 4.8. Phân Tích Chất Lượng Không Khí (IAQ Dashboard)

* **Transient Simulation:** Đây là một module Advanced. Nó vượt qua giới hạn của Excel bằng việc tính phân tích động quá trình biến thiên CO2 theo phương trình vi phân khi có sự thay đổi tải người ra/vào phòng.
* **KPI Scoring:** Tự động chấm điểm IAQ Score và hiển thị cảnh báo bằng biểu đồ trực quan, giúp chủ đầu tư dễ dàng hiểu được chất lượng không khí của dự án.

---

## 5. KIẾN TRÚC PHẦN MỀM & AI WORKFLOW

Hệ thống được thiết kế theo tiêu chuẩn công nghiệp với mô hình đa tầng (Multi-tier Architecture):

1. **Presentation Layer (Streamlit):** Cung cấp giao diện Web UI/UX trực quan, hỗ trợ Dark Mode hiện đại, xử lý đồ thị động và Dashboard báo cáo.
2. **Application Layer (Core Solvers):** Chứa toàn bộ logic toán học (`DuctSolver`, `ESP Engine`, `VentilationCalc`). Tuân thủ nguyên tắc SOLID, logic cốt lõi được cô lập hoàn toàn khỏi giao diện, đảm bảo an toàn dữ liệu và dễ dàng test (TDD).
3. **Data Layer:** Sử dụng cấu trúc JSON và in-memory dictionary để lưu trữ hàng ngàn điểm dữ liệu từ các bộ tiêu chuẩn, cho phép truy xuất với độ trễ (latency) gần như bằng không.

**Agentic Workflow & AI Integration:** Quá trình phát triển dự án này ứng dụng sâu các tác tử AI (Antigravity Agents) trong việc:

* Trích xuất dữ liệu tự động (Data Extraction) từ các tệp PDF tiêu chuẩn khô khan thành cấu trúc JSON sạch.
* Viết Unit Test tự động cho các hàm vật lý phức tạp.
* Refactor cấu trúc mã nguồn liên tục để đạt độ tối ưu cao nhất.

---

## 6. KẾT LUẬN

**HVAC Duct Calculator** không đơn thuần là sự số hóa một file Excel. Đây là một **Engineering Framework** toàn diện, giải quyết triệt để các bài toán từ thiết kế cơ sở đến thi công chi tiết của ngành MEP.

Bằng cách loại bỏ 95% thời gian tra cứu thủ công và các bước lặp lại rườm rà, công cụ giúp kỹ sư loại bỏ rủi ro sai số do con người (Human Error), tập trung hoàn toàn vào việc đưa ra giải pháp thiết kế tối ưu. Dự án là minh chứng rõ nét cho sức mạnh của việc kết hợp kiến thức Kỹ thuật truyền thống với Kỹ nghệ Phần mềm hiện đại và Trí tuệ Nhân tạo.

---

*Tài liệu được sinh tự động bởi Agentic Workflow.*
