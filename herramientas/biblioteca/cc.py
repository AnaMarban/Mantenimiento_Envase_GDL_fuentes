import numpy as np,subprocess,os,csv,io,tempfile,json,sys
from PIL import Image
from scipy import ndimage as nd
def candidates(path):
    im=Image.open(path).convert('L');a=np.array(im);H,W=a.shape
    b=a<150;lab,n=nd.label(b);sl=nd.find_objects(lab)
    ch=[]
    for i,s in enumerate(sl):
        h=s[0].stop-s[0].start;w=s[1].stop-s[1].start
        if 6<=h<=max(40,H*0.04) and w<=h*1.4 and w>=1:
            area=(lab[s]==i+1).sum()
            if area>=h*1.2: ch.append([s[1].start,s[0].start,s[1].stop,s[0].stop])
    ch.sort()
    # unir caracteres en palabras
    words=[]
    for c in ch:
        for wd in words:
            x0,y0,x1,y1=wd;h=max(y1-y0,c[3]-c[1])
            ov=min(y1,c[3])-max(y0,c[1])
            if ov>0.5*min(y1-y0,c[3]-c[1]) and -2<=c[0]-x1<=0.6*h and abs((y1-y0)-(c[3]-c[1]))<0.45*h:
                wd[:]=[min(x0,c[0]),min(y0,c[1]),max(x1,c[2]),max(y1,c[3])];break
        else: words.append(list(c))
    words=[w for w in words if (w[2]-w[0])<=(w[3]-w[1])*4]
    return im,words,(W,H)
def ocr_words(path,maxn=600):
    im,words,(W,H)=candidates(path);words=words[:maxn]
    d=tempfile.mkdtemp();lst=[]
    for k,(x0,y0,x1,y1) in enumerate(words):
        p=4;cr=im.crop((max(0,x0-p),max(0,y0-p),min(W,x1+p),min(H,y1+p)))
        s=48/cr.height;cr=cr.resize((max(8,int(cr.width*s)),48),Image.LANCZOS)
        bg=Image.new('L',(cr.width+40,88),255);bg.paste(cr,(20,20));f=f'{d}/{k:04d}.png';bg.save(f);lst.append(f)
    open(d+'/l.txt','w').write('\n'.join(lst))
    out=subprocess.run(['tesseract',d+'/l.txt','-','--psm','8','-c','tessedit_char_whitelist=0123456789-ABCDEFGH','tsv'],capture_output=True,text=True).stdout
    res={}
    for r in csv.DictReader(io.StringIO(out),delimiter='\t',quoting=csv.QUOTE_NONE):
        t=(r.get('text') or '').strip()
        if not t or float(r['conf'])<55: continue
        k=int(r['page_num'])-1;res.setdefault(k,'');res[k]+=t
    os.system(f'rm -rf {d}')
    return [(res[k],words[k]) for k in res],(W,H)
if __name__=='__main__':
    r,s=ocr_words(sys.argv[1]);print(s,len(r));print(sorted({t for t,_ in r}))
