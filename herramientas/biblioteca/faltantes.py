"""Busca en los dibujos las posiciones que el OCR no encontró.
Usa como plantilla los números que sí se encontraron (misma tipografía del fabricante) y
confirma cada candidato con Tesseract. Modo prueba: --validar oculta posiciones ya conocidas
y mide cuántas recupera en el lugar correcto."""
import json, sys, collections, subprocess, os, tempfile
import numpy as np, cv2

DATA, IMG = sys.argv[1], sys.argv[2]
VALIDAR = "--validar" in sys.argv
D = json.load(open(DATA, encoding="utf-8"))

def gris(src):
    im = cv2.imread(os.path.join(IMG, src), cv2.IMREAD_GRAYSCALE)
    return im

def px(b, W, H):
    return [b[0] * W / 100, b[1] * H / 100, b[2] * W / 100, b[3] * H / 100]

def comps(crop):
    _, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
    h, w = crop.shape
    out = []
    for i in range(1, n):
        x, y, cw, ch, a = st[i]
        if a < 3: continue
        if x == 0 or y == 0 or x + cw >= w or y + ch >= h: continue
        out.append((x, y, cw, ch, (lab[y:y + ch, x:x + cw] == i)))
    return sorted(out, key=lambda c: c[0])

# 1) glifos por máquina a partir de las etiquetas encontradas
glifos = collections.defaultdict(lambda: collections.defaultdict(list))
alto_img = {}
for m in D["maqs"]:
    for g in m["grupos"]:
        for l in g["lams"]:
            for im in l["imgs"]:
                G = gris(im["src"]); H, W = G.shape
                uso = collections.Counter(tuple(b) for bs in im["p"].values() for b in bs)
                hs = []
                for pos, bs in im["p"].items():
                    if not pos.isdigit(): continue
                    for b in bs:
                        if uso[tuple(b)] > 1: continue
                        x, y, w, h = px(b, W, H)
                        x0, y0 = max(0, int(x) - 2), max(0, int(y) - 2)
                        cr = G[y0:int(y + h) + 3, x0:int(x + w) + 3]
                        if cr.size == 0: continue
                        cs = comps(cr)
                        if len(cs) != len(pos): continue
                        alts = [c[3] for c in cs]
                        if max(alts) > 1.35 * min(alts) or max(alts) < 6: continue
                        for ch, c in zip(pos, cs):
                            glifos[m["id"]][ch].append(c[4].astype(np.uint8))
                        hs += alts
                if hs: alto_img[im["src"]] = float(np.median(hs))
alto_maq = {}
for mid, gl in glifos.items():
    a = [x.shape[0] for v in gl.values() for x in v]
    alto_maq[mid] = float(np.median(a)) if a else None

