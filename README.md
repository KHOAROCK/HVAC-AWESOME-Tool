# 🚀 HVAC Awesome Tool - Comprehensive MEP Design & Simulation Suite

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit%20Dark%20Mode-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![Standards](https://img.shields.io/badge/Standards-TCVN%205687%20%7C%20QCVN%2006%20%7C%20ASHRAE-28A745)](#-engineering-standards--compliance)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**HVAC Awesome Tool** là bộ giải pháp phần mềm kỹ thuật cơ điện (MEP/HVAC) toàn diện và chuyên sâu, được thiết kế theo tiêu chuẩn Việt Nam (**TCVN 5687:2024**, **QCVN 06:2022/BXD**) và Quốc tế (**ASHRAE 62.1**, **SMACNA**, **DW144**). 

Ứng dụng kết hợp sức mạnh tính toán động lực học chất lưu, phân tích chất lượng không khí động học (Transient IAQ), biểu đồ không khí ẩm tương tác (Psychrometrics) cùng giao diện đồ họa trực quan và xuất báo cáo kỹ thuật tự động.

---

## 🌟 Tính Năng Trọng Tâm (Key Modules)

### 1. 📐 Thiết Kế Mạng Lưới Ống Gió (Ductwork Engineering)
* **Thuật toán Sizing đa phương pháp:** Hỗ trợ tính toán theo ma sát đồng đều (*Equal Friction*) và giảm dần vận tốc (*Velocity Reduction*).
* **Đa dạng tiết diện:** Tự động tính toán và tối ưu cho ống chữ nhật (Rectangular), ống tròn (Round/Spiral) và ống oval.
* **Smart Size Suggester:** Đề xuất kích thước tiêu chuẩn thực tế dựa trên giới hạn vận tốc, ma sát đơn vị và chiều cao trần khả dụng (Aspect Ratio checks).
* **Kiểm tra độ ồn & Vật liệu:** Tích hợp kiểm tra NC/dBA và cơ sở dữ liệu độ nhám vật liệu ống (Tôn mạ kẽm GI, PIR/PU Foam, Inox, Vải mềm).
* **Cửa gió & Miệng gió (Diffusers & Grilles):** Tra cứu cơ sở dữ liệu miệng gió thực tế, tính toán vận tốc cổ (Neck Velocity), diện tích hiệu dụng (Effective Area Ak), tầm thổi (Throw) và độ ồn.
* **Hộp gom gió (Plenum Box):** Tính toán dung tích và kích thước hộp phân phối khí theo lưu lượng nhánh.

### 2. ⚡ Tính Toán Cột Áp Quạt (External Static Pressure - ESP)
* **Phân tích Tuyến Bất Lợi Nhất (Critical Path):** Tự động truy vết mạng lưới đường ống dạng cây (Tree Topology) để xác định tuyến trở lực lớn nhất.
* **Tổn thất ma sát & phụ kiện chuẩn ASHRAE / 3K Method:** Tính toán tổn thất áp suất ma sát đường ống chính xác bằng phương trình Colebrook-White / Darcy-Weisbach và hệ số trở lực cục bộ ($C_o$ factors) cho cút cong (Elbows), côn thu/nở (Transitions), rẽ nhánh (Tees/Wyes), van điều khiển (VCD/NFD/Damper), phin lọc (Filters), dàn coil.

### 3. 🚒 Hệ Thống PCCC & Kiểm Soát Khói (Smoke Control Systems)
* **Hút khói Hành lang (Corridor Smoke Spill):** Tính toán lưu lượng theo TCVN 5687:2024 mục kiểm soát khói khi có cháy.
* **Hút khói Không gian Lớn & Phòng (Room Smoke Exhaust):** Xác định lưu lượng hút khói theo chiều cao tầng, chu vi đám cháy và thời gian thoát nạn.
* **Tăng áp Cầu thang & Giếng thang máy (Pressurization):** Tính toán lưu lượng bù áp duy trì chênh áp dương (20 - 50 Pa) chống nhiễm khói cho buồng thang bộ thoát hiểm và giếng thang máy chữa cháy.

### 4. 🍃 Thông Gió & Phân Tích IAQ (Indoor Air Quality Suite)
* **Thông gió Hầm xe (Carpark Ventilation):** Tính toán bội số trao đổi khí (ACH) và lưu lượng thông gió kiểm soát nồng độ khí thải CO tầng hầm.
* **Tính toán Cấp khí tươi (Fresh Air Standards):** Đối chiếu tiêu chuẩn **TCVN 5687:2024** và **ASHRAE 62.1** theo phương pháp diện tích kết hợp mật độ người.
* **Mô phỏng CO₂ động học (Transient CO₂ Model):** Phân tích hàm lượng tích tụ $CO_2$ theo thời gian thực (Time-step Simulation), xác định đỉnh nồng độ (Peak $CO_2$) và cảnh báo rủi ro sức khỏe.
* **Đánh giá Fresh Air Gap:** Xác định khoảng thiếu hụt khí tươi và đề xuất các phương án tối ưu năng lượng (DCV - Demand Controlled Ventilation).

### 5. 🌡️ Biểu Đồ Không Khí Ẩm Tương Tác (Psychrometric Design)
* **State Point Analyzer:** Tra cứu toàn diện các thông số nhiệt động của không khí ẩm (DBT, WBT, DPT, RH, Enthalpy, Humidity Ratio, Specific Volume).
* **Quá trình nhiệt ẩm (HVAC Processes):** Mô phỏng trực quan quá trình làm lạnh hút ẩm (Cooling & Dehumidification), sưởi (Heating), hòa trộn hai dòng khí (Adiabatic Mixing), phun ẩm (Humidification).
* **Tính toán Đường ống Nước ngưng (Condensate Sizing):** Xác định đường kính ống thoát nước ngưng cho dàn lạnh AHU/FCU theo tải lạnh (kW / Ton).

### 6. 📊 Quản Lý & Xuất Báo Cáo (Export Center & CAD Bridge)
* **Báo cáo Excel đa sheet:** Tự động gom dữ liệu tính toán toàn dự án xuất ra file Excel chuẩn định dạng kỹ thuật.
* **CAD/BIM Bridge Ready:** Sẵn sàng chuyển giao dữ liệu hình học và thông số kỹ thuật sang AutoCAD/Revit MEP.

---

## 📁 Cấu Trúc Thư Mục (Project Structure)

```text
HVAC-AWESOME-Tool/
├── app.py                      # File khởi chạy ứng dụng chính (Streamlit UI)
├── RUN_DUCT_TOOL.bat           # Phím tắt chạy nhanh trên Windows
├── requirements.txt            # Danh sách thư viện phụ thuộc
├── ARCHITECTURE_GUIDE.md       # Hướng dẫn kiến trúc hệ thống
├── TECH_REPORT_DETAILED.md     # Báo cáo phương pháp luận kỹ thuật
│
├── core/                       # Động cơ tính toán kỹ thuật (Core Engines)
│   ├── physics_engine.py       # Nhiệt động học & thủy lực cơ bản
│   ├── size_suggester.py       # Đề xuất kích thước ống gió thông minh
│   ├── terminal_sizing.py      # Tính toán cửa gió & miệng cấp/hút
│   ├── esp_engine.py           # Tính toán tổn thất cột áp tĩnh ESP
│   ├── fitting_loss.py         # Thư viện hệ số cục bộ fitting ASHRAE
│   ├── noise_checker.py        # Đánh giá tiêu chuẩn độ ồn (NC/dBA)
│   └── iaq/                    # Bộ mô phỏng chất lượng không khí trong nhà
│       ├── co2_model.py        # Mô hình vi phân CO2 biến thiên theo thời gian
│       ├── ach_checker.py      # Kiểm tra bội số trao đổi không khí
│       ├── fresh_air_gap.py    # Phân tích thiếu hụt khí tươi
│       ├── iaq_classifier.py   # Phân loại cấp chất lượng không khí
│       ├── iaq_recommendation.py# Đề xuất giải pháp kỹ thuật IAQ
│       └── iaq_exporter.py     # Xuất biểu đồ & bảng dữ liệu IAQ
│
├── ui/                         # Giao diện người dùng theo từng Module
│   ├── page_duct_sizing.py     # Giao diện tính toán đường ống gió & cây mạng
│   ├── page_grille_sizing.py   # Giao diện tra cứu & tính miệng gió
│   ├── page_esp_calculator.py  # Giao diện tính toán cột áp ESP
│   ├── page_psychrometrics.py  # Giao diện biểu đồ không khí ẩm
│   ├── page_iaq.py             # Giao diện phân tích chất lượng khí tươi IAQ
│   ├── page_ventilation.py     # Giao diện tính thông gió TCVN / ASHRAE
│   ├── page_smoke_corridor.py  # Giao diện hút khói hành lang
│   ├── page_smoke_room.py      # Giao diện hút khói phòng
│   ├── page_smoke_pressurization.py # Giao diện tăng áp cầu thang
│   └── page_condensate.py      # Giao diện tính ống nước ngưng
│
├── data/                       # Dữ liệu vật liệu, tiêu chuẩn & catalog
│   ├── grille_db.json          # Catalog thông số miệng gió thực tế
│   ├── hdp_practical.json      # Bảng quy cách ống tôn mạ kẽm
│   └── experience_tables.py    # Bảng vận tốc & ma sát kinh nghiệm thiết kế
│
├── utils/                      # Tiện ích bổ trợ (Psychrometric, CAD, Export)
│   ├── export_manager.py       # Quản lý xuất báo cáo Excel tập trung
│   ├── psychrometric_chart.py  # Vẽ đồ thị không khí ẩm tương tác (Plotly)
│   └── cad_bridge.py           # Xuất dữ liệu hình học cho CAD
│
└── tests/                      # Bộ kiểm thử tự động (Unit Tests)
    ├── test_esp_and_topo.py    # Kiểm thử động cơ ESP và mạng lưới
    ├── test_iaq_exporter.py    # Kiểm thử bộ phân tích IAQ
    └── test_size_suggester.py  # Kiểm thử thuật toán Sizing
```

---

## 🛠️ Yêu Cầu & Cài Đặt (Installation & Setup)

### 1. Yêu cầu hệ thống
* **Python:** Phiên bản `3.10`, `3.11` hoặc `3.12`.
* **Hệ điều hành:** Windows 10/11, macOS, Linux.

### 2. Cài đặt các thư viện cần thiết
```bash
# Clone repository về máy
git clone https://github.com/KHOAROCK/HVAC-AWESOME-Tool.git
cd HVAC-AWESOME-Tool

# (Khuyến nghị) Tạo và kích hoạt môi trường ảo
python -m venv venv
# Trên Windows:
venv\Scripts\activate
# Trên macOS/Linux:
source venv/bin/activate

# Cài đặt dependencies
pip install -r requirements.txt
```

### 3. Khởi chạy ứng dụng
Có 2 cách thuận tiện để chạy ứng dụng:

* **Cách 1 (Windows Quick Launch):** Click đúp vào file `RUN_DUCT_TOOL.bat`.
* **Cách 2 (Terminal Command):**
  ```bash
  streamlit run app.py
  ```
Trình duyệt sẽ tự động mở tại địa chỉ: `http://localhost:8501`.

---

## 📐 Tiêu Chuẩn Áp Dụng (Engineering Standards & Compliance)

* 🇻🇳 **TCVN 5687:2024:** Tiêu chuẩn Thông gió & Điều hòa không khí - Thiết kế.
* 🇻🇳 **QCVN 06:2022/BXD:** Quy chuẩn kỹ thuật quốc gia về An toàn cháy cho nhà và công trình.
* 🇺🇸 **ASHRAE Standard 62.1:** Ventilation for Acceptable Indoor Air Quality.
* 🇺🇸 **ASHRAE Handbook - Fundamentals:** Duct Design, Fitting Loss Coefficients ($C_o$), Psychrometrics.
* 🌐 **SMACNA / DW144:** Tiêu chuẩn chế tạo & lắp đặt hệ thống ống gió kỹ thuật.

---

## 🧪 Chạy Kiểm Thử (Running Tests)

Bộ mã nguồn tích hợp sẵn hệ thống unit test cho các động cơ cốt lõi:
```bash
pytest tests/ -v
```

---

## 👥 Tác Giả & Bản Quyền (Authors & Credits)

* **Tác giả:** [VI NGUYEN ANH KHOA](https://github.com/KHOAROCK) (khoa.vinguyenanh@hcmut.edu.vn)
* **Được phát triển với sự hỗ trợ của:** *Antigravity AI Multi-Agent System*
* **License:** MIT License. Tự do sử dụng cho mục đích học tập và nghiên cứu kỹ thuật.
