from pathlib import Path
from typing import List, Dict, Optional, Tuple
import matplotlib.pyplot as plt

STATUS_COLORS = {
    "Good": "#2ca02c",
    "Acceptable": "#ffbf00",
    "Poor": "#ff7f0e",
    "Critical": "#d62728",
    "OK": "#2ca02c",
    "Insufficient": "#d62728",
    "No Data": "#808080",
    None: "#808080",
}

STATUS_VI = {
    "Good": "Tốt",
    "Acceptable": "Chấp nhận",
    "Poor": "Kém",
    "Critical": "Nguy kịch",
    "OK": "Đạt",
    "Insufficient": "Thiếu",
    "No Data": "Không có dữ liệu",
}

def status_color(status: Optional[str]) -> str:
    return STATUS_COLORS.get(status, "#808080")

def ensure_output_dir(output_dir: str | Path) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path

def extract_co2_points(result: Dict) -> Tuple[list[int], list[float], list[int]]:
    co2_data = result.get("co2_simulation")
    if not co2_data:
        return [], [], []
    points = co2_data.get("points", [])
    return [p["minute"] for p in points], [p["co2_ppm"] for p in points], [p["occupancy"] for p in points]

def plot_co2_transient(result: Dict, save_path: Optional[str | Path] = None, show_occupancy: bool = True):
    summary = result["summary"]
    minutes, co2_values, occupancy = extract_co2_points(result)
    if not minutes:
        raise ValueError("No CO2 simulation data found.")
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    ax1.plot(minutes, co2_values, linewidth=2.2, label="Nồng độ CO₂")
    for y, label in [(800, "800 ppm"), (1000, "1000 ppm"), (1500, "1500 ppm")]:
        ax1.axhline(y, linestyle="--", linewidth=1)
        ax1.text(minutes[0], y + 15, label, fontsize=8)
    ax1.set_title(f"Mô phỏng biến thiên CO₂ - {summary['room_name']}")
    ax1.set_xlabel("Thời gian (phút)")
    ax1.set_ylabel("Nồng độ CO₂ (ppm)")
    ax1.grid(True, alpha=0.3)
    if show_occupancy:
        ax2 = ax1.twinx()
        ax2.fill_between(minutes, occupancy, alpha=0.18, label="Số người")
        ax2.set_ylabel("Số lượng người (người)")
        ax2.legend(loc="upper right")
    ax1.legend(loc="upper left")
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=180, bbox_inches="tight")
    return fig

def plot_iaq_score_bar(results: List[Dict], save_path: Optional[str | Path] = None):
    names = [r["summary"]["room_name"] for r in results]
    scores = [r["summary"]["score"] for r in results]
    statuses = [r["summary"]["overall_status"] for r in results]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(names, scores, color=[status_color(s) for s in statuses])
    ax.set_title("Điểm IAQ tổng hợp theo phòng")
    ax.set_ylabel("Điểm IAQ (0–100)")
    ax.set_ylim(0, 100)
    for y, label in [(85, "Tốt"), (65, "Chấp nhận"), (40, "Kém")]:
        ax.axhline(y, linestyle="--", linewidth=1)
        ax.text(-0.45, y + 1, label, fontsize=8)
    for bar, score, status in zip(bars, scores, statuses):
        status_lbl = STATUS_VI.get(status, status)
        ax.text(bar.get_x() + bar.get_width()/2, min(score + 2, 98), f"{score:.1f}\n{status_lbl}", ha="center", fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    plt.xticks(rotation=10)
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=180, bbox_inches="tight")
    return fig

def plot_fresh_air_gap(results: List[Dict], save_path: Optional[str | Path] = None):
    names = [r["summary"]["room_name"] for r in results]
    required = [r["summary"]["required_oa_m3h"] for r in results]
    actual = [r["summary"]["actual_oa_m3h"] for r in results]
    deficits = [r["fresh_air_gap"]["deficit_m3h"] for r in results]
    x = list(range(len(names)))
    width = 0.36
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar([i - width/2 for i in x], required, width=width, label="Gió tươi yêu cầu")
    ax.bar([i + width/2 for i in x], actual, width=width, label="Gió tươi thực tế")
    for i, d in enumerate(deficits):
        if d > 0:
            ax.text(i, max(required[i], actual[i]) + 20, f"Thiếu: {d:.0f}", ha="center", color="#d62728", fontsize=9)
    ax.set_title("Gió tươi Yêu cầu vs Thực tế")
    ax.set_ylabel("Lưu lượng gió (m³/h)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=10)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=180, bbox_inches="tight")
    return fig

def plot_peak_co2_comparison(results: List[Dict], save_path: Optional[str | Path] = None):
    names = [r["summary"]["room_name"] for r in results]
    peaks = [r["summary"].get("peak_co2_ppm") or 0 for r in results]
    statuses = [r["summary"].get("co2_status") for r in results]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(names, peaks, color=[status_color(s) for s in statuses])
    for y in [800, 1000, 1500]:
        ax.axhline(y, linestyle="--", linewidth=1, label=f"{y} ppm")
    for bar, value, status in zip(bars, peaks, statuses):
        status_lbl = STATUS_VI.get(status, status)
        ax.text(bar.get_x() + bar.get_width()/2, value + 25, f"{value:.0f}\n{status_lbl}", ha="center", fontsize=9)
    ax.set_title("Nồng độ CO₂ đỉnh theo phòng")
    ax.set_ylabel("Nồng độ CO₂ đỉnh (ppm)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    plt.xticks(rotation=10)
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=180, bbox_inches="tight")
    return fig

def export_iaq_charts(results: List[Dict], output_dir: str | Path = "outputs") -> Dict[str, str]:
    out = ensure_output_dir(output_dir)
    exported = {}
    chart_specs = [
        ("iaq_score_comparison", plot_iaq_score_bar),
        ("fresh_air_gap_comparison", plot_fresh_air_gap),
        ("peak_co2_comparison", plot_peak_co2_comparison),
    ]
    for name, func in chart_specs:
        path = out / f"{name}.png"
        func(results, path)
        exported[name] = str(path)
    for result in results:
        room = result["summary"]["room_name"]
        safe = room.lower().replace(" ", "_").replace("/", "_")
        if result.get("co2_simulation"):
            path = out / f"{safe}_co2_transient.png"
            plot_co2_transient(result, path)
            exported[f"{safe}_co2_transient"] = str(path)
    return exported
