import json,subprocess,csv,io,os,tempfile,collections,sys
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0,'/home/claude/w/build')
import cc
OUT='/home/claude/w/build/out'
CFG=[(8,0,32),(7,1,40),(13,1,40),(10,1,40),(8,1,60)]
def job(a):
    src,exp,kind=a;exp=set(exp)
    im,words,(W,H)=cc.candidates(OUT+'/img/'+src);words=words[:900]
    d=tempfile.mkdtemp();votes=collections.defaultdict(collections.Counter)
    for psm,binar,hgt in CFG:
        lst=[]
        for k,(x0,y0,x1,y1) in enumerate(words):
            p=3;cr=im.crop((max(0,x0-p),max(0,y0-p),min(W,x1+p),min(H,y1+p)))
            s=hgt/max(1,cr.height);cr=cr.resize((max(8,int(cr.width*s)),hgt),Image.BICUBIC)
            if binar: cr=cr.point(lambda v:0 if v<160 else 255)
            bg=Image.new('L',(cr.width+40,hgt+40),255);bg.paste(cr,(20,20));f=f'{d}/{k:04d}.png';bg.save(f);lst.append(f)
        if not lst: break
        open(d+'/l.txt','w').write('\n'.join(lst))
        out=subprocess.run(['tesseract',d+'/l.txt','-','--psm',str(psm),'-c','tessedit_char_whitelist=0123456789AB','tsv'],capture_output=True,text=True).stdout
        txt={}
        for r in csv.DictReader(io.StringIO(out),delimiter='\t',quoting=csv.QUOTE_NONE):
            t=(r.get('text') or '').strip()
            if t and float(r['conf'])>=30: txt[int(r['page_num'])-1]=txt.get(int(r['page_num'])-1,'')+t
        for k,t in txt.items(): votes[k][t]+=1
    os.system(f'rm -rf {d}')
    found=collections.defaultdict(list)
    for k,c in votes.items():
        t,n=c.most_common(1)[0]
        if t in exp and (n>=2 or len(t)>=2):
            x0,y0,x1,y1=words[k];found[t].append([round(x0/W*100,2),round(y0/H*100,2),round((x1-x0)/W*100,2),round((y1-y0)/H*100,2)])
    return src,dict(found)
if __name__=='__main__':
    d=json.load(open(OUT+'/pre.json'))['maq'];jobs=[]
    for M in d.values():
        allg={x for G in M['grupos'].values() for x in G['num'].split('-') if x}
        for v in M.get('vistas',[]): jobs.append((v['src'],sorted(allg),'ov'))
        for G in M['grupos'].values():
            for L in G['laminas'].values():
                exp=sorted({p['pos'] for p in L['piezas'] if p['pos']})
                for i in L['imgs']: jobs.append((i['src'],exp,'det'))
    with Pool(2) as p: R=dict(p.map(job,jobs,chunksize=4))
    json.dump(R,open(OUT+'/hot2.json','w'))
