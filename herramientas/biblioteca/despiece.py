"""Arma los datos de la Biblioteca de equipos (despieces) desde SAP_Envase_GDL_actualizado.xlsx y los Excel del fabricante."""
import openpyxl,re,json,collections,hashlib,zipfile,io,os,sys
from PIL import Image
sys.path.insert(0,'/home/claude/mejoras/scripts')
from anchors import anchors
SRC={'fab':'/home/claude/w/in/Mejoras_pagina_envase/','stock':'/home/claude/w/od/Listado stock/'}
OUT='/home/claude/w/build/out';IMG=OUT+'/img';os.makedirs(IMG,exist_ok=True)
def fpath(a):
    for d in SRC.values():
        if os.path.exists(d+a): return d+a
wb=openpyxl.load_workbook('/home/claude/w/data/SAP_Envase_GDL_actualizado.xlsx',read_only=True)
R=list(wb['Refacciones'].iter_rows(values_only=True));H=R[0];R=[dict(zip(H,r)) for r in R[1:]]
CAT=[dict(zip(*[list(x) for x in [None]])) for x in []]
C=list(wb['Catálogo envase'].iter_rows(values_only=True));CH=C[0];C=[dict(zip(CH,c)) for c in C[1:]]
eqinfo={c['Equipo SAP']:c for c in C}
# ---------- máquinas, grupos y láminas
MAQ={'POLIMAT C45S':('polimat','Paletizadora Polimat C45S','Paletizadora'),'REVOLUTION HD BIG':('revolution','Plastificadora Revolution HD Big','Paletizadora'),
     'VENTOSORT CUBE':('ventosort','Descartasacos Ventosort Cube','Envasadora'),'BAG DISPATCH PLANT':('bagdispatch','Transporte Bag Dispatch Plant','Carga y embarque'),
     'GIROMAT EVO V14':('giromat','Ensacadora Giromat EVO V14','Envasadora'),'NORIAMAT':('noriamat','Noriamat','Envasadora'),'INFILROT Z60':('infilrot','Infilrot Z60','Envasadora')}
def gkey(r):
    g=r['Grupo en despiece'] or ''
    m=re.match(r'^([\d\-]+) · (.*)$',g)
    return (m.group(1),m.group(2)) if m else ('',g)
maq={}
for r in R:
    mid,mn,sub=MAQ[r['Máquina']]
    M=maq.setdefault(mid,dict(id=mid,nombre=mn,sub=sub,fam=r['Máquina'],grupos={}))
    num,nom=gkey(r);gid=(num or re.sub(r'\W+','_',nom.lower()))
    G=M['grupos'].setdefault(gid,dict(id=gid,num=num,nombre=nom,equipos=[],laminas={}))
    for e in str(r['Equipo SAP'] or '').split(', '):
        if e and e not in G['equipos']: G['equipos'].append(e)
    lk=r['Nº dibujo'] or ('hoja:'+r['Fuente'].split(' · ')[1])
    L=G['laminas'].setdefault(lk,dict(dibujo=r['Nº dibujo'] or '',piezas=[],imgs=[],src=set()))
    fuentes=[]
    for f in (r['Fuente'] or '').split(' | '):
        m=re.match(r'(.*) · (.*) · fila (\d+)$',f.strip())
        if m: fuentes.append((m.group(1),m.group(2),int(m.group(3))))
    L['src'].update((a,h) for a,h,_ in fuentes)
    obs=r['Observación'] or ''
    L['piezas'].append(dict(pos=str(r['Posición'] or ''),prov=r['Código proveedor'] or '',desc=r['Descripción'] or '',cant=r['Cantidad en el equipo'] or '',
        sap=str(r['Código SAP material']) if r['Estado']=='Con código' else '',estado=r['Estado'],stock=r['Stock recomendado'] or '',
        otro=(re.search(r'trae el código ([\d, ]+)',obs) or [None,''])[1],fuentes=fuentes))
