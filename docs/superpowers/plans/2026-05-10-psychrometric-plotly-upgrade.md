# Psychrometric Plotly Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the Psychrometric chart to a premium, interactive Plotly visualization, fix the ESHF/GSHF process line logic, and reorganize the sidebar to group all Psychrometric-related tools together.

**Architecture:** 
1. `app.py`: Re-map the navigation sidebar.
2. `utils/psychrometric_design.py`: Correct the process line assignments (GSHF goes Mixed -> ADP, ESHF goes Room -> ADP).
3. `utils/psychrometric_chart.py`: Completely rewrite the chart rendering engine using `plotly.graph_objects` to support Dark Premium theme, interactive hover tooltips, and directional arrows for process lines.
4. `ui/page_psychrometrics.py`: Update the Streamlit rendering calls to output Plotly charts instead of Matplotlib figures.

**Tech Stack:** Python, Streamlit, Plotly (`plotly.graph_objects`), python-hvac.

## User Review Required

> [!IMPORTANT]
> - I will replace `matplotlib` with `plotly`. Ensure `plotly` is in your `requirements.txt`.
> - The new chart will use a "Dark Premium" theme by default, matching your current app UI.
> - The lines will now correctly show ESHF (Room -> ADP) and GSHF (Mixed -> ADP), which resolves the "dính chùm" issue you noticed.

---

### Task 1: Reorganize Sidebar Menu

**Files:**
- Modify: `d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\app.py`

- [ ] **Step 1: Move "Tra cứu Psychrometric" and "Nước ngưng"**

In `app.py`, remove them from "🍃 THÔNG GIÓ & TIỆN ÍCH" and move them to "🌡️ PSYCHROMETRIC DESIGN".

```python
    elif category == "🍃 THÔNG GIÓ & TIỆN ÍCH":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "🚗 Thông gió Hầm xe",
            "🍃 Thông Gió (ASHRAE/TCVN)",
            "🌬️ Phân tích IAQ (Mới)"
        ])
        
        if tool == "🚗 Thông gió Hầm xe":
            from ui.page_smoke_carpark import render_smoke_carpark
            render_smoke_carpark()
        elif tool == "🍃 Thông Gió (ASHRAE/TCVN)":
            from ui.page_ventilation import render_ventilation
            render_ventilation()
        elif tool == "🌬️ Phân tích IAQ (Mới)":
            from ui.page_iaq import render_iaq_page
            render_iaq_page()

    elif category == "🌡️ PSYCHROMETRIC DESIGN":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "🌡️ Psychrometric Analyzer",
            "💧 Nước ngưng (Condensate)"
        ])
        
        if tool == "🌡️ Psychrometric Analyzer":
            from ui.page_psychrometrics import render
            render()
        elif tool == "💧 Nước ngưng (Condensate)":
            from ui.page_condensate import render_condensate
            render_condensate()
```

### Task 2: Fix Process Line Logic

**Files:**
- Modify: `d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\utils\psychrometric_design.py`

- [ ] **Step 1: Correct ESHF and GSHF line definitions**

In `utils/psychrometric_design.py`, update `calculate_one_stage_design_process` lines ~658-665:

```python
    processes = [
        ("O Outdoor", "M Mixed", "Mixing"),
        ("R Room", "M Mixed", "Return"),
        ("M Mixed", "ADP", f"GSHF={shf['GSHF']:.3f}"),
        ("R Room", "ADP", f"ESHF={shf['ESHF']:.3f}"),
        ("M Mixed", "S Supply", "Coil"),
        ("S Supply", "R Room", f"RSHF={shf['RSHF']:.3f}"),
    ]
```

### Task 3: Rewrite Psychrometric Chart with Plotly

**Files:**
- Modify: `d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\utils\psychrometric_chart.py`

- [ ] **Step 1: Replace matplotlib logic with plotly.graph_objects**

Replace the `plot_psychrometric_chart` function to use Plotly. It needs to plot RH curves, scatter points, and draw annotated lines with arrows.

