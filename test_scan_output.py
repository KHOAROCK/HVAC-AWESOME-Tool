"""
test_scan_output.py -- v4: Match sat voi bang tham khao thuc te
Chay: python -X utf8 test_scan_output.py
"""
import sys, os, json, math, re, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from data.experience_tables import Q_POINTS, SUPPLY_FITTING_PA, FIXED_LOSSES, SYSTEM_FITTING_MAP
    HAS_TABLE = True
except Exception as e:
    HAS_TABLE = False
    print(f"[WARN] {e}")

def get_system_by_layer(layer: str) -> str:
    layer_lower = str(layer).lower()
    if "fresh" in layer_lower or "fad" in layer_lower:
        return "fresh"
    if "supply" in layer_lower or "sad" in layer_lower:
        return "supply"
    if "return" in layer_lower or "rad" in layer_lower:
        return "return"
    if "exhaust" in layer_lower or "ead" in layer_lower:
        return "exhaust"
    return "supply"

def lookup_pa(key, q=756.0, system="supply"):
    if not HAS_TABLE: return None
    if key in FIXED_LOSSES: return FIXED_LOSSES[key]
    table = SYSTEM_FITTING_MAP.get(system, SUPPLY_FITTING_PA)
    if key not in table: return None
    pa_vals = table[key]
    q = max(Q_POINTS[0], min(Q_POINTS[-1], q))
    for i in range(len(Q_POINTS)-1):
        q0, q1 = Q_POINTS[i], Q_POINTS[i+1]
        if q0 <= q <= q1:
            p0, p1 = pa_vals[i], pa_vals[i+1]
            if p0 is None or p1 is None: return None
            return p0 + (p1-p0)*(q-q0)/(q1-q0)
    return pa_vals[-1]

# ── Regex ──
RECT_PAT = re.compile(r'(\d{2,4})\s*[xX]\s*(\d{2,4})')
CIRC_PAT = re.compile(r'(?:[dDØø]|%%[cC])\s*(\d{2,4})')
FAD_PAT  = re.compile(r'^FAD\s+(\d{3,4})[xX](\d{3,4})', re.IGNORECASE)

# ── ITEM TEXT RULES ──────────────────────────────────────────
# (keyword_in_lower, item_key, label_vn, qty)
# qty = -1 → tu dong tinh theo BBox hoac chieu dai
ITEM_TEXT_RULES = [
    ("louver",     "louver_tuoi_filter", "Louver tuoi + Filter",          1),
    ("fal +",      "louver_tuoi_filter", "FAL + Filter",                  1),
    ("tieu am",    "tieu_am_chuan_05m",  "Tieu am chuan 0.5m",           -1),  # -1 = tinh tu BBox
    ("silencer",   "tieu_am_chuan_05m",  "Tieu am (Silencer)",           -1),
    ("vuong tron", "giam_size",          "Vuong -> Tron (Sq-to-Round)",   1),
    ("got giay",   "got_giay_nhanh",     "Got giay - huong ong nhanh",    1),
    ("ba nga",     "ba_nga_nhanh",       "Ba nga - huong ong nhanh",      1),
    ("chac ba",    "chac_ba",            "Chac ba",                       1),
]

def classify_text(text):
    t = text.lower().strip()
    m_fad = FAD_PAT.match(text)
    if m_fad:
        a, b = float(m_fad.group(1)), float(m_fad.group(2))
        return 'SIZE', '', '', 1, max(a,b), min(a,b), 0.0
    for kw, key, label, qty in ITEM_TEXT_RULES:
        if kw in t:
            m = RECT_PAT.search(text)
            w, h, d = 0.0, 0.0, 0.0
            if m:
                a, b = float(m.group(1)), float(m.group(2))
                w, h = max(a,b), min(a,b)
            kind = 'ITEM+SIZE' if w > 0 else 'ITEM'
            return kind, key, label, qty, w, h, d
    m = RECT_PAT.search(text)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        return 'SIZE', '', '', 1, max(a,b), min(a,b), 0.0
    m = CIRC_PAT.search(text)
    if m:
        return 'SIZE', '', '', 1, 0.0, 0.0, float(m.group(1))
    return 'INFO', '', '', 1, 0.0, 0.0, 0.0

def clean_mtext(t):
    if not t: return ""
    t = re.sub(r'\\f[^;]+;','',t)
    t = re.sub(r'[{}]','',t)
    t = re.sub(r'\\[A-Za-z0-9]+;','',t)
    t = re.sub(r'\\[A-Za-z]',' ',t)
    return ' '.join(t.split())

