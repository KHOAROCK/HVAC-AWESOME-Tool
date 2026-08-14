"""
Tree visualization icon and config helpers.
Generates node/edge configurations optimized for HVAC duct networks.
"""


def get_velocity_color(velocity: float) -> str:
    """
    Map velocity to color for edge highlighting.
    - Green: < 6 m/s (quiet, efficient)
    - Yellow: 6-8 m/s (acceptable range)
    - Red: > 8 m/s (noise risk, consider larger duct)
    """
    if velocity < 6:
        return "#27AE60"  # Green
    elif velocity < 8:
        return "#F39C12"  # Yellow/Orange
    else:
        return "#E74C3C"  # Red


def get_node_config(node_id: str, is_terminal: bool, label: str) -> dict:
    """
    Generate node configuration for agraph.
    
    Args:
        node_id: Unique node identifier
        is_terminal: True if this is an air terminal/grille node
        label: Display label for the node
        
    Returns:
        Dict with keys: id, label, size, color, shape, title
    """
    if node_id.upper() == "AHU":
        return {
            'id': node_id,
            'label': f"🚀 {label}",
            'size': 35,
            'color': '#F1C40F',  # Gold/Yellow for Source
            'shape': 'diamond',
            'title': "Source / AHU"
        }
    elif is_terminal:
        return {
            'id': node_id,
            'label': f"📥 {label}",
            'size': 28,
            'color': '#E67E22',  # Orange for terminals
            'shape': 'box',
            'title': label
        }
    else:
        return {
            'id': node_id,
            'label': label,
            'size': 22,
            'color': '#2E86AB',  # Blue for duct nodes
            'shape': 'dot',
            'title': label
        }


def get_edge_config(
    source: str,
    target: str,
    segment_id: str,
    flow_lps: float,
    velocity: float,
    size_str: str,
    is_terminal: bool
) -> dict:
    """
    Generate edge (connection) configuration for agraph.
    
    Args:
        source: Source node ID
        target: Target node ID
        segment_id: Segment identifier (e.g., "S1", "T1")
        flow_lps: Flow rate in L/s
        velocity: Flow velocity in m/s
        size_str: Duct size string (e.g., "300x200mm" or "Ø150")
        is_terminal: True if connection terminates at an air grille
        
    Returns:
        Dict with keys: source, target, label, color, title
    """
    color = get_velocity_color(velocity)
    
    # Build label based on connection type
    if is_terminal:
        label = f"{segment_id}: Terminal\n{flow_lps:.1f} L/s @ {velocity:.2f} m/s"
    else:
        label = f"{segment_id}: {size_str}\n{flow_lps:.1f} L/s @ {velocity:.2f} m/s"
    
    return {
        'source': source,
        'target': target,
        'label': label,
        'color': color,
        'title': f"Flow: {flow_lps:.1f} L/s, Velocity: {velocity:.2f} m/s"
    }
