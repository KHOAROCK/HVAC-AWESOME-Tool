import re
import os
import sys
import math
import traceback

# Try importing win32com.client gracefully
try:
    import win32com.client
    HAS_COM = True
except ImportError:
    HAS_COM = False

# ─────────────────────────────────────────────
# Regex patterns for sizing text parsing
# ─────────────────────────────────────────────
# Rectangular: e.g. "350x150", "600 x 350", "EAD 400*200"
RECT_SIZE_PAT = re.compile(r'(\d{2,4})\s*[xX*×]\s*(\d{2,4})')
# Circular: e.g. "D250", "Ø200", "d300", "ø 150"
CIRC_SIZE_PAT = re.compile(r'(?:[dDØø]|%%[cC])\s*(\d{2,4})')

def clean_mtext(text: str) -> str:
    """Cleans AutoCAD MText formatting control codes."""
    if not text:
        return ""
    # Remove format blocks like {\fArial|b0|i0|c163|p34;...}
    text = re.sub(r'\\f[^;]+;', '', text)
    # Remove braces
    text = re.sub(r'[{}]', '', text)
    # Remove standard formatting codes like \A1;, \C4;, \P
    text = re.sub(r'\\[A-Za-z0-9]+;', '', text)
    text = re.sub(r'\\[A-Za-z]', ' ', text)
    return text.strip()

def get_distance(pt1, pt2) -> float:
    """Calculates 2D Euclidean distance."""
    return math.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)