def dist2d(a,b):
    return math.sqrt((a[0]-b[0])**2+(a[1]-b[1])**2)

# ── BLOCK → ky thuat ──
BLOCK_KW = [
    ("quat",     "fan_axial",         "Quat (Fan/AHU)"),
    ("fan",      "fan_axial",         "Quat (Fan)"),
    ("khung",    "tieu_am_chuan_05m", "Hop tieu am (block Khung)"),
    ("silencer", "tieu_am_chuan_05m", "Hop tieu am (Silencer block)"),
    ("vcd",      "vcd_tron_80",       "VCD tron mo 80%"),   # FIX: tron, khong phai vuong
    ("damper",   "vcd_vuong_100",     "VCD vuong"),
    ("louver",   "louver_tuoi_filter","Louver + Filter"),
    ("mt5",      "mieng_gio_obd",     "Mieng gio MT5 + OBD"),
    ("diff",     "mieng_gio_obd",     "Diffuser + OBD"),
    ("grille",   "mieng_gio_obd",     "Grille + OBD"),
    ("eaf",      "fan_axial",         "EAF Fan"),
    ("faf",      "fan_axial",         "FAF Fan"),
]

def match_block(name):
    n = name.lower()
    for kw, key, label in BLOCK_KW:
        if kw in n:
            return key, label
    return "unknown", f"Unknown: {name}"

# ── Polyline classifier ──
def classify_poly(n_pts, closed, pts):
    if n_pts > 10: return "FLEX"
    if not closed and n_pts == 5: return "BOOT"
    if closed and n_pts == 4:
        if len(pts) >= 4:
            d0=dist2d(pts[0],pts[1]); d2=dist2d(pts[2],pts[3])
            d1=dist2d(pts[1],pts[2]); d3=dist2d(pts[3],pts[0])
            # TRANSITION: hai cap canh doi nhau khac nhau ro rang (>10mm)
            if abs(d0-d2) > 10.0 or abs(d1-d3) > 10.0:
                return "TRANSITION"
        return "RECT_DUCT"
    if closed and n_pts == 5: return "ELBOW"
    if not closed and n_pts == 2: return "ROUND_DUCT"
    return "RECT_DUCT"

POLY_INFO = {
    "RECT_DUCT":  ("straight_duct",   "Ong thang"),
    "ELBOW":      ("co_90_bk_cong",   "Co 90 ban kinh cong"),
    "FLEX":       ("ong_mem_pa_per_m", "Ong mem (Flex Duct)"),
    "TRANSITION": ("giam_size",        "Giam size"),   # default, se refine them
    "ROUND_DUCT": ("straight_duct",    "Ong thang tron"),
    "BOOT":       ("got_giay_nhanh",   "Got giay - nhanh"),
}

# ── Estimate tiêu âm qty from silencer BBox height ──
def estimate_silencer_qty(dim_long_mm):
    """
    Module hop tieu am ~1476mm. 2952mm -> 2 hop.
    """
    if dim_long_mm >= 2400: return 2
    return 1

# ═══════════════════════════════════════════════════════
print("="*65)
print("  AutoCAD Scan v4 — Duct Engineering Classifier")
print("="*65)

try:
    import win32com.client
    acad = win32com.client.GetActiveObject("AutoCAD.Application")
    doc  = acad.ActiveDocument
    print(f"[OK] AutoCAD: {doc.Name}")
except Exception as e:
    print(f"[ERR] {e}"); sys.exit(1)

handles = []
try:
    try:    sel = doc.PickFirstSelectionSet
    except: sel = None
    if not sel or sel.Count == 0:
        sel = doc.ActiveSelectionSet
    if sel and sel.Count > 0:
        print(f"[OK] Selection: {sel.Count} objects")
        for i in range(sel.Count):
            try:
                h = getattr(sel.Item(i),"Handle",None)
                if h: handles.append(h)
            except: pass
    else:
        ms = doc.ModelSpace; n = ms.Count
        print(f"[WARN] Selection empty → last {min(80,n)} entities")
        for i in range(max(0,n-80),n):
            try:
                h = getattr(ms.Item(i),"Handle",None)
                if h: handles.append(h)
            except: pass
except Exception as e:
    print(f"[ERR] {e}")
if not handles:
    print("[WARN] No handles"); sys.exit(0)

# ── Scan ──
raw_texts, raw_blocks, raw_polys, raw_hatches = [], [], [], []
errors = 0

