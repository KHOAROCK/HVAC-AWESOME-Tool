"""
test_mcp_combined.py -- Ket hop win32com (doc selection) + MCP entity.get (chi tiet entity)
Chay: python -X utf8 test_mcp_combined.py

Yeu cau:
  1. AutoCAD mo ban ve, da chon (quet) cac entities
  2. LISP da duoc load: (load "D:/01.ANTIGRAVITY_SKILLS/.../mcp_dispatch.lsp")
     Neu chua load LISP → fallback sang win32com only (v4 mode)

So sanh win32com vs MCP cho cung 1 entity:
  - win32com: doc raw geometry (Coordinates, Length, ObjectName, ...)
  - MCP entity.get: doc enriched info (type_name, area, centroid, HVAC data, ...)
"""
import sys, os, json, math, re, io, time, uuid, requests
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# ── MCP IPC config ────────────────────────────────────
IPC_DIR  = Path("C:/temp")
MCP_PORT = 8765  # default autocad-mcp server port

def mcp_call_http(tool: str, operation: str, **kwargs) -> dict:
    """Goi MCP tool qua HTTP REST (neu MCP server dang chay)"""
    try:
        url = f"http://localhost:{MCP_PORT}/tools/{tool}"
        payload = {"operation": operation, **kwargs}
        r = requests.post(url, json=payload, timeout=10)
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def mcp_call_ipc(command: str, params: dict, timeout=10.0) -> dict:
    """
    Goi MCP truc tiep qua File IPC (khong can HTTP server).
    Python ghi cmd file → AutoCAD LISP doc → ghi result file → Python doc.
    """
    IPC_DIR.mkdir(parents=True, exist_ok=True)
    req_id   = uuid.uuid4().hex[:12]
    cmd_file = IPC_DIR / f"autocad_mcp_cmd_{req_id}.json"
    res_file = IPC_DIR / f"autocad_mcp_result_{req_id}.json"
    tmp_file = cmd_file.with_suffix(".tmp")

    payload = {"request_id": req_id, "command": command,
                "params": {k:v for k,v in params.items() if v is not None},
                "ts": time.time()}
    tmp_file.write_text(json.dumps(payload), encoding="utf-8")
    tmp_file.rename(cmd_file)

    # Kich hoat LISP dispatch bang cach send keystroke qua SendMessage
    # (autocad-mcp backend tu lam, o day minh phai tu gui)
    try:
        import win32api, win32con, win32gui
        hwnd = None
        def cb(h, r):
            if win32gui.IsWindowVisible(h):
                t = win32gui.GetWindowText(h).lower()
                if "autocad" in t and (".dwg" in t or "drawing" in t):
                    r.append(h)
            return True
        wins = []
        win32gui.EnumWindows(cb, wins)
        if wins:
            hwnd = wins[0]
            # Tim command line edit control
            def find_edit(h, r):
                cls = win32gui.GetClassName(h)
                if cls in ("AfxControlBar", "EDIT", "AfxWnd42u"):
                    r.append(h)
                return True
            edits = []
            win32gui.EnumChildWindows(hwnd, find_edit, edits)
            # Send command string to AutoCAD
            cmd_str = "(c:mcp-dispatch)\r"
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.15)
            import win32com.client
            shell = win32com.client.Dispatch("WScript.Shell")
            shell.SendKeys("(c:mcp-dispatch)\r", 0)
    except Exception as e:
        pass

    # Poll for result
    deadline = time.time() + timeout
    while time.time() < deadline:
        if res_file.exists():
            try:
                data = json.loads(res_file.read_text(encoding="utf-8"))
                res_file.unlink(missing_ok=True)
                return data
            except: pass
        time.sleep(0.15)
    cmd_file.unlink(missing_ok=True)
    return {"error": f"IPC timeout after {timeout}s - LISP may not be loaded"}

# ── Kết nối AutoCAD COM ──────────────────────────────
print("="*65)
print("  AutoCAD MCP Combined Test — win32com + MCP IPC")
print("="*65)

try:
    import win32com.client
    acad = win32com.client.GetActiveObject("AutoCAD.Application")
    doc  = acad.ActiveDocument
    print(f"[COM OK] AutoCAD: {doc.Name}")