class AutoCADBridge:
    def __init__(self, workspace_dir="d:/01.ANTIGRAVITY_SKILLS/05_MEP"):
        self.workspace_dir = workspace_dir
        self.acad = None
        self.doc = None

    def connect(self) -> bool:
        """Connect to running AutoCAD session via COM."""
        if not HAS_COM:
            return False
        try:
            # Connect to running AutoCAD
            try:
                self.acad = win32com.client.GetActiveObject("AutoCAD.Application")
            except Exception:
                self.acad = win32com.client.Dispatch("AutoCAD.Application")
            if self.doc is None:
                self.doc = self.acad.ActiveDocument
            return True
        except Exception:
            return False

    def select_best_document(self, handles: list[str]) -> bool:
        """Finds and sets self.doc to the open document containing the most of target handles."""
        if not self.acad or not handles:
            return False
        try:
            best_doc = self.doc
            max_resolved = 0
            sample = handles[:10]  # sample 10 handles for speed
            for i in range(self.acad.Documents.Count):
                doc = self.acad.Documents.Item(i)
                resolved = 0
                for h in sample:
                    try:
                        doc.HandleToObject(h)
                        resolved += 1
                    except Exception:
                        pass
                if resolved > max_resolved:
                    max_resolved = resolved
                    best_doc = doc
            self.doc = best_doc
            return True
        except Exception:
            return False

    def get_selected_handles(self) -> list[str]:
        """Gets handles of current selection or reads from fallback text file."""
        handles = []
        
        # 1. Try to read active selection in CAD
        if self.connect():
            try:
                # Try PickFirstSelectionSet first (pre-selected entities)
                try:
                    sel_set = self.doc.PickFirstSelectionSet
                except Exception:
                    sel_set = None
                
                # If PickFirstSelectionSet is empty or failed, fall back to ActiveSelectionSet
                if not sel_set or sel_set.Count == 0:
                    sel_set = self.doc.ActiveSelectionSet
                
                if sel_set:
                    for i in range(sel_set.Count):
                        obj = sel_set.Item(i)
                        handle = getattr(obj, "Handle", None)
                        if handle:
                            handles.append(handle)
            except Exception:
                pass

            if handles:
                # Synchronize successful live selections to fallback file
                fallback_path = os.path.join(self.workspace_dir, "scratch", "selected_handles.txt")
                os.makedirs(os.path.dirname(fallback_path), exist_ok=True)
                try:
                    with open(fallback_path, "w", encoding="utf-8") as f:
                        for h in handles:
                            f.write(f"{h}\n")
                except Exception:
                    pass

        # 2. If no active selection found or COM failed, fall back to selected_handles.txt
        if not handles:
            fallback_path = os.path.join(self.workspace_dir, "scratch", "selected_handles.txt")
            if os.path.exists(fallback_path):
                try:
                    with open(fallback_path, "r", encoding="utf-8") as f:
                        handles = [line.strip() for line in f if line.strip()]
                except Exception:
                    pass
        
        return list(set(handles))

    def scan_entities(self, handles: list[str]) -> dict:
        """Loads and parses entities by their handles into classified lists."""
        scanned = {
            "texts": [],
            "blocks": [],
            "polylines": [],
            "hatches": [],
            "error_count": 0
        }
        
        if not self.connect() or not handles:
            return scanned
            
        self.select_best_document(handles)

        for handle in handles:
            try:
                obj = self.doc.HandleToObject(handle)
                obj_name = getattr(obj, "ObjectName", "Unknown")
                layer = getattr(obj, "Layer", "Unknown")
                
                # 1. Text elements
                if obj_name in ["AcDbMText", "AcDbText"]:
                    raw_text = getattr(obj, "TextString", "")
                    clean_txt = clean_mtext(raw_text)
                    pos = getattr(obj, "InsertionPoint", (0, 0, 0))
                    scanned["texts"].append({
                        "handle": handle,
                        "text": clean_txt,
                        "pos": (pos[0], pos[1]),
                        "layer": layer
                    })
                
                # 2. Block references (equipment, dampers, grilles)
                elif obj_name == "AcDbBlockReference":
                    block_name = getattr(obj, "Name", "Unknown")
                    eff_name = getattr(obj, "EffectiveName", block_name)
                    pos = getattr(obj, "InsertionPoint", (0, 0, 0))
                    try:
                        min_pt, max_pt = obj.GetBoundingBox()
                        pos = ((min_pt[0] + max_pt[0]) / 2.0, (min_pt[1] + max_pt[1]) / 2.0, 0.0)
                    except Exception:
                        pass
                    
                    attrs = {}
                    if getattr(obj, "HasAttributes", False):
                        for a in obj.GetAttributes():
                            attrs[a.TagString] = a.TextString
                    
                    scanned["blocks"].append({
                        "handle": handle,
                        "name": eff_name,
                        "pos": (pos[0], pos[1]),
                        "attrs": attrs,
                        "layer": layer
                    })
                
                # 3. Polylines (straight, transitions, elbows, flex)
                elif obj_name in ["AcDbPolyline", "AcDb2dPolyline"]:
                    coords = list(getattr(obj, "Coordinates", []))
                    num_vertices = len(coords) // 2
                    length = getattr(obj, "Length", 0.0)
                    if length < 100.0:
                        continue  # Skip tiny stray geometries or layout ticks!
                    is_closed = getattr(obj, "Closed", False)
                    
                    pts = []
                    for i in range(0, len(coords), 2):
                        pts.append((coords[i], coords[i+1]))
                    
                    scanned["polylines"].append({
                        "handle": handle,
                        "points": pts,
                        "length": length,
                        "closed": is_closed,
                        "layer": layer
                    })
                
                # 4. Hatches (plenum boxes / hộp box)
                elif obj_name == "AcDbHatch":
                    try:
                        min_pt, max_pt = obj.GetBoundingBox()
                        scanned["hatches"].append({
                            "handle": handle,
                            "bbox": ((min_pt[0], min_pt[1]), (max_pt[0], max_pt[1])),
                            "layer": layer
                        })
                    except Exception:
                        pass
                        
            except Exception:
                scanned["error_count"] += 1
                
        return scanned

    def extract_size_from_text(self, text: str) -> tuple[float, float, float]:
        """Parses width, height, or diameter from string. Returns (w, h, d)."""
        # Rectangular sizing
        rect_m = RECT_SIZE_PAT.search(text)
        if rect_m:
            w = float(rect_m.group(1))
            h = float(rect_m.group(2))
            # Standard: larger dimension is width
            return max(w, h), min(w, h), 0.0
            
        # Circular sizing
        circ_m = CIRC_SIZE_PAT.search(text)
        if circ_m:
            d = float(circ_m.group(1))
            return 0.0, 0.0, d
            
        return 0.0, 0.0, 0.0

    def match_sizes_by_proximity(self, parsed_entities: dict) -> list[dict]:
        """Matches polylines/hatches to their nearest text size label within 3000mm, locked to system type."""
        texts = parsed_entities["texts"]
        polylines = parsed_entities["polylines"]
        hatches = parsed_entities["hatches"]
        
        matched_ducts = []
        
        def get_system_keyword(layer: str) -> str:
            layer_lower = layer.lower()
            for kw in ["supply", "return", "exhaust", "fresh"]:
                if kw in layer_lower:
                    return kw
            if "sad" in layer_lower: return "supply"
            if "rad" in layer_lower: return "return"
            if "ead" in layer_lower: return "exhaust"
            if "fad" in layer_lower: return "fresh"
            return ""

        # 1. Match size to Polylines
        for p in polylines:
            n = len(p["points"])
            centroid = (
                sum(pt[0] for pt in p["points"]) / n,
                sum(pt[1] for pt in p["points"]) / n
            )
            
            # Find nearest text size within 3000mm, locked by system keyword
            nearest_text = None
            min_dist = 3000.0
            parsed_w, parsed_h, parsed_d = 0.0, 0.0, 0.0
            
            p_sys = get_system_keyword(p["layer"])
            
            for t in texts:
                t_sys = get_system_keyword(t["layer"])
                # Skip matching labels belonging to different systems
                if p_sys and t_sys and p_sys != t_sys:
                    continue
                    
                dist = get_distance(centroid, t["pos"])
                if dist < min_dist:
                    w, h, d = self.extract_size_from_text(t["text"])
                    if w > 0 or d > 0:
                        min_dist = dist
                        nearest_text = t["text"]
                        parsed_w, parsed_h, parsed_d = w, h, d
            
            # Calculate centerline endpoints
            p_start, p_end = (0.0, 0.0), (0.0, 0.0)
            comp_type = "UNKNOWN"
            length_m = p["length"] / 1000.0
            
            if n > 10:
                # Flex duct
                comp_type = "FLEX_DUCT"
                p_start = p["points"][0]
                p_end = p["points"][-1]
                # Plan routing length (straight distance start-to-end)
                length_m = get_distance(p_start, p_end) / 1000.0
                if parsed_d == 0.0 and parsed_w == 0.0:
                    parsed_d = 200.0  # Default circular flex diameter
            elif not p["closed"] and n == 5:
                # Boot (Gót giày)
                comp_type = "BOOT"
                p_start = p["points"][0]
                p_end = p["points"][-1]
                length_m = 0.0
                if parsed_w == 0.0 and parsed_d == 0.0:
                    parsed_w, parsed_h = 300.0, 200.0  # Default boot size
            elif p["closed"] and n == 4:
                # Rectangle or Transition
                pts = p["points"]
                side0 = get_distance(pts[0], pts[1])
                side1 = get_distance(pts[1], pts[2])
                side2 = get_distance(pts[2], pts[3])
                side3 = get_distance(pts[3], pts[0])
                
                # Check shorter side pair for connection ends
                if min(side0, side2) < min(side1, side3):
                    # side0 and side2 are shorter (opening ends)
                    p_start = ((pts[0][0] + pts[1][0])/2, (pts[0][1] + pts[1][1])/2)
                    p_end = ((pts[2][0] + pts[3][0])/2, (pts[2][1] + pts[3][1])/2)
                    avg_w = (side0 + side2) / 2
                    avg_l = (side1 + side3) / 2
                else:
                    # side1 and side3 are shorter
                    p_start = ((pts[1][0] + pts[2][0])/2, (pts[1][1] + pts[2][1])/2)
                    p_end = ((pts[3][0] + pts[0][0])/2, (pts[3][1] + pts[0][1])/2)
                    avg_w = (side1 + side3) / 2
                    avg_l = (side0 + side2) / 2
                
                # Length is the distance between midpoints
                length_m = get_distance(p_start, p_end) / 1000.0
                
                # Check if opposite sides are unequal (Transition)
                if abs(side0 - side2) > 10.0 or abs(side1 - side3) > 10.0:
                    comp_type = "TRANSITION"
                else:
                    comp_type = "RECT_DUCT"
                
                # Default sizes if not parsed
                if parsed_w == 0.0 and parsed_d == 0.0:
                    # Sized based on drawn geometry
                    parsed_w = round(max(avg_w, 200.0), -1)
                    parsed_h = round(max(avg_w * 0.6, 150.0), -1)
            elif p["closed"] and n == 5:
                # Elbow
                comp_type = "ELBOW"
                p_start = p["points"][0]
                p_end = p["points"][-1]
                if parsed_w == 0.0 and parsed_d == 0.0:
                    parsed_w, parsed_h = 300.0, 200.0  # Default elbow size
            else:
                # Other polylines
                comp_type = "RECT_DUCT"
                p_start = p["points"][0]
                p_end = p["points"][-1]
                if parsed_w == 0.0 and parsed_d == 0.0:
                    parsed_w, parsed_h = 300.0, 200.0
            
            matched_ducts.append({
                "handle": p["handle"],
                "type": comp_type,
                "length_m": length_m,
                "start": p_start,
                "end": p_end,
                "w_mm": parsed_w,
                "h_mm": parsed_h,
                "d_mm": parsed_d,
                "text": nearest_text or "",
                "layer": p["layer"]
            })
            
        # 2. Match size to Hatches (Plenum boxes / hộp box)
        for hatch in hatches:
            if not hatch["bbox"][0]:
                continue
            min_pt, max_pt = hatch["bbox"]
            dx = max_pt[0] - min_pt[0]
            dy = max_pt[1] - min_pt[1]
            centroid = ((min_pt[0] + max_pt[0])/2, (min_pt[1] + max_pt[1])/2)
            
            # Find nearest text size within 3000mm, locked by system keyword
            nearest_text = None
            min_dist = 3000.0
            parsed_w, parsed_h, parsed_d = dx, dy, 0.0
            
            h_sys = get_system_keyword(hatch["layer"])
            
            for t in texts:
                t_sys = get_system_keyword(t["layer"])
                if h_sys and t_sys and h_sys != t_sys:
                    continue
                    
                dist = get_distance(centroid, t["pos"])
                if dist < min_dist:
                    w, h_val, d = self.extract_size_from_text(t["text"])
                    if w > 0 or d > 0:
                        min_dist = dist
                        nearest_text = t["text"]
                        parsed_w, parsed_h, parsed_d = w, h_val, d
                        
            # Plenum connects to nodes along its bounds
            matched_ducts.append({
                "handle": hatch["handle"],
                "type": "PLENUM",
                "length_m": 0.0,
                "start": (centroid[0] - dx/2, centroid[1]),
                "end": (centroid[0] + dx/2, centroid[1]),
                "w_mm": parsed_w,
                "h_mm": parsed_h,
                "d_mm": parsed_d,
                "text": nearest_text or f"Plenum {dx:.0f}x{dy:.0f}",
                "layer": hatch["layer"]
            })
            
        return matched_ducts

