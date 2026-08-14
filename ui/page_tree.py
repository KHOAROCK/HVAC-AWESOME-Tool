"""
Network tree visualization using streamlit-agraph.
Displays duct network as interactive hierarchical graph with:
- Velocity-based edge coloring (green/yellow/red)
- Terminal vs duct node styling
- Rich tooltips and labels
- Side panel for node details
"""

import streamlit as st
from streamlit_agraph import agraph, Node, Edge, Config
from ui.tree_icons import get_node_config, get_edge_config


def build_graph_data(results):
    """
    Convert NetworkBuilder.results into node and edge lists.
    
    Args:
        results: List of dicts from NetworkBuilder.from_data(), each with keys:
                 id, from, to, flow, size, velocity, press_drop, type
    
    Returns:
        (nodes, edges) tuple ready for agraph()
    """
    nodes_dict = {}
    edges = []
    
    # Identify terminal nodes
    terminals = set()
    for res in results:
        if res.get('type') == 'terminal':
            terminals.add(res['to'])
    
    # Build nodes
    for res in results:
        # Process source node
        if res['from'] not in nodes_dict:
            is_terminal = res['from'] in terminals
            node_config = get_node_config(
                node_id=res['from'],
                is_terminal=is_terminal,
                label=res['from']
            )
            nodes_dict[res['from']] = Node(**node_config)
        
        # Process target node
        is_terminal = res['to'] in terminals
        if res['to'] not in nodes_dict:
            node_config = get_node_config(
                node_id=res['to'],
                is_terminal=is_terminal,
                label=res['to']
            )
            nodes_dict[res['to']] = Node(**node_config)
    
    # Build edges
    for res in results:
        is_terminal = res['to'] in terminals
        edge_config = get_edge_config(
            source=res['from'],
            target=res['to'],
            segment_id=res['id'],
            flow_lps=res['flow'],
            velocity=res['velocity'],
            size_str=res['size'],
            is_terminal=is_terminal
        )
        edges.append(Edge(**edge_config))
    
    return list(nodes_dict.values()), edges


def render_tree_with_sidebar(results):
    """
    Render tree graph with interactive side panel for node details.
    
    Args:
        results: List of result dicts from network build
    """
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.subheader("🌳 Network Tree Diagram")
        
        try:
            nodes, edges = build_graph_data(results)
        except Exception as e:
            st.error(f"❌ Failed to build graph: {str(e)}")
            with st.expander("Debug Info"):
                st.write(f"Results count: {len(results)}")
                st.write(f"First result: {results[0] if results else 'No data'}")
            return
        
        if not nodes:
            st.warning("No network data to display. Build a network first.")
            return
        
        st.info(f"📊 {len(nodes)} nodes, {len(edges)} connections")
        
        config = Config(
            width="100%",
            height=600,
            directed=True,
            physics=False,
            hierarchical=True,
            sortMethod="directed",
            direction="UD",  # Up to Down
            nodeSpacing=200,
            levelSeparation=150,
            shakeTowards="leaves"
        )
        
        try:
            # Render graph and capture selected node
            selected = agraph(
                nodes=nodes,
                edges=edges,
                config=config
            )
        except Exception as e:
            st.error(f"❌ Graph rendering failed: {str(e)}")
            with st.expander("Debug - Nodes"):
                st.write([{'id': n.id, 'label': n.label, 'color': n.color} for n in nodes[:3]])
            with st.expander("Debug - Edges"):
                st.write([{'source': e.source, 'target': e.target, 'label': e.label} for e in edges[:3]])
            return
    
    with col2:
        st.subheader("📋 Details")
        
        if selected and 'nodes' in selected and selected['nodes']:
            selected_node_id = selected['nodes'][0]
            
            # Find all results connected to this node
            node_results = [r for r in results if r['from'] == selected_node_id or r['to'] == selected_node_id]
            
            if node_results:
                st.write(f"**Node:** `{selected_node_id}`")
                st.divider()
                
                for res in node_results:
                    if res['from'] == selected_node_id:
                        st.write(f"**Outgoing to:** {res['to']}")
                    else:
                        st.write(f"**Incoming from:** {res['from']}")
                    
                    st.write(f"- Flow: {res['flow']:.1f} L/s")
                    st.write(f"- Velocity: {res['velocity']:.2f} m/s")
                    st.write(f"- Size: {res['size']}")
                    st.write(f"- Pressure Drop: {res['press_drop']:.2f} Pa")
                    st.write(f"- Type: {res['type'].upper()}")
                    st.divider()
            else:
                st.info("Select a node to view details")
        else:
            st.info("Select a node to view details")


def render_tree(results):
    """
    Main entry point (backward compatible with old API).
    Renders tree and detail sidebar.
    
    Args:
        results: List of result dicts from NetworkBuilder
    """
    render_tree_with_sidebar(results)
