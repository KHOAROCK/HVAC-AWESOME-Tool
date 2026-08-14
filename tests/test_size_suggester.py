# tests/test_size_suggester.py
import sys, os
# Add core to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Add hvac repository path
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\04.ANTIGRAVITY_OBSIDIAN\50_MEP\Repositories\python-hvac"
if REPO_PATH not in sys.path:
    sys.path.append(REPO_PATH)

from core.size_suggester import suggest_round, suggest_rectangular, SizeCandidate

def test_suggest_round_returns_list():
    """suggest_round must return a non-empty list of SizeCandidate."""
    candidates = suggest_round(
        flow_ls=300,
        target_pa_m=1.0,
        material="galvanized_steel",
        solver_kwargs={"temp_c": 20},
    )
    assert len(candidates) > 0
    assert all(isinstance(c, SizeCandidate) for c in candidates)

def test_suggest_round_sorted_by_delta():
    """Candidates must be sorted ascending by abs(friction - target)."""
    candidates = suggest_round(
        flow_ls=300, target_pa_m=1.0,
        material="galvanized_steel",
        solver_kwargs={"temp_c": 20},
    )
    deltas = [abs(c.friction_pa_m - 1.0) for c in candidates]
    assert deltas == sorted(deltas)

def test_suggest_rect_returns_list():
    """suggest_rectangular must return candidates with AR <= 4."""
    candidates = suggest_rectangular(
        flow_ls=300, target_pa_m=1.0,
        material="galvanized_steel",
        solver_kwargs={"temp_c": 20},
    )
    assert len(candidates) > 0
    assert all(c.aspect_ratio <= 4.0 for c in candidates)

def test_suggest_rect_no_duplicate_pairs():
    """No duplicate pairs — W >= H always (canonical form)."""
    candidates = suggest_rectangular(
        flow_ls=300, target_pa_m=1.0,
        material="galvanized_steel",
        solver_kwargs={"temp_c": 20},
    )
    pairs = [(c.width_mm, c.height_mm) for c in candidates]
    assert all(w >= h for w, h in pairs)