for h in handles:
    try:
        obj   = doc.HandleToObject(h)
        oname = getattr(obj,"ObjectName","")
        layer = getattr(obj,"Layer","?")

        if oname in ("AcDbMText","AcDbText"):
            text = clean_mtext(getattr(obj,"TextString",""))
            pos  = getattr(obj,"InsertionPoint",(0,0,0))
            raw_texts.append({"h":h,"text":text,"pos":(pos[0],pos[1]),"layer":layer})

        elif oname == "AcDbBlockReference":
            name = getattr(obj,"EffectiveName",getattr(obj,"Name","?"))
            pos  = getattr(obj,"InsertionPoint",(0,0,0))
            bw=bh=0; cx,cy=pos[0],pos[1]
            try:
                mn,mx = obj.GetBoundingBox()
                bw=abs(mx[0]-mn[0]); bh=abs(mx[1]-mn[1])
                cx=(mn[0]+mx[0])/2; cy=(mn[1]+mx[1])/2
            except: pass
            attrs = {}
            try:
                if getattr(obj,"HasAttributes",False):
                    for a in obj.GetAttributes(): attrs[a.TagString]=a.TextString
            except: pass
            raw_blocks.append({"h":h,"name":name,"layer":layer,
                                "pos":(cx,cy),"bw":bw,"bh":bh,"attrs":attrs})

        elif oname in ("AcDbPolyline","AcDb2dPolyline"):
            coords = list(getattr(obj,"Coordinates",[]))
            length = getattr(obj,"Length",0.0)
            closed = getattr(obj,"Closed",False)
            pts    = [(coords[i],coords[i+1]) for i in range(0,len(coords),2)]
            raw_polys.append({"h":h,"layer":layer,"length_mm":length,
                               "n_pts":len(pts),"closed":closed,"pts":pts})

        elif oname == "AcDbHatch":
            try:
                mn,mx = obj.GetBoundingBox()
                bw=abs(mx[0]-mn[0]); bh=abs(mx[1]-mn[1])
                raw_hatches.append({"h":h,"layer":layer,"bw":bw,"bh":bh,
                                     "pos":((mn[0]+mx[0])/2,(mn[1]+mx[1])/2)})
            except: pass
    except: errors+=1

# ── In debug texts ──
print(f"\n--- DEBUG TEXTS ({len(raw_texts)}) ---")
for t in raw_texts:
    kind,key,lbl,qty,w,h,d = classify_text(t["text"])
    si = f"  [{w:.0f}x{h:.0f}]" if w>0 else (f"  [O{d:.0f}]" if d>0 else "")
    mk = {"ITEM+SIZE":"[ITEM+SZ]","ITEM":"[ITEM]   ","SIZE":"[SIZE]   "}.get(kind,"[INFO]   ")
    print(f"  {mk} \"{t['text'][:55]}\"{si}")
    if kind in ("ITEM","ITEM+SIZE"):
        print(f"    -> key={key}, qty={'auto' if qty==-1 else qty}")

print(f"\n--- DEBUG BLOCKS ({len(raw_blocks)}) ---")
for b in raw_blocks:
    k,lbl = match_block(b["name"])
    print(f"  [{b['name']:<20}] BBox={b['bw']:.0f}x{b['bh']:.0f}  -> {lbl}")

print(f"\n--- DEBUG HATCHES ({len(raw_hatches)}) ---")
for h in raw_hatches:
    dim_long = max(h['bw'],h['bh'])
    qty = estimate_silencer_qty(dim_long)
    print(f"  BBox={h['bw']:.0f}x{h['bh']:.0f} -> Tieu am x{qty} (dim_long={dim_long:.0f}mm)")

print(f"\n--- DEBUG POLYLINES ({len(raw_polys)}) ---")
for p in raw_polys:
    ptype = classify_poly(p["n_pts"],p["closed"],p["pts"])
    print(f"  [{p['h'][:6]}] {ptype:<12} n={p['n_pts']} closed={p['closed']} L={p['length_mm']/1000:.2f}m")

# ── Phan loai texts ──
item_texts, size_texts = [], []
for t in raw_texts:
    kind,key,lbl,qty,w,h,d = classify_text(t["text"])
    if kind == 'ITEM':
        item_texts.append({**t,"item_key":key,"label_vn":lbl,"qty":qty,"w":w,"h":h,"d":d})
    elif kind == 'ITEM+SIZE':
        item_texts.append({**t,"item_key":key,"label_vn":lbl,"qty":qty,"w":w,"h":h,"d":d})
        if w>0 or d>0: size_texts.append({**t,"w":w,"h":h,"d":d})
    elif kind == 'SIZE':
        size_texts.append({**t,"w":w,"h":h,"d":d})

