"""Segunda revisión, más estricta: la caja debe tener el tamaño de una etiqueta y el número
tiene que estar DENTRO de la caja (plantilla ajustada o lectura de Tesseract sin dígitos pegados)."""
import json, sys
import numpy as np, cv2
exec(open(__file__.replace("verificar2.py", "comun.py"), encoding="utf-8").read())
src_l = open(__file__.replace("verificar2.py", "limpieza.py"), encoding="utf-8").read()
exec(src_l[src_l.index("def vecino"):src_l.index("out = []")])
def ajustada(mid, G, s, b, H):
    x, y, w, h = b; best = -1
    for k in (0.9, 1.0, 1.1):
        T = plantilla(mid, s, H * k)
        if T is None: return None
        m = 3; x0, y0 = max(0, int(x) - m - 2), max(0, int(y) - m - 2)
        reg = G[y0:int(y + h) + m + 3, x0:int(x + w) + m + 3]
        if reg.shape[0] < T.shape[0] or reg.shape[1] < T.shape[1]: continue
        best = max(best, float(cv2.matchTemplate(reg, T, cv2.TM_CCOEFF_NORMED).max()))
    return best
SOLO = sys.argv[4] if len(sys.argv) > 4 else None
quitar = []
for m in D["maqs"]:
    for g in m["grupos"]:
        for li, l in enumerate(g["lams"]):
            if SOLO and l["dib"] != SOLO: continue
            for im in l["imgs"]:
                G = gris(im["src"]); Hh, W = G.shape
                H = alto_img.get(im["src"]) or alto_maq.get(m["id"])
                if not H: continue
                for k, bs in im["p"].items():
                    if not k.isdigit(): continue
                    for b0 in bs:
                        x, y, w, h = px(b0, W, Hh)
                        tam = 0.7 * H <= h <= 1.6 * H and w <= (0.95 * len(k) + 0.6) * h
                        sc = ajustada(m["id"], G, k, (x, y, w, h), H) if tam else None
                        lee = set()
                        if tam and (sc is None or sc < 0.55):
                            mg = max(2, int(0.25 * H))
                            lee = ocr(G[max(0, int(y) - mg):int(y + h) + mg, max(0, int(x) - mg):int(x + w) + mg])
                        ok = tam and ((sc is not None and sc >= 0.55) or (k in lee and not vecino(G, (x, y, w, h), H)))
                        if SOLO: print(k, [round(v) for v in (x, y, w, h)], "tam", tam, "sc", sc and round(sc, 2), "lee", lee, "OK" if ok else "QUITAR")
                        if not ok: quitar.append(dict(maq=m["id"], grupo=g["id"], lam=li, src=im["src"], pos=k, b=b0, sc=sc, lee=sorted(lee), H=H, box=[x, y, w, h]))
json.dump(quitar, open(sys.argv[3], "w"), ensure_ascii=False)
print(len(quitar), "por quitar")