# ---------- imágenes: cada imagen va con la lámina cuyas filas la rodean en la misma hoja
anc={};zips={}
for M in maq.values():
    for G in M['grupos'].values():
        for L in G['laminas'].values():
            for a,h in L['src']:
                if a not in anc: anc[a]=anchors(fpath(a));zips[a]=zipfile.ZipFile(fpath(a))
rowsby=collections.defaultdict(list)
for M in maq.values():
    for G in M['grupos'].values():
        for lk,L in G['laminas'].items():
            for p in L['piezas']:
                for a,h,fi in p['fuentes']: rowsby[(a,h)].append((fi,(M['id'],G['id'],lk)))
assign=collections.defaultdict(list)
for (a,h),rows in rowsby.items():
    spans=collections.defaultdict(list)
    for fi,k in rows: spans[k].append(fi)
    sp=sorted((min(v),max(v),k) for k,v in spans.items())
    for x in anc[a]:
        if x['hoja']!=h: continue
        # la lámina cuyo inicio está más cerca por arriba de la imagen (tolerancia de 3 filas)
        best=None
        for lo,hi,k in sp:
            if lo-3<=x['r0']+2: best=k
        if best is None and sp: best=sp[0][2]
        if best: assign[best].append((a,x))
def guardar(a,path,maxw=1500):
    raw=zips[a].read(path);hsh=hashlib.sha1(raw).hexdigest()[:12];fn=f'{hsh}.webp'
    im=Image.open(io.BytesIO(raw))
    if im.mode in ('RGBA','LA','P'):
        im=im.convert('RGBA');bg=Image.new('RGBA',im.size,(255,255,255,255));bg.alpha_composite(im);im=bg
    im=im.convert('RGB')
    if im.width>maxw: im=im.resize((maxw,int(im.height*maxw/im.width)),Image.LANCZOS)
    if not os.path.exists(f'{IMG}/{fn}'): im.save(f'{IMG}/{fn}','WEBP',quality=82,method=6)
    return fn,im.size
for M in maq.values():
    for G in M['grupos'].values():
        for lk,L in G['laminas'].items():
            got=assign.get((M['id'],G['id'],lk),[])
            fab=[g for g in got if 'Listado stock' not in g[0]];use=fab or got
            seen=set()
            for a,x in sorted(use,key=lambda t:t[1]['r0']):
                fn,(w,h)=guardar(a,x['img'])
                if fn in seen: continue
                seen.add(fn);L['imgs'].append(dict(src=fn,w=w,h=h,pos={}))
# ---------- vistas generales de la máquina (con número de grupo)
OV={'polimat':[('PALETIZADORA_POLIMAT C45S (1).xlsm','xl/media/image60.png'),('PALETIZADORA_POLIMAT C45S (1).xlsm','xl/media/image61.png')],
    'ventosort':[('Descartasacos_VENTOSORT (1).xlsx','xl/media/image32.png')],
    'revolution':[('Plastificadora_REVOLUTION HD Big.xlsm','xl/media/image24.png'),('Plastificadora_REVOLUTION HD Big.xlsm','xl/media/image23.png')],
    'bagdispatch':[('Transporte.xlsx','xl/media/image42.png')]}
for mid,lst in OV.items():
    maq[mid]['vistas']=[]
    for a,p in lst:
        if a not in zips: zips[a]=zipfile.ZipFile(fpath(a))
        fn,(w,h)=guardar(a,p,1800);maq[mid]['vistas'].append(dict(src=fn,w=w,h=h,grp={},orig=(a,p)))
json.dump(dict(maq=maq),open(OUT+'/pre.json','w'),ensure_ascii=False,default=lambda o:sorted(o) if isinstance(o,set) else str(o))
n=sum(len(L['imgs']) for M in maq.values() for G in M['grupos'].values() for L in G['laminas'].values())
sin=[(M['id'],G['id'],L['dibujo']) for M in maq.values() for G in M['grupos'].values() for L in G['laminas'].values() if not L['imgs']]
print('imagenes',n,'laminas sin imagen',len(sin),sin[:30])
print({m:sum(len(G['laminas']) for G in M['grupos'].values()) for m,M in maq.items()})