print(f"\n[PHAN LOAI] ITEM={len(item_texts)}, SIZE={len(size_texts)}, Errors={errors}")

# ═══════════════════════════════════════════════════════
# TAO RESULTS
# ═══════════════════════════════════════════════════════
results = []
MATCH_RADIUS = 6000.0  # mm — tang len de bat label xa hon

# ── 1. ITEM TEXTS ──
for it in item_texts:
    qty = it["qty"]
    w_str = f"{it['w']:.0f}x{it['h']:.0f}mm" if it['w']>0 else (f"O{it['d']:.0f}mm" if it['d']>0 else "?")
    results.append({
        "ptype":"ITEM_TEXT","item_key":it["item_key"],"qty":qty,
        "label_vn":f"{it['label_vn']} ({w_str}) x{qty}",
        "size":w_str,"w_mm":it["w"],"h_mm":it["h"],"d_mm":it["d"],
        "length_m":0.0,"note":f"Text: \"{it['text'][:50]}\"","layer":it["layer"],
    })

# ── 2. HATCHES (tieu am) ──
for hatch in raw_hatches:
    bw=round(hatch["bw"]); bh=round(hatch["bh"])
    dim_long = max(bw,bh)
    qty = estimate_silencer_qty(dim_long)
    note_size = f"{'x' if bw>bh else ''}ha{bh:.0f}mm" if False else f"{bw}x{bh}mm"
    results.append({
        "ptype":"HATCH_SILENCER","item_key":"tieu_am_chuan_05m","qty":qty,
        "label_vn":f"Hop tieu am (Silencer) x{qty} [hatch {bw}x{bh}mm]",
        "size":f"{bw}x{bh}mm","w_mm":float(bw),"h_mm":float(bh),"d_mm":0.0,
        "length_m":round(dim_long/1000,2),"note":f"Layer={hatch['layer']} dim_long={dim_long:.0f}mm",
        "layer":hatch["layer"],
    })

# ── 3. BLOCKS ──
for b in raw_blocks:
    key,lbl = match_block(b["name"])
    bw=round(b["bw"]); bh=round(b["bh"])
    # Block "khung" = them 1 tieu am nua (neu chua co trong hatches)
    qty = 1
    if key == "tieu_am_chuan_05m":
        dim = max(bw,bh)
        qty = estimate_silencer_qty(dim)
    results.append({
        "ptype":"BLOCK","item_key":key,"qty":qty,
        "label_vn":f"{lbl} [{b['name']}]" + (f" x{qty}" if qty>1 else ""),
        "size":f"{bw}x{bh}mm" if bw>0 else "—",
        "w_mm":float(bw),"h_mm":float(bh),"d_mm":0.0,
        "length_m":0.0,"note":f"attrs={b['attrs']}" if b["attrs"] else "",
        "layer":b["layer"],
    })

# ── 4. POLYLINES ──
for p in raw_polys:
    pts   = p["pts"]
    ptype = classify_poly(p["n_pts"],p["closed"],pts)

    # Chieu dai
    if ptype=="FLEX" and len(pts)>=2:
        length_m = round(dist2d(pts[0],pts[-1])/1000,2)
        note_len = f"(thang={length_m}m path={p['length_mm']/1000:.2f}m)"
    else:
        length_m = round(p["length_mm"]/1000,2)
        note_len = ""

    # Tim size chi tu SIZE_TEXTS (khong dung item_texts)
    if pts:
        cx = sum(pt[0] for pt in pts)/len(pts)
        cy = sum(pt[1] for pt in pts)/len(pts)
    else:
        cx,cy = 0,0

    bw=bh=bd=0.0; best_txt=""; best_dist=MATCH_RADIUS
    for st in size_texts:
        d = dist2d((cx,cy), st["pos"])
        if d < best_dist:
            best_dist=d; best_txt=st["text"]
            bw,bh,bd = st["w"],st["h"],st["d"]

    # Refine TRANSITION: neu co ca rect size va circular size -> vuong-tron
    # Neu chi co rect size -> giam size (thu hep ong chu nhat)
    key, base_lbl = POLY_INFO.get(ptype, ("straight_duct","Ong thang"))
    if ptype == "TRANSITION":
        if bd > 0:
            # Mot dau la tron, mot dau la vuong
            base_lbl = "Vuong -> Tron (Sq-to-Round)"
            key      = "giam_size"
        elif length_m < 2.0:
            # Chuyen tiep ngan: kha nang cao la vuong-tron hoac giam size
            base_lbl = "Giam size / Chuyen tiep"
            key      = "giam_size"
        else:
            base_lbl = "Giam size (ong dai)"
            key      = "giam_size"

    if bw>0:   size_str = f"{bw:.0f}x{bh:.0f}mm"
    elif bd>0: size_str = f"O{bd:.0f}mm"
    else:      size_str = "???"

    ar_warn = ""
    if bw>0 and bh>0 and bw/bh>4.0:
        ar_warn = f" [AR={bw/bh:.1f}!]"

    note = note_len
    if best_txt:
        note += f" label:\"{best_txt[:25]}\" @{best_dist:.0f}mm"
    elif size_str == "???":
        note += " [MISSING LABEL - can nhap tay]"

    results.append({
        "ptype":ptype,"item_key":key,"qty":1,
        "label_vn":f"{base_lbl} {size_str}{ar_warn}",
        "size":size_str,"w_mm":bw,"h_mm":bh,"d_mm":bd,
        "length_m":length_m,"note":note,"layer":p["layer"],
    })