# ─────────────────────────────────────────────
# Topology Network Flow & Critical Path Solver
# ─────────────────────────────────────────────
class DuctTopologySolver:
    def __init__(self, ducts: list[dict], blocks: list[dict]):
        self.ducts = ducts
        self.blocks = blocks
        self.nodes = {}       # Node ID -> Coord tuple (x, y)
        self.adj = {}         # Node ID -> list of (NeighborNodeID, DuctDict)
        self.node_fittings = {}  # Node ID -> list of fittings (elbows, dampers, grilles)
        self.source_node = None
        self.sink_nodes = []

    def build_network(self, cluster_tolerance=100.0, system=None):
        """Groups close endpoints within tolerance into unique Node IDs and builds graph."""
        # Helper to classify system from layer
        def get_system_keyword(layer: str) -> str:
            layer_lower = str(layer).lower()
            for kw in ["supply", "return", "exhaust", "fresh"]:
                if kw in layer_lower:
                    return kw
            if "sad" in layer_lower: return "supply"
            if "rad" in layer_lower: return "return"
            if "ead" in layer_lower: return "exhaust"
            if "fad" in layer_lower: return "fresh"
            return ""

        # Filter ducts and blocks by system if specified
        active_ducts = []
        for d in self.ducts:
            if system:
                d_sys = get_system_keyword(d.get("layer", ""))
                if d_sys and d_sys != system:
                    continue
            active_ducts.append(d)

        active_blocks = []
        for b in self.blocks:
            if system:
                b_sys = get_system_keyword(b.get("layer", ""))
                if b_sys and b_sys != system:
                    continue
            active_blocks.append(b)

        # Reset state fields
        self.nodes = {}
        self.adj = {}
        self.node_fittings = {}
        self.source_node = None
        self.sink_nodes = []

        # 1. Gather all endpoints from active ducts
        raw_coords = []
        for d in active_ducts:
            raw_coords.append(d["start"])
            raw_coords.append(d["end"])
            
        # 2. Cluster coordinates
        unique_nodes = []
        for c in raw_coords:
            found = False
            for un in unique_nodes:
                if get_distance(c, un) < cluster_tolerance:
                    found = True
                    break
            if not found:
                unique_nodes.append(c)
                
        # Create map NodeID -> coordinate
        self.nodes = {i: node for i, node in enumerate(unique_nodes)}
        self.adj = {i: [] for i in self.nodes}
        self.node_fittings = {i: [] for i in self.nodes}
        
        # 3. Helper to find clustered NodeID of a coordinate
        def get_node_id(coord):
            best_id = None
            min_dist = cluster_tolerance
            for i, n_coord in self.nodes.items():
                dist = get_distance(coord, n_coord)
                if dist < min_dist:
                    min_dist = dist
                    best_id = i
            if best_id is not None:
                return best_id
            
            # Return new node if not matched (fallback)
            new_id = len(self.nodes)
            self.nodes[new_id] = coord
            self.adj[new_id] = []
            self.node_fittings[new_id] = []
            return new_id
            
        # 4. Map ducts as edges
        for d in active_ducts:
            n_start = get_node_id(d["start"])
            n_end = get_node_id(d["end"])
            # Edge connects Node start and Node end
            self.adj[n_start].append((n_end, d))
            self.adj[n_end].append((n_start, d))

        # 5. Map fittings (blocks & elbows) to nearest clustered nodes
        for b in active_blocks:
            name_lower = b["name"].lower()
            b_pos = b["pos"]
            nearest_n = None
            min_dist = 3000.0  # Max distance 3000mm to match fitting block to node (expanded for larger fan/equipment blocks!)
            
            for node_id, node_coord in self.nodes.items():
                dist = get_distance(b_pos, node_coord)
                if dist < min_dist:
                    min_dist = dist
                    nearest_n = node_id
                    
            if nearest_n is not None:
                if "quat" in name_lower or "fan" in name_lower or "ahu" in name_lower or "fcu" in name_lower:
                    self.node_fittings[nearest_n].append("FAN")
                elif "vcd" in name_lower or "damper" in name_lower:
                    self.node_fittings[nearest_n].append("VCD")
                elif "grill" in name_lower or "diffuser" in name_lower or "g600" in name_lower or "d450" in name_lower or "g550" in name_lower:
                    self.node_fittings[nearest_n].append("GRILLE")
                    
        # Associate non-vertex elbows (5-vertex polylines mapped to ELBOW type) to closest nodes
        for d in active_ducts:
            if d["type"] == "ELBOW":
                # Find closest node to elbow's midpoint
                mid_pt = ((d["start"][0] + d["end"][0])/2, (d["start"][1] + d["end"][1])/2)
                nearest_n = None
                min_dist = 1500.0  # Max distance 1500mm to match elbow to node
                for node_id, node_coord in self.nodes.items():
                    dist = get_distance(mid_pt, node_coord)
                    if dist < min_dist:
                        min_dist = dist
                        nearest_n = node_id
                if nearest_n is not None:
                    self.node_fittings[nearest_n].append("ELBOW")

        # 6. Identify Source (Fan node) and Sinks (Grille/Terminal nodes)
        for i, fittings in self.node_fittings.items():
            if "FAN" in fittings:
                self.source_node = i
            if "GRILLE" in fittings:
                self.sink_nodes.append(i)
                
        # Fallbacks if no source is explicitly mapped
        if self.source_node is None:
            # Source: Leftmost node (minimum X coordinate)
            if self.nodes:
                self.source_node = min(self.nodes.keys(), key=lambda i: self.nodes[i][0])
                
        # ALWAYS treat all leaf nodes (degree == 1) except the source node as sink_nodes
        for i in self.nodes:
            if len(self.adj[i]) == 1 and i != self.source_node:
                if i not in self.sink_nodes:
                    self.sink_nodes.append(i)
                    
        if not self.sink_nodes and self.nodes:
            # Sinks: Rightmost node (maximum X coordinate)
            self.sink_nodes = [max(self.nodes.keys(), key=lambda i: self.nodes[i][0])]

    def find_all_paths(self) -> list[list[tuple]]:
        """Finds all simple flow paths from source_node to each sink_node."""
        if self.source_node is None or not self.sink_nodes:
            return []
            
        all_paths = []
        for sink in self.sink_nodes:
            paths = self._dfs(self.source_node, sink, [], set())
            all_paths.extend(paths)
            
        return all_paths

    def _dfs(self, curr, target, path, visited):
        if curr == target:
            return [path]
        paths = []
        visited.add(curr)
        for neighbor, edge_data in self.adj[curr]:
            if neighbor not in visited:
                paths.extend(self._dfs(neighbor, target, path + [(curr, neighbor, edge_data)], visited.copy()))
        return paths

    def solve_critical_path(self, system="supply", q_mode="total", q_total=4536.0, q_grille=756.0, cluster_tolerance=100.0, unit_friction: float = 1.0) -> tuple[list[dict], float]:
        """
        Traces all paths, computes Vuong Cam experience table pressure loss for each path
        under topological flow conservation (Flow Accumulation) and sequence-based sizing,
        then returns the Critical Path.
        """
        self.build_network(cluster_tolerance=cluster_tolerance, system=system)
        all_paths = self.find_all_paths()
        
        # Filter out empty paths to prevent returning only automatic fan-level equipment
        all_paths = [p for p in all_paths if p]
        
        if not all_paths:
            return [], 0.0

        n_paths = len(all_paths)
        if q_mode == "total":
            val_grille = q_total / n_paths if n_paths > 0 else q_grille
        else:
            val_grille = q_grille
            
        val_total = val_grille * n_paths

        # Count handle frequencies across all paths to compute conservation flow rates Q(e)
        handle_counts = {}
        for path in all_paths:
            for na, nb, d in path:
                hdl = d["handle"]
                handle_counts[hdl] = handle_counts.get(hdl, 0) + 1

        best_path = []
        max_pa = -1.0
        
        # Loop through each path, construct the rows, and compute cumulative pressure drop
        for idx, path in enumerate(all_paths):
            path_rows = []
            
            # Make a copy of fittings state for this specific path evaluation so we can remove items without side-effects
            path_fittings = {nid: list(fits) for nid, fits in self.node_fittings.items()}
            
            # 1. Prepend supply quạt-level primary equipment if supply run to match standard Vương Cam sample perfectly
            if system in ["supply", "fresh"]:
                # FAL filter
                path_rows.append({
                    "id": "",
                    "description": "Cửa hút ngoài trời / Lưới lọc FAL (Auto)",
                    "item_key": "cua_hut_gio_ngoai",
                    "q_m3h": val_total,
                    "w_mm": 0, "h_mm": 0, "d_mm": 0,
                    "length_m": 0.0,
                    "qty": 1,
                    "manual_pa": 25.0,
                    "note": f"Hệ số kinh nghiệm (25.0 Pa) | Q={val_total:.0f}"
                })
                # Silencer
                path_rows.append({
                    "id": "",
                    "description": "Hộp tiêu âm ống cấp (Auto)",
                    "item_key": "hop_tieu_am",
                    "q_m3h": val_total,
                    "w_mm": 0, "h_mm": 0, "d_mm": 0,
                    "length_m": 0.0,
                    "qty": 1,
                    "manual_pa": 32.0,
                    "note": f"Hệ số kinh nghiệm (32.0 Pa) | Q={val_total:.0f}"
                })

            prev_w, prev_h, prev_d = None, None, None
            
            # Loop through edges: (na, nb, d)
            for step_idx, (na, nb, d) in enumerate(path):
                hdl = d["handle"]
                q_segment = handle_counts.get(hdl, 1) * val_grille
                
                w, h, d_circ = d["w_mm"], d["h_mm"], d["d_mm"]
                
                # Area calculation in m²
                if d_circ > 0:
                    area = math.pi * (d_circ/1000.0)**2 / 4.0
                else:
                    area = (w/1000.0) * (h/1000.0)
                
                velocity = q_segment / (area * 3600.0) if area > 0 else 0.0
                
                # Auto-inject transition/reducer size row if size changes between adjacent rectangular straight ducts
                if prev_w is not None and prev_h is not None and d_circ == 0 and prev_d == 0:
                    if w != prev_w or h != prev_h:
                        path_rows.append({
                            "id": "",
                            "description": f"Giảm côn thu {prev_w:.0f}x{prev_h:.0f} -> {w:.0f}x{h:.0f} (Auto)",
                            "item_key": "giam_size",
                            "q_m3h": q_segment,
                            "w_mm": w,
                            "h_mm": h,
                            "d_mm": 0.0,
                            "length_m": 0.0,
                            "qty": 1,
                            "manual_pa": 0.0,
                            "note": f"Tự động chèn giảm size | v={velocity:.2f} m/s"
                        })
                
                # Keep track of previous sizing
                if d["type"] != "ELBOW":
                    prev_w, prev_h, prev_d = w, h, d_circ

                # Assign fitting keys
                if d["type"] == "FLEX_DUCT":
                    fitting_key = "ong_mem_pa_per_m"
                    desc = f"Ống mềm Ø{d_circ:.0f} (CAD)"
                    qty = 1
                elif d["type"] == "BOOT":
                    fitting_key = "got_giay_nhanh" if system in ["supply", "fresh"] else "got_giay_nhanh_30_50pct"
                    desc = f"Gót giày - hướng ống nhanh (CAD)"
                    qty = 1
                else:
                    fitting_key = "straight_duct"
                    desc = f"Ống thẳng {w:.0f}x{h:.0f} (CAD)" if d_circ == 0 else f"Ống thẳng tròn Ø{d_circ:.0f} (CAD)"
                    qty = 1
                
                path_rows.append({
                    "id": "",
                    "description": desc,
                    "item_key": fitting_key,
                    "q_m3h": q_segment,
                    "w_mm": w,
                    "h_mm": h,
                    "d_mm": d_circ,
                    "length_m": round(d["length_m"], 2),
                    "qty": qty,
                    "manual_pa": 0.0,
                    "note": f"v={velocity:.2f} m/s | Nhánh={handle_counts.get(hdl, 1)} | Handle: {hdl}"
                })
                
                # 2. Add transition fitting row if type was explicitly classified as TRANSITION on CAD
                if d["type"] == "TRANSITION":
                    path_rows.append({
                        "id": "",
                        "description": f"Giảm côn thu {d.get('text', '')} (CAD)",
                        "item_key": "giam_size",
                        "q_m3h": q_segment,
                        "w_mm": w,
                        "h_mm": h,
                        "d_mm": d_circ,
                        "length_m": 0.0,
                        "qty": 1,
                        "manual_pa": 0.0,
                        "note": f"Côn thu quét từ CAD ({hdl})"
                    })
                    
                # 3. Check for elbow and damper fittings at the node na and nb
                for node_id in [na, nb]:
                    fittings = path_fittings.get(node_id, [])
                    
                    # Add Elbows
                    elbow_count = fittings.count("ELBOW")
                    if elbow_count > 0:
                        path_rows.append({
                            "id": "",
                            "description": f"Co 90° bán kính cong (CAD)",
                            "item_key": "co_90_bk_cong",
                            "q_m3h": q_segment,
                            "w_mm": w,
                            "h_mm": h,
                            "d_mm": d_circ,
                            "length_m": 0.0,
                            "qty": elbow_count,
                            "manual_pa": 0.0,
                            "note": f"Co 90 độ tại Node {node_id}"
                        })
                        for _ in range(elbow_count):
                            fittings.remove("ELBOW")
                            
                    # Add Dampers
                    vcd_count = fittings.count("VCD")
                    if vcd_count > 0:
                        path_rows.append({
                            "id": "",
                            "description": f"Van chỉnh lưu lượng VCD vuông (CAD)",
                            "item_key": "vcd_vuong_100",
                            "q_m3h": q_segment,
                            "w_mm": w,
                            "h_mm": h,
                            "d_mm": d_circ,
                            "length_m": 0.0,
                            "qty": vcd_count,
                            "manual_pa": 0.0,
                            "note": f"Van chặn VCD tại Node {node_id}"
                        })
                        for _ in range(vcd_count):
                            fittings.remove("VCD")
                            
                # If terminal step, add Grille/Terminal box fitting
                if step_idx == len(path) - 1:
                    grille_desc = "Miệng gió cấp kèm OBD (CAD)"
                    grille_key = "mieng_gio_obd"
                    if system == "return":
                        grille_desc = "Miệng gió hồi kèm OBD (CAD)"
                        grille_key = "mieng_gio_obd"
                    elif system == "exhaust":
                        grille_desc = "Miệng gió thải (CAD)"
                        grille_key = "mieng_gio_obd"
                    elif system == "fresh":
                        grille_desc = "Miệng gió tươi (CAD)"
                        grille_key = "mieng_gio_obd"
                        
                    path_rows.append({
                        "id": "",
                        "description": grille_desc,
                        "item_key": grille_key,
                        "q_m3h": val_grille,
                        "w_mm": w,
                        "h_mm": h,
                        "d_mm": d_circ,
                        "length_m": 0.0,
                        "qty": 1,
                        "manual_pa": 0.0,
                        "note": f"Miệng gió bất lợi cuối đường | Q={val_grille:.0f}"
                    })
                    
            # Compute total pressure loss using Vuong Cam experience tables for this path
            from core.esp_engine import calculate_table
            result = calculate_table(path_rows, mode="quick", system=system, unit_friction=unit_friction)
            total_dp = result["subtotal_pa"]
            
            if total_dp > max_pa:
                max_pa = total_dp
                best_path = path_rows
                
        return best_path, max_pa

    def solve_selected_route(self, system="supply", q_mode="total", q_total=4536.0, q_grille=756.0, cluster_tolerance=1000.0, unit_friction: float = 1.0) -> tuple[list[dict], float]:
        """
        Traces a single linear path from start to end using ONLY the selected ducts/fittings.
        Uses Area-Proportional Flow Scaling (Tự động giảm lưu lượng theo tiết diện ống)
        to realistically estimate flow rate (Q) of downstream segments based on duct size reduction.
        """
        self.build_network(cluster_tolerance=cluster_tolerance, system=system)
        
        if not self.nodes:
            return [], 0.0
            
        # 1. Identify start node of the route
        # If there is a Fan block near some node, use that node as start.
        # Otherwise, use the leftmost node (minimum X coordinate).
        start_node = None
        if self.source_node is not None:
            start_node = self.source_node
        else:
            start_node = min(self.nodes.keys(), key=lambda i: self.nodes[i][0])
            
        # 2. Find the end node of the route
        # The end node should be the node furthest from the start node geographically,
        # or the leaf node (degree == 1) that is furthest from the start node.
        leaf_nodes = [i for i in self.nodes if len(self.adj[i]) == 1 and i != start_node]
        if leaf_nodes:
            # Furthest leaf node from start_node
            start_coord = self.nodes[start_node]
            end_node = max(leaf_nodes, key=lambda i: get_distance(self.nodes[i], start_coord))
        else:
            # If no leaf node (e.g., closed loop or single segment), use the node furthest from start
            start_coord = self.nodes[start_node]
            end_node = max(self.nodes.keys(), key=lambda i: get_distance(self.nodes[i], start_coord))
            
        # 3. Find the path from start_node to end_node using DFS
        paths = self._dfs(start_node, end_node, [], set())
        
        if not paths:
            # If no path from start to end (e.g., completely disconnected components),
            # let's try to find the longest path from the start node to any node
            longest_path = []
            max_len = -1
            for target_node in self.nodes:
                if target_node != start_node:
                    pts = self._dfs(start_node, target_node, [], set())
                    for p in pts:
                        if len(p) > max_len:
                            max_len = len(p)
                            longest_path = p
            if longest_path:
                paths = [longest_path]
                
        if not paths:
            return [], 0.0
            
        # Use the first path
        path = paths[0]
        if not path:
            return [], 0.0
        
        # 4. Area-Proportional Flow Scaling (Tự động giảm lưu lượng theo tiết diện ống)
        # Find the maximum cross-sectional area of the first duct segment on the path to act as A_start
        A_start = None
        for na, nb, d in path:
            w, h, d_circ = d["w_mm"], d["h_mm"], d["d_mm"]
            if d["type"] != "ELBOW" and d["type"] != "TRANSITION":
                if d_circ > 0:
                    area = math.pi * (d_circ/1000.0)**2 / 4.0
                else:
                    area = (w/1000.0) * (h/1000.0)
                if area > 0.001:
                    A_start = area
                    break
        if A_start is None:
            A_start = 0.1  # Fallback if no ducts found
            
        path_rows = []
        # Prepend supply fan-level primary equipment
        if system in ["supply", "fresh"]:
            path_rows.append({
                "id": "",
                "description": "Cửa hút ngoài trời / Lưới lọc FAL (Auto)",
                "item_key": "cua_hut_gio_ngoai",
                "q_m3h": q_total,
                "w_mm": 0, "h_mm": 0, "d_mm": 0,
                "length_m": 0.0,
                "qty": 1,
                "manual_pa": 25.0,
                "note": f"Hệ số kinh nghiệm (25.0 Pa) | Q={q_total:.0f}"
            })
            path_rows.append({
                "id": "",
                "description": "Hộp tiêu âm ống cấp (Auto)",
                "item_key": "hop_tieu_am",
                "q_m3h": q_total,
                "w_mm": 0, "h_mm": 0, "d_mm": 0,
                "length_m": 0.0,
                "qty": 1,
                "manual_pa": 32.0,
                "note": f"Hệ số kinh nghiệm (32.0 Pa) | Q={q_total:.0f}"
            })
            
        prev_w, prev_h, prev_d = None, None, None
        path_fittings = {nid: list(fits) for nid, fits in self.node_fittings.items()}
        
        for step_idx, (na, nb, d) in enumerate(path):
            hdl = d["handle"]
            w, h, d_circ = d["w_mm"], d["h_mm"], d["d_mm"]
            
            # Calculate cross-sectional area of current segment
            if d_circ > 0:
                area = math.pi * (d_circ/1000.0)**2 / 4.0
            else:
                area = (w/1000.0) * (h/1000.0)
                
            # Compute scaled flow rate Q_segment based on area reduction
            if area > 0:
                ratio = min(1.0, area / A_start)
                q_segment = q_total * ratio
            else:
                q_segment = q_total
                
            # Clamp to a minimum of q_grille so flow never drops to zero
            q_segment = max(q_segment, q_grille)
            
            # Calculate velocity
            velocity = q_segment / (area * 3600.0) if area > 0 else 0.0
            
            # Transition size logic
            if prev_w is not None and prev_h is not None and d_circ == 0 and prev_d == 0:
                if w != prev_w or h != prev_h:
                    path_rows.append({
                        "id": "",
                        "description": f"Giảm côn thu {prev_w:.0f}x{prev_h:.0f} -> {w:.0f}x{h:.0f} (Auto)",
                        "item_key": "giam_size",
                        "q_m3h": q_segment,
                        "w_mm": w,
                        "h_mm": h,
                        "d_mm": 0.0,
                        "length_m": 0.0,
                        "qty": 1,
                        "manual_pa": 0.0,
                        "note": f"Tự động chèn giảm size | v={velocity:.2f} m/s"
                    })
            if d["type"] != "ELBOW":
                prev_w, prev_h, prev_d = w, h, d_circ
                
            if d["type"] == "FLEX_DUCT":
                fitting_key = "ong_mem_pa_per_m"
                desc = f"Ống mềm Ø{d_circ:.0f} (CAD)"
                qty = 1
            elif d["type"] == "BOOT":
                fitting_key = "got_giay_nhanh" if system in ["supply", "fresh"] else "got_giay_nhanh_30_50pct"
                desc = f"Gót giày - hướng ống nhanh (CAD)"
                qty = 1
            else:
                fitting_key = "straight_duct"
                desc = f"Ống thẳng {w:.0f}x{h:.0f} (CAD)" if d_circ == 0 else f"Ống thẳng tròn Ø{d_circ:.0f} (CAD)"
                qty = 1
                
            path_rows.append({
                "id": "",
                "description": desc,
                "item_key": fitting_key,
                "q_m3h": q_segment,
                "w_mm": w,
                "h_mm": h,
                "d_mm": d_circ,
                "length_m": round(d["length_m"], 2),
                "qty": qty,
                "manual_pa": 0.0,
                "note": f"v={velocity:.2f} m/s | Diện tích={area:.4f} m² | Handle: {hdl}"
            })
            
            if d["type"] == "TRANSITION":
                path_rows.append({
                    "id": "",
                    "description": f"Giảm côn thu {d.get('text', '')} (CAD)",
                    "item_key": "giam_size",
                    "q_m3h": q_segment,
                    "w_mm": w,
                    "h_mm": h,
                    "d_mm": d_circ,
                    "length_m": 0.0,
                    "qty": 1,
                    "manual_pa": 0.0,
                    "note": f"Côn thu quét từ CAD ({hdl})"
                })
                
            for node_id in [na, nb]:
                fittings = path_fittings.get(node_id, [])
                elbow_count = fittings.count("ELBOW")
                if elbow_count > 0:
                    path_rows.append({
                        "id": "",
                        "description": f"Co 90° bán kính cong (CAD)",
                        "item_key": "co_90_bk_cong",
                        "q_m3h": q_segment,
                        "w_mm": w,
                        "h_mm": h,
                        "d_mm": d_circ,
                        "length_m": 0.0,
                        "qty": elbow_count,
                        "manual_pa": 0.0,
                        "note": f"Co 90 độ tại Node {node_id}"
                    })
                    for _ in range(elbow_count):
                        fittings.remove("ELBOW")
                vcd_count = fittings.count("VCD")
                if vcd_count > 0:
                    path_rows.append({
                        "id": "",
                        "description": f"Van chỉnh lưu lượng VCD vuông (CAD)",
                        "item_key": "vcd_vuong_100",
                        "q_m3h": q_segment,
                        "w_mm": w,
                        "h_mm": h,
                        "d_mm": d_circ,
                        "length_m": 0.0,
                        "qty": vcd_count,
                        "manual_pa": 0.0,
                        "note": f"Van chặn VCD tại Node {node_id}"
                    })
                    for _ in range(vcd_count):
                        fittings.remove("VCD")
                        
            if step_idx == len(path) - 1:
                grille_desc = "Miệng gió cấp kèm OBD (CAD)"
                grille_key = "mieng_gio_obd"
                if system == "return":
                    grille_desc = "Miệng gió hồi kèm OBD (CAD)"
                    grille_key = "mieng_gio_obd"
                elif system == "exhaust":
                    grille_desc = "Miệng gió thải (CAD)"
                    grille_key = "mieng_gio_obd"
                elif system == "fresh":
                    grille_desc = "Miệng gió tươi (CAD)"
                    grille_key = "mieng_gio_obd"
                path_rows.append({
                    "id": "",
                    "description": grille_desc,
                    "item_key": grille_key,
                    "q_m3h": q_grille,
                    "w_mm": w,
                    "h_mm": h,
                    "d_mm": d_circ,
                    "length_m": 0.0,
                    "qty": 1,
                    "manual_pa": 0.0,
                    "note": f"Miệng gió bất lợi cuối đường | Q={q_grille:.0f}"
                })
                
        from core.esp_engine import calculate_table
        result = calculate_table(path_rows, mode="quick", system=system, unit_friction=unit_friction)
        total_pa = result["subtotal_pa"]
        return path_rows, total_pa

