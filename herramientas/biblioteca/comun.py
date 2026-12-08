"""Busca en los dibujos las posiciones que el OCR no encontró.
Usa como plantilla los números que sí se encontraron (misma tipografía del fabricante) y
confirma cada candidato con Tesseract. Modo prueba: --validar oculta posiciones ya conocidas
y mide cuántas recupera en el lugar correcto."""
import json, sys, collections, subprocess, os, tempfile
import numpy as np, cv2

DATA, IMG = sys.argv[1], sys.argv[2]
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