```python
import plotly.graph_objects as go
import math

def plot_psychrometric_chart(
    pressure_pa=None,
    t_min_C=0.0,
    t_max_C=50.0,
    w_max_g_per_kg=35.0,
    rh_curves_pct=(10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
    points=None,
    processes=None,
    title="Psychrometric Chart",
    annotate_points=True,
):
    fig = go.Figure()

    # Draw RH Curves
    for rh in rh_curves_pct:
        xs, ys = generate_rh_curve(
            rh_pct=float(rh),
            t_min_C=t_min_C,
            t_max_C=t_max_C,
            pressure_pa=pressure_pa,
            w_max_g_per_kg=w_max_g_per_kg,
        )
        if not xs:
            continue
        
        line_color = "#38bdf8" if int(rh) == 100 else "#475569"
        line_width = 2.5 if int(rh) == 100 else 1.0

        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode='lines',
            line=dict(color=line_color, width=line_width),
            name=f"RH {int(rh)}%",
            hoverinfo="skip",
            showlegend=False
        ))
        
        if len(xs) > 3:
            fig.add_annotation(
                x=xs[-1], y=ys[-1],
                text=f"{int(rh)}%",
                showarrow=False,
                font=dict(size=10, color="#94a3b8"),
                xanchor="left", yanchor="middle"
            )

    # Process Points
    points = points or {}
    if points:
        pt_x, pt_y, pt_text = [], [], []
        for label, props in points.items():
            x, y = _extract_point_xy(props)
            pt_x.append(x)
            pt_y.append(y)
            pt_text.append(_format_point_label(label, props).replace('\n', '<br>'))
            
            if annotate_points:
                fig.add_annotation(
                    x=x, y=y,
                    text=f"<b>{label.split()[0]}</b>",
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=1,
                    arrowwidth=1,
                    arrowcolor="#94a3b8",
                    ax=20, ay=-30,
                    font=dict(size=12, color="#e2e8f0"),
                    bgcolor="#1e293b",
                    bordercolor="#334155",
                    borderwidth=1,
                    borderpad=4
                )

        fig.add_trace(go.Scatter(
            x=pt_x, y=pt_y, mode='markers',
            marker=dict(size=10, color="#ef4444", line=dict(width=2, color="white")),
            text=pt_text,
            hoverinfo="text",
            name="State Points"
        ))

    # Process Lines with Arrows
    processes = processes or []
    for p in processes:
        start_label, end_label = p[0], p[1]
        line_name = p[2] if len(p) > 2 else None
        
        if start_label not in points or end_label not in points:
            continue
            
        x1, y1 = _extract_point_xy(points[start_label])
        x2, y2 = _extract_point_xy(points[end_label])
        
        # Add arrow annotation
        fig.add_annotation(
            x=x2, y=y2,
            ax=x1, ay=y1,
            xref='x', yref='y', axref='x', ayref='y',
            showarrow=True,
            arrowhead=3, arrowsize=1.5, arrowwidth=2,
            arrowcolor="#f59e0b",
        )
        
        if line_name and line_name != "none":
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            fig.add_annotation(
                x=mx, y=my,
                text=line_name,
                showarrow=False,
                font=dict(size=10, color="#fcd34d"),
                bgcolor="#1e293b", bordercolor="#f59e0b", borderwidth=1, borderpad=2
            )

    fig.update_layout(
        title=dict(text=title, font=dict(size=18, color="#e2e8f0")),
        xaxis=dict(title="Dry-bulb temperature, Tdb [°C]", range=[t_min_C, t_max_C], gridcolor="#334155"),
        yaxis=dict(title="Humidity ratio, W [g/kg]", range=[0, w_max_g_per_kg], gridcolor="#334155"),
        plot_bgcolor="#0f172a",
        paper_bgcolor="#0f172a",
        font=dict(color="#e2e8f0"),
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="closest"
    )

    return fig
```

- [ ] **Step 2: Update `render_psychrometric_chart_tab` in `utils/psychrometric_chart.py`**

Replace `st.pyplot(fig, clear_figure=True)` with `st.plotly_chart(fig, use_container_width=True)`.

### Task 4: Add Plotly to Requirements

**Files:**
- Modify: `d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\requirements.txt`

- [ ] **Step 1: Add `plotly`**
Ensure `plotly>=5.18.0` is present.

```text
streamlit>=1.30.0
pandas>=2.0.0
plotly>=5.18.0
```

### Task 5: Update Design Mode UI 

**Files:**
- Modify: `d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\utils\psychrometric_design.py`

- [ ] **Step 1: Update UI rendering**

In `render_design_process_tab`, when it calls `plot_psychrometric_chart`, make sure it uses `st.plotly_chart`. Currently, the design mode doesn't render the chart itself, it just calculates it. Ah wait, looking closely at `ui/page_psychrometrics.py`, the chart rendering is handled internally by the tabs in `utils/` or returned to be plotted.
Actually, `utils/psychrometric_design.py` has `render_design_process_tab()` which calls `plot_psychrometric_chart`. I must ensure it uses `st.plotly_chart(fig, use_container_width=True)`.