# ─────────────────────────────────────────────
# Flat Scan Geographical Chain Router
# ─────────────────────────────────────────────
def sort_all_entities_geographically(ducts: list[dict], blocks: list[dict], threshold: float = 5000.0) -> list[dict]:
    """
    Sorts all ducts and blocks geographically starting from the fan (if any) or the leftmost entity,
    using a nearest-neighbor chain routing algorithm with a distance threshold (in mm).
    Returns a single list of merged entities in topological order.
    Each returned dict has an extra key 'entity_type': 'duct' or 'block'.
    """
    import math

    remaining_ducts = [dict(d, entity_type="duct") for d in ducts]
    remaining_blocks = [dict(b, entity_type="block") for b in blocks]

    sorted_entities = []

    # Helper to compute distance between two coords
    def get_dist(p1, p2):
        if not p1 or not p2:
            return 9999999.0
        return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

    current_pos = None

    while remaining_ducts or remaining_blocks:
        # If no current position, select a new starting entity
        if current_pos is None:
            start_entity = None
            
            # 1. Look for a Fan/AHU/FCU block in remaining blocks to act as start
            for b in remaining_blocks:
                name_lower = b.get("name", "").lower()
                if any(x in name_lower for x in ["quat", "fan", "ahu", "fcu"]):
                    start_entity = b
                    break
            
            # 2. If no fan block, choose the leftmost entity (minimum X coord)
            if not start_entity:
                min_x = 999999999.0
                
                # Check blocks
                for b in remaining_blocks:
                    pos = b.get("pos")
                    if pos and pos[0] < min_x:
                        min_x = pos[0]
                        start_entity = b
                
                # Check ducts
                for d in remaining_ducts:
                    start_pt = d.get("start")
                    end_pt = d.get("end")
                    if start_pt and start_pt[0] < min_x:
                        min_x = start_pt[0]
                        start_entity = d
                    if end_pt and end_pt[0] < min_x:
                        min_x = end_pt[0]
                        start_entity = d
                        
            # If still nothing, grab whatever is left
            if not start_entity:
                if remaining_blocks:
                    start_entity = remaining_blocks[0]
                elif remaining_ducts:
                    start_entity = remaining_ducts[0]
                else:
                    break

            # Add start entity and set current_pos
            sorted_entities.append(start_entity)
            if start_entity["entity_type"] == "block":
                remaining_blocks.remove(start_entity)
                current_pos = start_entity.get("pos", (0.0, 0.0))
            else:
                remaining_ducts.remove(start_entity)
                # Walk the duct from left to right endpoint
                pt_start = start_entity.get("start", (0.0, 0.0))
                pt_end = start_entity.get("end", (0.0, 0.0))
                if pt_start[0] < pt_end[0]:
                    current_pos = pt_end
                else:
                    current_pos = pt_start
            continue

        # Find closest remaining entity to current_pos
        closest_entity = None
        min_d = 999999999.0
        is_duct_start = True # if duct, did we connect at its 'start'?

        # Check blocks
        for b in remaining_blocks:
            pos = b.get("pos")
            if pos:
                d = get_dist(pos, current_pos)
                if d < min_d:
                    min_d = d
                    closest_entity = b

        # Check ducts
        for d in remaining_ducts:
            pt_start = d.get("start")
            pt_end = d.get("end")
            if pt_start and pt_end:
                d_start = get_dist(pt_start, current_pos)
                d_end = get_dist(pt_end, current_pos)
                if d_start < min_d or d_end < min_d:
                    if d_start <= d_end:
                        min_d = d_start
                        closest_entity = d
                        is_duct_start = True
                    else:
                        min_d = d_end
                        closest_entity = d
                        is_duct_start = False

        # If the closest entity is within threshold, append to chain
        if min_d < threshold:
            sorted_entities.append(closest_entity)
            if closest_entity["entity_type"] == "block":
                remaining_blocks.remove(closest_entity)
                current_pos = closest_entity.get("pos", (0.0, 0.0))
            else:
                remaining_ducts.remove(closest_entity)
                # Walk the duct: enter at the closest end, exit at the opposite end!
                if is_duct_start:
                    current_pos = closest_entity.get("end", (0.0, 0.0))
                else:
                    current_pos = closest_entity.get("start", (0.0, 0.0))
        else:
            # Beyond threshold, break current chain and start a new one
            current_pos = None

    return sorted_entities