# ═══════════════════════════════════════════════════════
# IN KET QUA THEO BANG THAM KHAO
# ═══════════════════════════════════════════════════════
Q_DEMO = 756.0  # m3/h tam tinh

ORDER = {"ITEM_TEXT":0,"BLOCK":1,"HATCH_SILENCER":2,
         "RECT_DUCT":3,"ELBOW":4,"TRANSITION":5,"FLEX":6,"ROUND_DUCT":7}

print(f"\n{'='*72}")
print(f"  BANG KET QUA (Q_demo={Q_DEMO} m3/h)")
print(f"  Tham khao: Louver(x1) | Tieu am(x2?) | Co90(x1) | VCD tron | Ong mem")
print(f"{'='*72}")
print(f"{'#':<4} {'Loai':<13} {'Mo ta':<38} {'Size':<14} {'L(m)':<6} {'Pa*'}")
print("-"*72)

total_pa = 0.0
for i, r in enumerate(sorted(results, key=lambda x: ORDER.get(x["ptype"],9))):
    q   = r.get("q_m3h", Q_DEMO)
    key = r["item_key"]
    qty = r.get("qty",1)
    pa  = lookup_pa(key, Q_DEMO)
    if pa is None:
        pa_str="N/A"; pa_val=0.0
    elif key in ("ong_mem_pa_per_m","straight_duct"):
        pa_val = pa * r["length_m"] * qty
        pa_str = f"{pa_val:.2f}Pa"
    else:
        pa_val = pa * qty
        pa_str = f"{pa_val:.2f}Pa"
    total_pa += pa_val

    ptype_s = r["ptype"][:12]
    label_s = r["label_vn"][:37]
    print(f"{i+1:<4} {ptype_s:<13} {label_s:<38} {r['size']:<14} {r['length_m']:<6.2f} {pa_str}")
    if r.get("note"):
        print(f"       >> {r['note'][:68]}")

print("-"*72)
print(f"  Tong ton that uoc tinh Q={Q_DEMO}m3/h: {total_pa:.2f} Pa")
print(f"\n  >> Mo ta Expected (bang tham khao nguoi dung):")
print(f"     S1-1  Ong thang                L~30.3m   -> Friction")
print(f"     S1-2  Tieu am chuan 0.5m  x2             -> Local ~31.68 Pa")
print(f"     S1-3  Vuong -> Tron (Q=4560)              -> Local ~2 Pa")
print(f"     S1-4  Giam size (Q=3024)                  -> Local ~1 Pa")
print(f"     S1-5  Giam size (Q=2294)                  -> Local ~1 Pa")
print(f"     S1-6  Got giay - nhanh (Q=2294)           -> Local ~12.59 Pa")
print(f"     S1-7  Co 90 ban kinh cong (Q=756)         -> Local ~2.05 Pa")
print(f"     S1-8  VCD tron mo 80% (Q=756)             -> Local ~15 Pa")
print(f"     S1-9  Vuong -> Tron (Q=756)               -> Local ~1 Pa")
print(f"     S1-10 Louver tuoi + Filter (Q=4560) x1    -> Local ~25 Pa")
print(f"     S1-11 Ong mem (Q=756) L=0.38m             -> Local ~1.71 Pa")
print(f"\n  [DONE]")