def glifo(mid, ch, H):
    L = glifos[mid].get(ch) or [x for k in glifos for x in glifos[k].get(ch, [])]
    if not L: return None
    L = sorted(L, key=lambda a: abs(a.shape[0] - H))[:7]
    hs = [a.shape[0] for a in L]
    a = L[int(np.argsort(hs)[len(hs) // 2])]
    w = max(1, round(a.shape[1] * H / a.shape[0]))
    return cv2.resize(a.astype(np.float32), (w, int(round(H))), interpolation=cv2.INTER_AREA)

def plantilla(mid, s, H):
    gs = [glifo(mid, ch, H) for ch in s]
    if any(g is None for g in gs): return None
    gap = max(1, round(0.16 * H))
    Wt = sum(g.shape[1] for g in gs) + gap * (len(gs) - 1) + 4
    T = np.zeros((int(round(H)) + 4, Wt), np.float32); x = 2
    for g in gs:
        T[2:2 + g.shape[0], x:x + g.shape[1]] = np.maximum(T[2:2 + g.shape[0], x:x + g.shape[1]], g); x += g.shape[1] + gap
    T = 255 - np.clip(T, 0, 1) * 255
    return cv2.GaussianBlur(T, (3, 3), 0.6).astype(np.uint8)

def ocr(cr):
    big = cv2.resize(cr, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    big = cv2.copyMakeBorder(big, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    f = tempfile.NamedTemporaryFile(suffix=".png", delete=False); cv2.imwrite(f.name, big)
    r = set()
    for psm in ("7", "8"):
        o = subprocess.run(["tesseract", f.name, "-", "--psm", psm, "-c", "tessedit_char_whitelist=0123456789"],
                           capture_output=True, text=True).stdout.strip().replace(" ", "")
        if o: r.add(o)
    os.unlink(f.name)
    return r

def buscar(mid, src, s, ocupado):
    G = gris(src); Hh, W = G.shape
    H = alto_img.get(src) or alto_maq.get(mid)
    if not H: return None
    mejores = []
    for k in (0.9, 1.0, 1.1):
        T = plantilla(mid, s, H * k)
        if T is None or T.shape[0] >= Hh or T.shape[1] >= W: continue
        R = cv2.matchTemplate(G, T, cv2.TM_CCOEFF_NORMED)
        R2 = R.copy()
        for _ in range(6):
            _, v, _, (x, y) = cv2.minMaxLoc(R2)
            if v < 0.45: break
            mejores.append((v, x, y, T.shape[1], T.shape[0]))
            R2[max(0, y - T.shape[0]):y + T.shape[0], max(0, x - T.shape[1]):x + T.shape[1]] = -1
    cand = []
    for v, x, y, w, h in sorted(mejores, reverse=True):
        cx, cy = x + w / 2, y + h / 2
        if any(ox - 2 <= cx <= ox + ow + 2 and oy - 2 <= cy <= oy + oh + 2 for ox, oy, ow, oh in ocupado): continue
        if any(abs(cx - c[1] - c[3] / 2) < w and abs(cy - c[2] - c[4] / 2) < h for c in cand): continue
        cand.append((v, x, y, w, h))
    for v, x, y, w, h in cand[:4]:
        m = max(2, int(0.25 * h))
        cr = G[max(0, y - m):y + h + m, max(0, x - m):x + w + m]
        lee = ocr(cr)
        if s in lee and v >= 0.55:
            seg = cand[1][0] if len(cand) > 1 else 0
            return dict(v=round(float(v), 3), seg=round(float(seg), 3), box=[x + 1, y + 1, w - 2, h - 2], lee=sorted(lee))
    return None

res, prueba = [], collections.Counter(); VS = []
for m in D["maqs"]:
    for g in m["grupos"]:
        for li, l in enumerate(g["lams"]):
            pos = sorted(set(p[0] for p in l["pz"] if p[0].isdigit()), key=int)
            for im in l["imgs"]:
                Hh, W = gris(im["src"]).shape
                cajas = {k: [px(b, W, Hh) for b in v] for k, v in im["p"].items()}
                if VALIDAR:
                    for s in [k for k in im["p"] if k.isdigit()][:4]:
                        ocup = [b for k, bs in cajas.items() if k != s for b in bs]
                        r = buscar(m["id"], im["src"], s, ocup); prueba["n"] += 1
                        if not r: continue
                        x, y, w, h = r["box"]; cx, cy = x + w / 2, y + h / 2
                        ok = any(bx - 3 <= cx <= bx + bw + 3 and by - 3 <= cy <= by + bh + 3 for bx, by, bw, bh in cajas[s])
                        prueba["bien" if ok else "mal"] += 1; VS.append((r["v"], r["seg"], ok, len(s)))
                    continue
            if VALIDAR: continue
            hall = set(k for im in l["imgs"] for k in im["p"])
            for s in pos:
                if s in hall: continue
                for im in l["imgs"]:
                    Hh, W = gris(im["src"]).shape
                    ocup = [px(b, W, Hh) for bs in im["p"].values() for b in bs]
                    r = buscar(m["id"], im["src"], s, ocup)
                    if r:
                        x, y, w, h = r["box"]
                        r.update(maq=m["id"], grupo=g["id"], lam=li, src=im["src"], pos=s,
                                 pct=[round(x * 100 / W, 2), round(y * 100 / Hh, 2), round(w * 100 / W, 2), round(h * 100 / Hh, 2)])
                        res.append(r); break
if VALIDAR:
    print(dict(prueba)); json.dump(VS, open("/tmp/vs.json","w"))
else:
    json.dump(res, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
    print(len(res), "encontradas")
