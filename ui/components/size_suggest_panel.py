# ui/components/size_suggest_panel.py
"""
Streamlit UI panel: Quick Size Suggester.

Shows a toggle button → expander with a candidate table → apply action.
Writes chosen size back to session_state keys so the parent page
re-renders with the new values.
"""
import streamlit as st
import pandas as pd
from typing import Literal
from core.size_suggester import suggest_round, suggest_rectangular, SizeCandidate


def _row_badge(delta: float) -> str:
    """Return emoji badge based on how close candidate is to target Pa/m."""
    if delta <= 0.2:
        return "🟢"
    elif delta <= 0.5:
        return "🟡"
    return "⚪"


def _apply_candidate(
    c: SizeCandidate,
    key_w: str,
    key_h_man: str,
    key_auto_h: str,
    key_d_man: str,
    key_auto_d: str,
) -> None:
    """Write chosen size into session state so parent form re-renders."""
    if c.shape == "round":
        st.session_state[key_auto_d] = False
        st.session_state[key_d_man]  = int(c.diameter_mm)
    else:
        st.session_state[key_auto_h] = False
        st.session_state[key_w]      = int(c.width_mm)
        st.session_state[key_h_man]  = int(c.height_mm)


def render_size_suggest_panel(
    shape: Literal["round", "rect"],
    flow_ls: float,
    target_pa_m: float,
    material: str,
    temp_c: float,
    *,
    key_w: str       = "duct_w",
    key_h_man: str   = "duct_h_man",
    key_auto_h: str  = "duct_auto_h",
    key_d_man: str   = "duct_d_man",
    key_auto_d: str  = "duct_auto_d",
) -> None:
    """
    Render the Quick Size Suggest toggle button + candidate table expander.

    When a user clicks ✅ Chọn on a row:
    - Round: sets session_state[key_d_man] = chosen diameter,
             sets session_state[key_auto_d] = False
    - Rect:  sets session_state[key_w] = chosen W,
             sets session_state[key_h_man] = chosen H,
             sets session_state[key_auto_h] = False
    Then calls st.rerun() so the parent recalculates immediately.
    """
    flag_key = f"_suggest_open_{shape}"
    if flag_key not in st.session_state:
        st.session_state[flag_key] = False

    if st.button("🔍 Gợi ý Size Nhanh", key=f"btn_suggest_{shape}"):
        st.session_state[flag_key] = not st.session_state[flag_key]

    if not st.session_state[flag_key]:
        return

    with st.expander("📐 Kết quả dò size — chọn một để áp dụng", expanded=True):
        st.caption(
            f"Q = **{flow_ls:.1f} L/s** | Target **{target_pa_m:.1f} Pa/m**  "
            f"— 🟢 ≤±0.2 Pa/m   🟡 ±0.2–0.5 Pa/m   ⚪ ngoài vùng"
        )

        with st.spinner("Đang quét kích thước tiêu chuẩn..."):
            solver_kwargs = {"temp_c": temp_c}
            if shape == "round":
                candidates = suggest_round(
                    flow_ls=flow_ls,
                    target_pa_m=target_pa_m,
                    material=material,
                    solver_kwargs=solver_kwargs,
                )
            else:
                candidates = suggest_rectangular(
                    flow_ls=flow_ls,
                    target_pa_m=target_pa_m,
                    material=material,
                    solver_kwargs=solver_kwargs,
                )

        if not candidates:
            st.warning("Không tìm được kích thước phù hợp.")
            return

        # ── Table header ──────────────────────────────────────────────────
        h_cols = st.columns([0.5, 2.2, 1.2, 1.2, 1.2, 0.8, 0.9, 1.5])
        for col, lbl in zip(h_cols, ["#", "Kích thước", "V (m/s)", "ΔP (Pa/m)", "De (mm)", "AR", "Rating", "Chọn"]):
            col.markdown(f"**{lbl}**")
        st.markdown("<hr style='margin:4px 0 8px 0'>", unsafe_allow_html=True)

        # ── Candidate rows ────────────────────────────────────────────────
        for i, c in enumerate(candidates):
            r = st.columns([0.5, 2.2, 1.2, 1.2, 1.2, 0.8, 0.9, 1.5])
            r[0].write(i + 1)
            r[1].write(c.label)
            r[2].write(f"{c.velocity_m_s:.2f}")
            r[3].write(f"{c.friction_pa_m:.3f}")
            r[4].write(f"{c.equiv_diameter_mm:.0f}")
            r[5].write(f"{c.aspect_ratio:.2f}" if c.aspect_ratio else "—")
            r[6].write(_row_badge(c.delta_pa_m))
            if r[7].button("✅ Chọn", key=f"apply_{shape}_{i}"):
                _apply_candidate(c, key_w, key_h_man, key_auto_h, key_d_man, key_auto_d)
                st.session_state[flag_key] = False
                st.rerun()
