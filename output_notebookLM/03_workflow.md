# Quy trình thiết kế (Workflow) Pipe Sizing & Pump Head

Quy trình chuẩn từ sơ đồ nguyên lý đến chọn bơm dựa trên ASHRAE và thực tế thiết kế.

## Bước 1: Xác định lưu lượng ($V$)
1.  Xác định công suất lạnh ($Q_0$) của từng thiết bị đầu cuối (FCU, AHU).
2.  Tính lưu lượng nước cho từng thiết bị: $V = \frac{Q_0}{C_p \cdot \rho \cdot \Delta t_A}$.
3.  Cộng dồn lưu lượng từ nhánh xa nhất về ống chính (riser) và ống góp (header) theo sơ đồ nguyên lý.

## Bước 2: Chọn đường kính ống và kiểm tra vận tốc/tổn thất
1.  **Chọn sơ bộ:** Giả định vận tốc $\omega$ ($0.9 \div 3.0 \text{ m/s}$) để tính $d_{tr}$ lý thuyết.
2.  **Chuẩn hóa:** Chọn đường kính danh nghĩa (DN) theo bảng quy cách SCH40 thực tế.
3.  **Tính lại:** Tính vận tốc thực tế ($\omega$) và tổn thất áp suất ma sát ($\Delta P$) trên 1m ống.
4.  **Đối chiếu ASHRAE:**
    - Vận tốc $\le 1.2 \text{ m/s}$ cho ống $\le$ DN50.
    - Tổn thất áp suất trong khoảng $100 \div 400 \text{ Pa/m}$ (lý tưởng $250 \text{ Pa/m}$).
5.  **Điều chỉnh:** Nếu không thỏa mãn, tăng 1 size ống và tính lại.

## Bước 3: Xác định tuyến ống nguy hiểm nhất (Critical Path)
1.  Xác định tuyến đường từ bơm đến thiết bị xa nhất hoặc có nhiều phụ kiện nhất.
2.  Thường là tuyến cấp cho FCU/AHU ở tầng cao nhất hoặc xa nhất về khoảng cách vật lý.
3.  Chỉ cần tính toán chi tiết tổn thất cho tuyến này để chọn bơm.

## Bước 4: Tính tổng cột áp và chọn bơm
1.  **Tổn thất dọc đường:** $2 \times L \times \Delta p_1$ (cho cả đường đi và về).
2.  **Tổn thất cục bộ:** Cộng tổng các phụ kiện trên tuyến, quy đổi ra chiều dài tương đương hoặc dùng hệ số K.
3.  **Tổn thất thiết bị:** Tra catalogue sụt áp qua Chiller (Evaporator) và FCU/AHU.
4.  **Hệ số an toàn:** Nhân tổng cột áp và lưu lượng với hệ số $1.05 \div 1.1$.
5.  **Chọn bơm:** Sử dụng thông số $(Q, H)$ đã có để tra đường đặc tính (Pump Curve) của hãng (Grundfos, v.v.).
