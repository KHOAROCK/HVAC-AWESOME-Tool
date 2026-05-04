import pytest
from ui.tree_icons import get_node_config, get_edge_config, get_velocity_color


def test_get_node_config_duct_node():
    """Duct node should be blue, dot shape, standard size"""
    config = get_node_config(node_id="D1", is_terminal=False, label="D1")
    assert config['color'] == "#2E86AB"
    assert config['shape'] == "dot"
    assert config['size'] == 22
    assert config['title'] == "D1"


def test_get_node_config_terminal_node():
    """Terminal node should be orange, box shape, larger size"""
    config = get_node_config(node_id="T1", is_terminal=True, label="Grille T1")
    assert config['color'] == "#E67E22"
    assert config['shape'] == "box"
    assert config['size'] == 28
    assert config['title'] == "Grille T1"


def test_get_edge_config_low_velocity():
    """Low velocity (< 6 m/s) edge should be green"""
    config = get_edge_config(
        source="D1", 
        target="D2", 
        segment_id="S1",
        flow_lps=50,
        velocity=5.5,
        size_str="300x200",
        is_terminal=False
    )
    assert config['color'] == "#27AE60"
    assert 'label' in config
    assert 'source' in config


def test_get_edge_config_high_velocity():
    """High velocity (> 8 m/s) edge should be red"""
    config = get_edge_config(
        source="D1", 
        target="D2", 
        segment_id="S1",
        flow_lps=120,
        velocity=9.2,
        size_str="300x200",
        is_terminal=False
    )
    assert config['color'] == "#E74C3C"


def test_get_edge_config_medium_velocity():
    """Medium velocity (6-8 m/s) edge should be yellow"""
    config = get_edge_config(
        source="D1", 
        target="D2", 
        segment_id="S1",
        flow_lps=80,
        velocity=7.0,
        size_str="300x200",
        is_terminal=False
    )
    assert config['color'] == "#F39C12"


def test_get_edge_config_terminal_label():
    """Terminal connection label should not include duct size"""
    config = get_edge_config(
        source="D3", 
        target="T1", 
        segment_id="T1",
        flow_lps=40,
        velocity=2.8,
        size_str="Ø150",
        is_terminal=True
    )
    assert "Terminal" in config['label']
    assert "40" in config['label']  # Flow value
    assert "2.8" in config['label']  # Velocity value


def test_get_velocity_color():
    """Color function should map velocity ranges correctly"""
    assert get_velocity_color(5.0) == "#27AE60"   # Green
    assert get_velocity_color(7.0) == "#F39C12"   # Yellow
    assert get_velocity_color(9.0) == "#E74C3C"   # Red


def test_build_graph_data_basic():
    """Graph builder should create nodes and edges from results list"""
    from ui.page_tree import build_graph_data
    
    results = [
        {
            'id': 'S1',
            'from': 'Main',
            'to': 'Zone1',
            'flow': 100.0,
            'size': '300x200',
            'velocity': 5.5,
            'press_drop': 45.2,
            'type': 'duct'
        },
        {
            'id': 'T1',
            'from': 'Zone1',
            'to': 'Grille1',
            'flow': 50.0,
            'size': 'Ø150',
            'velocity': 2.8,
            'press_drop': 12.5,
            'type': 'terminal'
        }
    ]
    
    nodes, edges = build_graph_data(results)
    
    # Should have 3 unique nodes: Main, Zone1, Grille1
    assert len(nodes) == 3
    node_ids = [n.id for n in nodes]
    assert 'Main' in node_ids
    assert 'Zone1' in node_ids
    assert 'Grille1' in node_ids
    
    # Should have 2 edges
    assert len(edges) == 2
    
    # Grille1 should be orange (terminal)
    grille_node = next(n for n in nodes if n.id == 'Grille1')
    assert grille_node.color == '#E67E22'
    
    # Main should be blue (duct)
    main_node = next(n for n in nodes if n.id == 'Main')
    assert main_node.color == '#2E86AB'
