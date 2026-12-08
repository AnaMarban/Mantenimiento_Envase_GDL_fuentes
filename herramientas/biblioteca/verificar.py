"""Verifica cada caja de posición: se queda si Tesseract lee el número en ese lugar
o si la plantilla de glifos coincide; las cajas de tamaño anormal necesitan las dos."""
import json, sys
import numpy as np, cv2
exec(open(__file__.replace("verificar.py", "comun.py"), encoding="utf-8").read())
exec(open(__file__.replace("verificar.py", "limpieza.py"), encoding="utf-8").read().split("out = []")[0].split('exec(open(__file__')[0])
def score(mid, G, s, b, H):
    x, y, w, h = b; best = -1
    for k in (0.85, 1.0, 1.15):
        T = plantilla(mid, s, H * k)
        if T is None: return None
        m = 4; x0, y0 = max(0, int(x) - m - 2), max(0, int(y) - m - 2)
        reg = G[y0:int(y + h) + m + 3, x0:int(x + w) + m + T.shape[1]]
        if reg.shape[0] < T.shape[0] or reg.shape[1] < T.shape[1]: continue
        best = max(best, float(cv2.matchTemplate(reg, T, cv2.TM_CCOEFF_NORMED).max()))
    return best
quitar, n = [], 0
for m in D["maqs"]:
    for g in m["grupos"]:
        for li, l in enumerate(g["lams"]):
            for im in l["imgs"]:
                G = gris(im["src"]); Hh, W = G.shape
                H = alto_img.get(im["src"]) or alto_maq.get(m["id"])
                for k, bs in im["p"].items():
                    if not k.isdigit() or not H: continue
                    for j, b0 in enumerate(bs):
                        n += 1
                        x, y, w, h = px(b0, W, Hh)
                        mg = max(2, int(0.3 * H))
                        cr = G[max(0, int(y) - mg):int(y + h) + mg, max(0, int(x) - mg):int(x + w) + mg]
                        lee = ocr(cr) if cr.size else set()
                        sc = score(m["id"], G, k, (x, y, w, h), H)
                        normal = 0.6 * H <= h <= 1.6 * H
                        ok = (k in lee or (sc is not None and sc >= 0.6)) if normal else (k in lee and (sc or 0) >= 0.5)
                        if not ok:
                            quitar.append(dict(maq=m["id"], grupo=g["id"], lam=li, src=im["src"], pos=k, b=b0, lee=sorted(lee), sc=sc, H=H, box=[x, y, w, h]))
json.dump(quitar, open(sys.argv[3], "w"), ensure_ascii=False)
print(n, "cajas revisadas;", len(quitar), "por quitar")
