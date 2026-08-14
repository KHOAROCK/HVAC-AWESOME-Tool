
from core.size_suggester import TerminalSizeSuggester

def test_suggester_diffuser():
    # Case 1: Diffuser low flow -> 450x450
    res = TerminalSizeSuggester.suggest_terminal_size('diffuser_4_huong', 100, 2.5, 150)
    assert res['neck_w'] == 450
    assert res['face_w'] == 600
    
def test_suggester_grille():
    # Case 2: Grille low flow -> 550x550
    res = TerminalSizeSuggester.suggest_terminal_size('mieng_1_lop', 200, 2.5, 50)
    assert res['neck_w'] == 550
    assert res['face_w'] == 600
    
def test_suggester_slot():
    # Case 3: Slot 2, high flow -> should find a length
    res = TerminalSizeSuggester.suggest_terminal_size('slot_2', 150, 3.0, 50, {'slot_neck_h_mm': 150, 'free_area_percent': 100})
    # Area = 800 * 150 / 1e6 = 0.12. Flow = 150 m3/h = 0.0417 m3/s. V = 0.0417 / 0.12 = 0.35 <= 3.0. Should suggest 800.
    assert res['neck_w'] == 800

def test_suggester_louver():
    # Case 4: Louver high flow -> should favor wide
    res = TerminalSizeSuggester.suggest_terminal_size('louver', 1000, 2.5, 50, {'free_area_percent': 50})
    # v_target = 2.25, free_area = 0.5
    # area_req = (1000/1000) / (2.25 * 0.5) = 0.88 m2
    # if h=400, w = 0.88 / 0.4 = 2.2 -> 2200
    assert res['neck_w'] >= res['neck_h']

if __name__ == "__main__":
    test_suggester_diffuser()
    test_suggester_grille()
    test_suggester_slot()
    test_suggester_louver()
    print("All tests passed!")
