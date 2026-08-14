import streamlit as st
import pandas as pd
import json
from pathlib import Path
from core.iaq import IAQRoomInput, evaluate_room_iaq_full
from core.iaq.iaq_visualizer import (
    plot_co2_transient,
    plot_iaq_score_bar,
    plot_fresh_air_gap,
    plot_peak_co2_comparison,
    export_iaq_charts,
)
from core.iaq.iaq_exporter import generate_iaq_excel_report, generate_iaq_zip_package


def render_iaq_page():
    st.title("🌬️ Bảng Phân Tích IAQ & Khuyến Nghị Kỹ Thuật")
    st.caption("Độ đáp ứng gió tươi + ACH + Mô phỏng CO₂ theo phút + Điểm IAQ + Khuyến nghị kỹ thuật")

    st.warning(
        "**Lưu ý kỹ thuật & Tiêu chuẩn tham chiếu:**\n"
        "- Công cụ đánh giá hiệu quả vận hành và chất lượng không khí trong nhà (IAQ) tham chiếu theo **Hướng dẫn kỹ thuật trong thiết kế, xây dựng và vận hành tòa nhà đảm bảo chất lượng môi trường không khí bên trong các công trình dân dụng theo TCVN 13521:2022**.\n"
        "- **Required OA (Gió tươi yêu cầu)** phải được lấy từ các module tính toán thông gió tiêu chuẩn như ASHRAE 62.1 hoặc QCVN/TCVN."
    )

    # Sidebar Options (integrated into the main sidebar usually, but we can put local controls here)
    with st.expander("⚙️ Thiết lập mô phỏng", expanded=False):
        col_s1, col_s2, col_s3 = st.columns(3)
        with col_s1:
            standard_mode = st.selectbox(
                "Nguồn gió tươi yêu cầu",
                ["Nhập tay thủ công", "Nhập từ module tính thông gió"],
            )
        with col_s2:
            default_outdoor_co2 = st.number_input("Nồng độ CO₂ ngoài trời (ppm)", min_value=300.0, max_value=800.0, value=420.0, step=10.0)
        with col_s3:
            export_dir = st.text_input("Thư mục xuất file", value="outputs/iaq")

    st.markdown("### 1. Bảng dữ liệu đầu vào phòng")
    
    # Initialize sample data
    if 'iaq_df' not in st.session_state:
        st.session_state.iaq_df = pd.DataFrame([
            {
                "room_name": "Meeting Room 01",
                "room_type": "meeting",
                "area_m2": 60.0,
                "height_m": 3.2,
                "required_oa_m3h": 850.0,
                "actual_oa_m3h": 520.0,
                "supply_air_m3h": 1800.0,
                "occupancy": 15,
                "occupied_minutes": 60,
                "pre_empty_minutes": 10,
                "post_empty_minutes": 10,
                "pm25_ugm3": 15.0,
                "temperature_c": 24.0,
                "rh_percent": 55.0,
                "activity": "meeting",
            }
        ])

    edited_df = st.data_editor(
        st.session_state.iaq_df, 
        num_rows="dynamic", 
        width='stretch', 
        column_config={
            "room_name": "Tên phòng",
            "room_type": "Loại phòng",
            "area_m2": "Diện tích (m²)",
            "height_m": "Chiều cao (m)",
            "required_oa_m3h": "Gió tươi Y/C (m³/h)",
            "actual_oa_m3h": "Gió tươi Thực tế (m³/h)",
            "supply_air_m3h": "Gió cấp (m³/h)",
            "occupancy": "Số người",
            "occupied_minutes": "Thời gian sử dụng (phút)",
            "pre_empty_minutes": "Thời gian trống trước (phút)",
            "post_empty_minutes": "Thời gian trống sau (phút)",
            "pm25_ugm3": "PM2.5 (µg/m³)",
            "temperature_c": "Nhiệt độ (°C)",
            "rh_percent": "Độ ẩm (%)",
            "activity": "Hoạt động",
        },
        key="iaq_editor"
    )

    def optional_float(value):
        if value is None or pd.isna(value): return None
        return float(value)

    def build_schedule(row):
        pre = int(row.get("pre_empty_minutes", 0) or 0)
        occ_min = int(row.get("occupied_minutes", 0) or 0)
        post = int(row.get("post_empty_minutes", 0) or 0)
        occ = int(row.get("occupancy", 0) or 0)
        return [0] * pre + [occ] * occ_min + [0] * post

    if st.button("🚀 Chạy phân tích IAQ toàn diện", type="primary", width='stretch'):
        results = []
        errors = []

        for idx, row in edited_df.iterrows():
            try:
                room = IAQRoomInput(
                    room_name=str(row["room_name"]),
                    room_type=str(row["room_type"]),
                    area_m2=float(row["area_m2"]),
                    height_m=float(row["height_m"]),
                    required_oa_m3h=float(row["required_oa_m3h"]),
                    actual_oa_m3h=float(row["actual_oa_m3h"]),
                    supply_air_m3h=optional_float(row.get("supply_air_m3h")),
                    outdoor_co2_ppm=default_outdoor_co2,
                    initial_co2_ppm=default_outdoor_co2,
                    pm25_ugm3=optional_float(row.get("pm25_ugm3")),
                    temperature_c=optional_float(row.get("temperature_c")),
                    rh_percent=optional_float(row.get("rh_percent")),
                    activity=str(row.get("activity", "office")),
                )
                schedule = build_schedule(row)
                result = evaluate_room_iaq_full(room, schedule)
                results.append(result)
            except Exception as exc:
                errors.append(f"Dòng {idx} ({row.get('room_name')}): {exc}")

        if errors:
            st.error("Lỗi dữ liệu:\n" + "\n".join(errors))

        if results:
            st.session_state["iaq_results_main"] = results
            st.session_state["iaq_excel_bytes"] = generate_iaq_excel_report(results, default_outdoor_co2)
            st.session_state["iaq_zip_bytes"] = generate_iaq_zip_package(results, default_outdoor_co2)
            st.success(f"Đã phân tích xong {len(results)} phòng.")

    if "iaq_results_main" in st.session_state:
        results = st.session_state["iaq_results_main"]
        summary_df = pd.DataFrame([r["summary"] for r in results])

        st.markdown("---")
        st.markdown("### 2. Chỉ số hiệu suất chính (KPIs)")
        
        avg_score = summary_df["score"].mean()
        high_pri = sum(1 for r in results if r["recommendation"]["priority"] == "High")
        oa_fail = sum(1 for r in results if r["fresh_air_gap"]["status"] == "Insufficient")
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Tổng số phòng", len(results))
        m2.metric("Điểm IAQ trung bình", f"{avg_score:.1f}")
        m3.metric("Số phòng thiếu gió tươi", oa_fail, delta=f"{oa_fail} phòng", delta_color="inverse")
        m4.metric("Hành động ưu tiên cao", high_pri, delta=f"{high_pri} nghiêm trọng", delta_color="inverse")

        st.markdown("### 3. Phân tích & Biểu đồ")
        tab1, tab2, tab3 = st.tabs(["📊 Phân tích so sánh", "📈 Biến thiên CO₂", "📋 Khuyến nghị chi tiết"])

        with tab1:
            c1, c2 = st.columns(2)
            with c1:
                st.pyplot(plot_iaq_score_bar(results))
            with c2:
                st.pyplot(plot_fresh_air_gap(results))
            
            c3, c4 = st.columns(2)
            with c3:
                st.pyplot(plot_peak_co2_comparison(results))
            with c4:
                st.write("**Phân phối đánh giá chung**")
                status_counts = summary_df["overall_status"].value_counts()
                status_map = {
                    "Good": "Tốt",
                    "Acceptable": "Chấp nhận được",
                    "Poor": "Kém",
                    "Critical": "Nguy kịch",
                    "No Data": "Không có dữ liệu"
                }
                status_counts.index = [status_map.get(idx, idx) for idx in status_counts.index]
                st.bar_chart(status_counts)

        with tab2:
            sel_room = st.selectbox("Chọn phòng để xem đồ thị CO₂", [r["summary"]["room_name"] for r in results])
            sel_res = next(r for r in results if r["summary"]["room_name"] == sel_room)
            if sel_res.get("co2_simulation"):
                st.pyplot(plot_co2_transient(sel_res))
            else:
                st.info("Không có dữ liệu mô phỏng CO₂ cho phòng này.")

        with tab3:
            priority_map = {
                "High": "Ưu tiên Cao",
                "Medium": "Ưu tiên Trung bình",
                "Low": "Ưu tiên Thấp"
            }
            status_map = {
                "Good": "Tốt",
                "Acceptable": "Chấp nhận được",
                "Poor": "Kém",
                "Critical": "Nguy kịch",
                "No Data": "Không có dữ liệu"
            }
            for r in results:
                pri_lbl = priority_map.get(r['recommendation']['priority'], r['recommendation']['priority'])
                with st.expander(f"{r['summary']['room_name']} — {pri_lbl}"):
                    for action in r["recommendation"]["actions"]:
                        st.markdown(f"- {action}")
                    status_lbl = status_map.get(r['summary']['overall_status'], r['summary']['overall_status'])
                    st.caption(f"Điểm IAQ: {r['summary']['score']} | Đánh giá chung: {status_lbl}")

        st.markdown("### 4. Xuất báo cáo")
        
        # Check if we have pre-generated excel/zip bytes in session state
        excel_bytes = st.session_state.get("iaq_excel_bytes")
        zip_bytes = st.session_state.get("iaq_zip_bytes")
        
        if excel_bytes is None or zip_bytes is None:
            # Fallback generation just in case
            excel_bytes = generate_iaq_excel_report(results, default_outdoor_co2)
            zip_bytes = generate_iaq_zip_package(results, default_outdoor_co2)
            st.session_state["iaq_excel_bytes"] = excel_bytes
            st.session_state["iaq_zip_bytes"] = zip_bytes
            
        c_ex1, c_ex2 = st.columns(2)
        with c_ex1:
            st.download_button(
                label="📊 Tải Báo Cáo Excel Chuyên Nghiệp (.xlsx)",
                data=excel_bytes,
                file_name="IAQ_Analysis_Report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        with c_ex2:
            st.download_button(
                label="📦 Tải Trọn Bộ Báo Cáo & Đồ Thị (ZIP)",
                data=zip_bytes,
                file_name="IAQ_Report_Package.zip",
                mime="application/zip",
                use_container_width=True
            )
            
        with st.expander("🛠️ Tùy chọn xuất file nâng cao", expanded=False):
            if st.button("💾 Lưu báo cáo lên ổ cứng local (CSV + JSON + Charts)"):
                out = Path(export_dir)
                out.mkdir(parents=True, exist_ok=True)
                export_iaq_charts(results, out)
                summary_df.to_csv(out / "iaq_summary.csv", index=False, encoding="utf-8-sig")
                # Also save the Excel report
                with open(out / "IAQ_Analysis_Report.xlsx", "wb") as f:
                    f.write(excel_bytes)
                st.success(f"Báo cáo và biểu đồ đã được lưu tại: {out.resolve()}")

