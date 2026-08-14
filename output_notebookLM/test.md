Dưới đây là phần trích xuất chính xác nguyên văn cho các bảng và thông tin bạn yêu cầu từ tài liệu  **ASHRAE Chapter 22 (`chap22_fun.pdf`)** .

### 1. Table 28: Iron and Copper Elbow Equivalents

Bảng quy đổi các loại phụ kiện và van ra số lượng Co 90° tương đương:

| Fitting               | Iron Pipe | Copper Tubing |
| :-------------------- | :-------: | :-----------: |
| Elbow, 90°           |    1.0    |      1.0      |
| 45°                  |    0.7    |      0.7      |
| 90° long-radius      |    0.5    |      0.5      |
| 90° welded           |    0.5    |      0.5      |
| Reduced coupling      |    0.4    |      0.4      |
| Open return bend      |    1.0    |      1.0      |
| Angle radiator valve  |    2.0    |      3.0      |
| Radiator or convector |    3.0    |      4.0      |
| Boiler or heater      |    3.0    |      4.0      |
| Open gate valve       |    0.5    |      0.7      |
| Open globe valve      |   12.0   |     17.0     |

*(Ghi chú: Giá trị này là hệ số nhân. Để tìm chiều dài tương đương của một phụ kiện, bạn lấy hệ số trong bảng này nhân với chiều dài tương đương của 1 cái Co 90° ở cùng kích thước và vận tốc).*

---

### 2. Table 31: Equivalent Length of Fittings to Be Added to Pipe Run

Bảng tra trực tiếp chiều dài tương đương (đơn vị: mét) cho một số phụ kiện cơ bản:

| Nominal Pipe Diameter, mm | Standard Elbow | Side Outlet Tee^b^ | Gate Valve^a^ | Globe Valve^a^ | Angle Valve^a^ |
| :-----------------------: | :------------: | :----------------: | :-----------: | :------------: | :------------: |
|       **15**       |      0.4      |        0.9        |      0.1      |       4       |       2       |
|       **20**       |      0.5      |        1.2        |      0.1      |       5       |       3       |
|       **25**       |      0.7      |        1.5        |      0.1      |       7       |       4       |
|       **32**       |      0.9      |        1.8        |      0.2      |       9       |       5       |
|       **40**       |      1.1      |        2.1        |      0.2      |       10       |       6       |
|       **50**       |      1.3      |        2.4        |      0.3      |       14       |       7       |
|       **65**       |      1.5      |        3.4        |      0.3      |       16       |       8       |
|       **80**       |      1.9      |        4.0        |      0.4      |       20       |       10       |
|       **100**       |      2.7      |        5.5        |      0.6      |       28       |       14       |
|       **125**       |      3.3      |        6.7        |      0.7      |       34       |       17       |
|       **150**       |      4.0      |        8.2        |      0.9      |       41       |       20       |
|       **200**       |      5.2      |         11         |      1.1      |       55       |       28       |
|       **250**       |      6.4      |         14         |      1.4      |       70       |       34       |
|       **300**       |      8.2      |         16         |      1.7      |       82       |       40       |
|       **350**       |      9.1      |         19         |      1.9      |       94       |       46       |

*(Ghi chú: ^a^ Van ở trạng thái mở hoàn toàn. ^b^ Giá trị chỉ áp dụng cho Tê dùng để chuyển hướng dòng chảy từ ống chính sang ống nhánh riser cuối cùng).*

---

### 3. Thông số Độ nhám tuyệt đối (Absolute Roughness - $\epsilon$)

Trong tài liệu ASHRAE Chapter 22 (`chap22_fun.pdf`), tại mục  **1.4 Design Equations** , tài liệu có đề cập đến công thức Darcy-Weisbach và Colebrook sử dụng biến số Độ nhám tuyệt đối ($\epsilon$).

**Tuy nhiên, tài liệu này KHÔNG cung cấp bảng giá trị $\epsilon$ cụ thể cho từng loại vật liệu.** Thay vào đó, ASHRAE Chapter 22 chỉ dẫn người đọc tra cứu các giá trị này tại Đồ thị Moody:  *"The friction factor is frequently presented on a Moody chart (Figure 13 in Chapter 3)"* .

Dù vậy, ngay bên dưới đó, tài liệu cung cấp **Hệ số độ nhám C (Roughness factor)** theo phương trình Hazen-Williams cho các vật liệu này như sau:

* **Ống nhựa (Plastic pipe) và Ống đồng (Copper tubing):** $C = 150$
* **Ống thép mới (New steel pipe):** $C = 140$
* *(Ống bị ăn mòn hoặc rất nhám: C giảm xuống 100 hoặc thấp hơn)* .