except Exception as e:
    print(f"[ERR] {e}"); sys.exit(1)

# ── Test IPC ping ────────────────────────────────────
print("\n[1] Test MCP IPC ping...")
ping_result = mcp_call_ipc("ping", {}, timeout=5.0)
if "error" in ping_result:
    MCP_AVAILABLE = False
    print(f"    [WARN] MCP IPC not available: {ping_result['error']}")
    print(f"    >> Ban can load LISP vao AutoCAD truoc:")
    print(f"       (load \"D:/01.ANTIGRAVITY_SKILLS/05_MEP/tools/autocad-mcp/lisp-code/mcp_dispatch.lsp\")")
    print(f"    >> Fallback: chi dung win32com")
else:
    MCP_AVAILABLE = True
    print(f"    [OK] MCP IPC working: {ping_result}")

# ── Lay selection qua COM ────────────────────────────
print("\n[2] Reading selection via win32com...")
handles = []
try:
    try:    sel = doc.PickFirstSelectionSet
    except: sel = None
    if not sel or sel.Count == 0:
        sel = doc.ActiveSelectionSet
    if sel and sel.Count > 0:
        print(f"    [OK] Selection: {sel.Count} objects")
        for i in range(sel.Count):
            try:
                h = getattr(sel.Item(i),"Handle",None)
                if h: handles.append(h)
            except: pass
    else:
        ms = doc.ModelSpace; n = ms.Count
        print(f"    [WARN] Selection empty → last {min(60,n)} entities")
        for i in range(max(0,n-60),n):
            try:
                h = getattr(ms.Item(i),"Handle",None)
                if h: handles.append(h)
            except: pass
except Exception as e:
    print(f"    [ERR] {e}")

print(f"    Total handles: {len(handles)}")

# ── Compare: COM vs MCP cho tung handle ──────────────
print("\n[3] Compare COM vs MCP per entity...")
print("="*65)

results_com = {}
results_mcp = {}

# ---- Batch scan COM ----
RECT_PAT = re.compile(r'(\d{2,4})[xX](\d{2,4})')
CIRC_PAT = re.compile(r'(?:[Dd]|%%[cC])\s*(\d{2,4})')

def clean_mtext(t):
    if not t: return ""
    t = re.sub(r'\\f[^;]+;','',t); t = re.sub(r'[{}]','',t)
    t = re.sub(r'\\[A-Za-z0-9]+;','',t); t = re.sub(r'\\[A-Za-z]',' ',t)
    return ' '.join(t.split())

for h in handles[:20]:  # Test 20 entities dau
    try:
        obj   = doc.HandleToObject(h)
        oname = getattr(obj,"ObjectName","")
        layer = getattr(obj,"Layer","?")
        info  = {"handle":h,"type":oname,"layer":layer}

        if oname in ("AcDbMText","AcDbText"):
            info["text"] = clean_mtext(getattr(obj,"TextString",""))
            pos = getattr(obj,"InsertionPoint",(0,0,0))
            info["pos"]  = (round(pos[0],1),round(pos[1],1))

        elif oname == "AcDbBlockReference":
            info["block_name"] = getattr(obj,"EffectiveName",getattr(obj,"Name","?"))
            try:
                mn,mx = obj.GetBoundingBox()
                info["bbox"] = f"{abs(mx[0]-mn[0]):.0f}x{abs(mx[1]-mn[1]):.0f}"
            except: pass
            info["has_attrs"] = getattr(obj,"HasAttributes",False)

        elif oname in ("AcDbPolyline","AcDb2dPolyline"):
            coords = list(getattr(obj,"Coordinates",[]))
            info["n_pts"]    = len(coords)//2
            info["closed"]   = getattr(obj,"Closed",False)
            info["length_m"] = round(getattr(obj,"Length",0)/1000,3)

        elif oname == "AcDbHatch":
            try:
                mn,mx = obj.GetBoundingBox()
                info["bbox"] = f"{abs(mx[0]-mn[0]):.0f}x{abs(mx[1]-mn[1]):.0f}"
            except: pass

        results_com[h] = info
    except: pass

