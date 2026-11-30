import json,re,openpyxl
OUT='/home/claude/w/build/out'
d=json.load(open(OUT+'/pre.json'))['maq'];HH=json.load(open(OUT+'/hot_all.json'))
wb=openpyxl.load_workbook('/home/claude/w/data/SAP_Envase_GDL_actualizado.xlsx',read_only=True)
C=list(wb['Catálogo envase'].iter_rows(values_only=True));CH=C[0];C={c[0]:dict(zip(CH,c)) for c in C[1:]}
ORD=['polimat','revolution','ventosort','giromat','noriamat','infilrot','bagdispatch']
num=lambda s:[int(x) if x.isdigit() else 999 for x in re.findall(r'\d+',s or '')] or [999]
EST={'Con código':0,'Pendiente':1,'Sin código':2}
maqs=[];idx={}
for mid in ORD:
    M=d[mid];vistas=[]
    for v in M.get('vistas',[]):
        g=HH.get(v['src'],{}) if mid in ('polimat','ventosort') else {}
        vistas.append(dict(src=v['src'],w=v['w'],h=v['h'],g=g))
    grupos=[]
    for G in sorted(M['grupos'].values(),key=lambda G:(num(G['num']),G['nombre'])):
        lams=[]
        for L in sorted(G['laminas'].values(),key=lambda L:L['dibujo']!=(G['laminas'] and list(G['laminas'].values())[0]['dibujo'])):
            imgs=[dict(src=i['src'],w=i['w'],h=i['h'],p={k:v for k,v in HH.get(i['src'],{}).items() if k in {p['pos'] for p in L['piezas']}}) for i in L['imgs']]
            pz=sorted([[p['pos'],p['desc'],p['prov'],p['sap'],EST[p['estado']],p['cant'],p['stock'],p['otro']] for p in L['piezas']],key=lambda p:(num(p[0]),p[0]))
            lams.append(dict(dib=L['dibujo'],imgs=imgs,pz=pz))
        eqs=G['equipos']
        gid=mid+'-'+G['id']
        grupos.append(dict(id=gid,num=G['num'],nombre=G['nombre'].replace('MOROTIZADO','MOTORIZADO').replace('LEVANTAMENTO','LEVANTAMIENTO'),eqs=[[e,(C.get(e) or {}).get('Denominación SAP','')] for e in eqs],lams=lams))
        for e in eqs: idx.setdefault(e,[]).append(gid)
    maqs.append(dict(id=mid,nombre=M['nombre'],sub=M['sub'],area=sorted({(C.get(e[0]) or {}).get('Área','') for g in grupos for e in g['eqs']}-{''}),vistas=vistas,grupos=grupos))
mq={}
for m in maqs:
    for g in m['grupos']:
        for e,_ in g['eqs']:
            p=(C.get(e) or {}).get('Equipo superior')
            while p and p not in idx:
                mq.setdefault(p,m['id']);p=(C.get(p) or {}).get('Equipo superior')
data=dict(maqs=maqs,eq=idx,mq=mq)
print('equipos de máquina',{k:(v,(C.get(k) or {}).get('Denominación SAP')) for k,v in mq.items()})
s=json.dumps(data,ensure_ascii=False,separators=(',',':'))
open(OUT+'/despiece.json','w').write(s);print(len(s)//1024,'KB',len(idx),'equipos')
json.dump(sorted(set(idx)|set(mq)),open(OUT+'/despiece_eqs.json','w'))