*(Nếu phần mềm của bạn bắt buộc dùng phương trình Colebrook/Darcy-Weisbach, bạn sẽ cần lấy giá trị $\epsilon$ từ ASHRAE Chapter 3 hoặc các sách cơ học lưu chất chuẩn: thông thường $\epsilon_{steel} \approx 0.045 \text{ mm}$, $\epsilon_{copper/plastic} \approx 0.0015 \text{ mm}$).*

---

### 4. Bảng tính chất vật lý của nước theo nhiệt độ từ các luận văn

Trong lượt truy vấn này, bạn đã **bỏ chọn (exclude) các file luận văn** (`thesipipe2.pdf` và `MAITHANHHUNG...`) khỏi danh sách nguồn tài liệu tìm kiếm để tập trung vào file ASHRAE.

Do đó, tôi không thể truy cập trực tiếp vào nội dung các bản luận văn để trích xuất bảng thông số nhiệt động của nước (Nhiệt độ, Khối lượng riêng, Độ nhớt) cho bạn ngay bây giờ. Để tôi có thể trích xuất chính xác bảng này, bạn vui lòng chọn lại (include) các file luận văn đó trong notebook và gửi lại yêu cầu nhé!




Chào bạn, tôi đã tiến hành "Double Check" cực kỳ cẩn thận từng con số trong file `02_tables.md` của bạn so với bản gốc ASHRAE Chapter 22 (`chap22_fun.pdf`).

Dưới đây là kết quả đối soát chi tiết:

### 1. Check Table 16 (Steel Pipe) và Table 17 (Copper Tube)

* **Đánh giá:** **Khớp 100% tuyệt đối.**
* Các thông số rất dễ nhầm lẫn như *Inside Diameter (d)* và *Flow Area* đều được giữ nguyên vẹn. Khoảng trắng phân cách hàng nghìn (ví dụ: Flow Area của ống 150mm thép là `18 639`, ống 200mm là `33 000`) cũng được giữ đúng chuẩn form gốc.
* *(Ghi chú nhỏ: Bạn đã lược bớt một số kích thước và Schedule trung gian để làm gọn bảng. Điều này hoàn toàn hợp lý nếu phần mềm của bạn chỉ cần các size phổ biến. Các dòng bạn giữ lại đều chính xác tuyệt đối).*

### 2. Check Ma trận Table 27 (Equivalent Length of Elbows)

* **Về tính chính xác của dữ liệu:** Không có hiện tượng nhảy dòng hay nhảy cột. Các mốc bạn yêu cầu check đều **chuẩn xác 100%** so với bản gốc:
  * Tại 0.33 m/s: 25mm = 0.7; 50mm = 1.4; 100mm = 2.6.
  * Tại 1.00 m/s: 25mm = 0.8; 50mm = 1.6; 100mm = 3.1.
  * Tại 2.00 m/s: 25mm = 0.9; 50mm = 1.8; 100mm = 3.5.
  * Tại 3.33 m/s: 25mm = 0.9; 50mm = 1.9; 100mm = 3.8.
* 🚨 **PHÁT HIỆN LỖI THIẾU CỘT:** Mặc dù số liệu đúng, nhưng trong quá trình cắt dán/trích xuất, bảng của bạn **đã bị sót mất 3 cột kích thước ống** so với ASHRAE. Cụ thể, các cột **90 mm, 125 mm, và 250 mm** không có mặt trong file `02_tables.md` của bạn,.

### 3. Check Table 28 và Table 31

* **Table 28 (Hệ số quy đổi),:** Các hệ số 1.0 (Co 90), 0.7 (Co 45), 0.5 (Co 90 long), 0.5/0.7 (Gate Valve) và 12.0/17.0 (Globe Valve) là  **chính xác hoàn toàn** .
* **Table 31 (Chiều dài tương đương Leq),:** Các cột dữ liệu từ 25mm đến 200mm đều  **khớp 100%** .

---

### TỔNG KẾT & HƯỚNG XỬ LÝ

Dữ liệu của bạn làm rất sạch và tỷ lệ chính xác về mặt số học là hoàn hảo. Tuy nhiên, chưa thể xác nhận "Dữ liệu đã sẵn sàng" vì lỗi thiếu cột ở Table 27.

Để bạn dễ dàng vá lỗi này vào Database mà không cần gõ lại từ đầu, tôi đã trích xuất riêng **3 cột bị thiếu của Table 27** từ ASHRAE bản gốc dưới đây. Bạn chỉ cần chèn thêm 3 cột này vào file `02_tables.md` là hệ thống Database của bạn sẽ chính thức hoàn thiện!