# ---- Batch scan MCP (neu co) ----
if MCP_AVAILABLE:
    print("  MCP entity.get for each handle...")
    for h in list(results_com.keys())[:10]:  # test 10 truoc
        mcp_result = mcp_call_ipc("entity.get", {"entity_id": h}, timeout=8.0)
        results_mcp[h] = mcp_result
        time.sleep(0.05)

# ---- Print so sanh ----
print(f"\n{'─'*65}")
print(f"  {'Handle':<10} {'COM Type':<25} {'MCP Result'}")
print(f"{'─'*65}")

for h, com_info in results_com.items():
    com_type = com_info.get("type","?").replace("AcDb","")
    com_extra = ""
    if "text" in com_info:
        com_extra = f"text=\"{com_info['text'][:20]}\""
    elif "block_name" in com_info:
        com_extra = f"block={com_info['block_name']}"
    elif "length_m" in com_info:
        com_extra = f"L={com_info['length_m']}m n={com_info.get('n_pts','?')}"
    elif "bbox" in com_info:
        com_extra = f"bbox={com_info['bbox']}"

    mcp_extra = "N/A (LISP not loaded)"
    if h in results_mcp:
        mr = results_mcp[h]
        if "error" in mr:
            mcp_extra = f"ERR: {mr['error'][:40]}"
        elif isinstance(mr, dict):
            # Extract useful MCP fields
            payload = mr.get("payload", mr)
            t = payload.get("type_name", payload.get("type","?"))
            extra_fields = []
            for k in ("area","length","centroid","duct_w","duct_h","duct_dia"):
                if k in payload:
                    v = payload[k]
                    extra_fields.append(f"{k}={v}")
            mcp_extra = f"type={t} " + " ".join(extra_fields[:3])

    print(f"  {h:<10} {com_type+' '+com_extra[:23]:<30} {mcp_extra[:34]}")

print(f"{'─'*65}")

# ── Test entity.list theo layer ──────────────────────
if MCP_AVAILABLE:
    print("\n[4] Test MCP entity.list by HVAC layer...")
    for layer_kw in ["FRESH AIR DUCT", "SUPPLY AIR DUCT"]:
        result = mcp_call_ipc("entity.list", {"layer": f"*{layer_kw}*"}, timeout=8.0)
        if "error" not in result:
            payload = result.get("payload", result)
            entities = payload if isinstance(payload, list) else payload.get("entities",[])
            print(f"  Layer *{layer_kw}*: {len(entities)} entities via MCP")
            for e in entities[:5]:
                print(f"    [{e.get('handle','?')}] {e.get('type','?')} {e.get('layer','?')}")
        else:
            print(f"  Layer *{layer_kw}*: {result['error'][:60]}")
else:
    print("\n[4] MCP not available — skip entity.list test")
    print("    >> Load LISP va chay lai de xem ket qua MCP")

# ── Summary ──────────────────────────────────────────
print(f"\n{'='*65}")
print("  SUMMARY")
print(f"{'='*65}")
print(f"  win32com (COM): {len(results_com)} entities read  [ALWAYS WORKS]")
print(f"  MCP IPC:        {'Working ✓' if MCP_AVAILABLE else 'Not available (LISP not loaded)'}")
print()
if MCP_AVAILABLE:
    print("  MCP co the bo sung:")
    print("  - entity.get → area, centroid, duct classification")
    print("  - entity.list by layer → nhanh hon loop toan bo")
    print("  - HVAC metadata (duct_w, duct_h, etc.) neu LISP co support")
else:
    print("  De dung MCP, load LISP vao AutoCAD:")
    print("  (load \"D:/01.ANTIGRAVITY_SKILLS/05_MEP/tools/autocad-mcp/lisp-code/mcp_dispatch.lsp\")")
    print()
    print("  Hien tai win32com (v4) da cover ~90% use cases:")
    print("  - Doc selection set OK")
    print("  - Lay geometry (pts, length, bbox) OK")
    print("  - Doc text/mtext OK")
    print("  - Doc block name + attributes OK")
    print("  - Phan loai RECT/ELBOW/FLEX/TRANSITION OK")
print()
print("  [DONE]")
