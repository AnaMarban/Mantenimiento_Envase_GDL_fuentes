import json,subprocess,csv,io,re,os
from multiprocessing import Pool
from PIL import Image
OUT='/home/claude/w/build/out'
def passes(path):
    im=Image.open(path).convert('L');W,H=im.size;res=[]
    for sc,psm in ((2,11),(3,11),(2,12),(1.5,11)):
        t=im.resize((int(W*sc),int(H*sc)),Image.LANCZOS);tmp=f'/tmp/o_{os.getpid()}.png';t.save(tmp)
        out=subprocess.run(['tesseract',tmp,'-','--psm',str(psm),'-c','tessedit_char_whitelist=0123456789-ABCDEFGH','tsv'],capture_output=True,text=True).stdout
        for r in csv.DictReader(io.StringIO(out),delimiter='\t',quoting=csv.QUOTE_NONE):
            s=(r.get('text') or '').strip()
            if not s or float(r['conf'])<40: continue
            x,y,w,h=[int(r[k])/sc for k in ('left','top','width','height')]
            if h>H*0.08 or w>W*0.3: continue
            res.append((s,x,y,w,h))
    return res,(W,H)
def dedup(boxes):
    out=[]
    for b in boxes:
        if not any(abs(b[0]-o[0])<o[2]*0.6 and abs(b[1]-o[1])<o[3]*0.6 for o in out): out.append(b)
    return out
def job(a):
    src,exp,kind=a
    res,(W,H)=passes(OUT+'/img/'+src);found={}
    for s,x,y,w,h in res:
        keys=[]
        if kind=='det':
            if s in exp: keys=[s]
        else:
            parts=s.split('-')
            if all(p in exp for p in parts if p): keys=[p for p in parts if p]
        for k in keys: found.setdefault(k,[]).append((x,y,w,h))
    return src,{k:[[round(x/W*100,2),round(y/H*100,2),round(w/W*100,2),round(h/H*100,2)] for x,y,w,h in dedup(v)] for k,v in found.items()}
if __name__=='__main__':
    d=json.load(open(OUT+'/pre.json'))['maq'];jobs=[]
    for M in d.values():
        allg={G['num'] for G in M['grupos'].values() if G['num']}
        allg|={x for G in M['grupos'].values() for x in G['num'].split('-') if x}
        for v in M.get('vistas',[]): jobs.append((v['src'],sorted(allg),'ov'))
        for G in M['grupos'].values():
            for L in G['laminas'].values():
                exp=sorted({p['pos'] for p in L['piezas'] if p['pos']})
                for i in L['imgs']: jobs.append((i['src'],exp,'det'))
    with Pool(8) as p: R=dict(p.map(job,jobs))
    json.dump(R,open(OUT+'/hot.json','w'))
    tot=sum(len(v) for v in R.values());print('imagenes',len(R),'etiquetas',tot)
