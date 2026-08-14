# Công thức tính toán Pipe Sizing & Pump Head

Dựa trên trích xuất từ ASHRAE Fundamentals Chương 22 và các đồ án thiết kế Chiller.

## 1. Tính toán kích thước đường ống (Pipe Sizing)

### Lưu lượng nước tuần hoàn ($V$)
Công thức xác định lưu lượng dựa trên công suất lạnh:
$$V = \frac{Q_0}{C_p \cdot \rho \cdot \Delta t_A}$$
- $V$: Lưu lượng thể tích ($m^3/s$).
- $Q_0$: Năng suất lạnh yêu cầu (kW).
- $C_p$: Nhiệt dung riêng của nước ($4.192 \text{ kJ/kg.K}$).
- $\rho$: Khối lượng riêng của nước ($\approx 999.7 \text{ kg/m}^3$).
- $\Delta t_A$: Độ chênh nhiệt độ nước vào/ra (thường là $5^\circ C$ cho Chiller).

### Đường kính trong sơ bộ ($d_{tr}$)
$$d_{tr} = \sqrt{\frac{4 \cdot V}{\pi \cdot \omega}}$$
- $\omega$: Vận tốc giả định (m/s). Thường chọn trong khoảng $0.9 \div 3.0 \text{ m/s}$ tùy kích thước ống.

### Vận tốc thực tế ($\omega$)
$$\omega = \frac{4 \cdot V}{\pi \cdot d_{tr}^2}$$

---

## 2. Tổn thất áp suất dọc đường (Major Losses)

### Phương trình Darcy-Weisbach
$$ \Delta p = f \cdot \frac{L}{D} \cdot \frac{\rho \omega^2}{2} \text{ (Pa)} $$
$$ \Delta h = f \cdot \frac{L}{D} \cdot \frac{\omega^2}{2g} \text{ (mH2O)} $$

### Phương trình Colebrook (Tính hệ số ma sát $f$)
Sử dụng cho dòng chảy rối:
$$\frac{1}{\sqrt{f}} = 1.74 - 2 \log\left(\frac{2\varepsilon}{D} + \frac{18.7}{Re\sqrt{f}}\right)$$
- $Re = \frac{D \cdot \omega \cdot \rho}{\mu}$ (Số Reynolds).
- $\varepsilon$: Độ nhám tuyệt đối (m).

### Phương trình Hazen-Williams (Thực nghiệm cho nước)
$$\Delta h = 6.819 \cdot L \cdot \left(\frac{\omega}{C}\right)^{1.852} \cdot \left(\frac{1}{D}\right)^{1.167}$$
- $C$: Hệ số nhám (Thép mới $\approx 140$, Nhựa $\approx 150$).

---

## 3. Tổn thất áp suất cục bộ (Minor Losses)

### Hệ số tổn thất $K$
$$\Delta h = K \cdot \frac{\omega^2}{2g}$$

### Phương pháp Chiều dài tương đương ($l_{tđ}$)
$$\Delta p_{cb} = l_{tđ} \cdot \Delta p_1$$
- $\Delta p_1$: Tổn thất áp suất trên 1m ống thẳng (Pa/m).

---

## 4. Tổng cột áp bơm (Total Pump Head - $H_B$)

### Hệ thống vòng kín (Chiller Water)
$$H_B = H_{cb} + 2 \cdot H_{dđ} + H_{tb}$$
- $2 \cdot H_{dđ}$: Tổng tổn thất đường đi và đường về.
- $H_{tb}$: Tổn thất qua thiết bị (Evaporator, FCU/AHU) tra catalogue.

### Hệ thống vòng hở (Cooling Tower)
$$H_B = H_{cb} + 2 \cdot H_{dđ} + H_{tb} + (H_đ - H_h)$$
- $(H_đ - H_h)$: Cột áp tĩnh (chênh lệch cao độ).
- $H_{tb}$: Tổn thất qua Condenser và đầu phun tháp giải nhiệt.
