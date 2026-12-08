"""Revisa las cajas de posición ya guardadas y marca las dudosas:
 - fragmento: la caja es un pedazo de un número más largo (otro dígito pegado al lado);
 - tamaño: altura fuera de 0.6–1.6 veces la altura típica de las etiquetas del dibujo;
 - plantilla: el número no se parece a los glifos del fabricante en ese lugar.
Uso: python limpieza.py despiece.json img/ salida.json"""
import json, sys, collections
import numpy as np, cv2
exec(open(__file__.replace("limpieza.py", "comun.py"), encoding="utf-8").read())

def score(mid, G, s, b, H):
    x, y, w, h = b
    best = -1
    for k in (0.85, 1.0, 1.15):
        T = plantilla(mid, s, H * k)
        if T is None: return None
        m = 4
        x0, y0 = max(0, int(x) - m - 2), max(0, int(y) - m - 2)
        reg = G[y0:int(y + h) + m + 3, x0:int(x + w) + m + T.shape[1]]
        if reg.shape[0] < T.shape[0] or reg.shape[1] < T.shape[1]: continue
        best = max(best, float(cv2.matchTemplate(reg, T, cv2.TM_CCOEFF_NORMED).max()))
    return best

def vecino(G, b, H):
    x, y, w, h = [int(round(v)) for v in b]
    m = int(0.9 * H)
    x0, y0 = max(0, x - m), max(0, y - 2)
    cr = G[y0:y + h + 3, x0:x + w + m]
    if cr.size == 0: return False
    _, bw = cv2.threshold(cr, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
    bx0, bx1 = x - x0, x - x0 + w
    for i in range(1, n):
        cx, cy, cw, ch, a = st[i]
        if a < 4 or not (0.65 * H <= ch <= 1.35 * H) or cw > 1.2 * H: continue
        if cx >= bx0 - 1 and cx + cw <= bx1 + 1: continue  # está dentro de la caja
        gap = cx - bx1 if cx >= bx1 else bx0 - (cx + cw)
        if -1 <= gap <= 0.45 * H: return True
    return False

out = []
for m in D["maqs"]:
    for gi, g in enumerate(m["grupos"]):
        for li, l in enumerate(g["lams"]):
            for im in l["imgs"]:
                G = gris(im["src"]); Hh, W = G.shape
                H = alto_img.get(im["src"]) or alto_maq.get(m["id"])
                if not H: continue
                todas = [(k, px(b, W, Hh), j) for k, bs in im["p"].items() for j, b in enumerate(bs)]
                for k, b, j in todas:
                    if not k.isdigit(): continue
                    motivo = []
                    # caja compartida o contenida en la de un número más largo que contiene a este
                    for k2, b2, _ in todas:
                        if k2 != k and len(k2) > len(k) and k in k2:
                            ix = max(0, min(b[0] + b[2], b2[0] + b2[2]) - max(b[0], b2[0])); iy = max(0, min(b[1] + b[3], b2[1] + b2[3]) - max(b[1], b2[1]))
                            if ix * iy >= 0.5 * b[2] * b[3]: motivo.append("dentro de " + k2)
                    if not (0.6 * H <= b[3] <= 1.6 * H): motivo.append("tamaño")
                    if vecino(G, b, H): motivo.append("fragmento")
                    sc = score(m["id"], G, k, b, H)
                    if sc is not None and sc < 0.5: motivo.append("plantilla %.2f" % sc)
                    if motivo:
                        out.append(dict(maq=m["id"], grupo=g["id"], lam=li, src=im["src"], pos=k, j=j, box=[round(v, 1) for v in b], H=H, sc=sc, motivo=motivo))
json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
c = collections.Counter(tuple(sorted(set(x.split(" ")[0] for x in o["motivo"]))) for o in out)
print(len(out), c.most_common())
