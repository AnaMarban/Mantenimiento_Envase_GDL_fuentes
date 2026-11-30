import zipfile,re,sys,json,posixpath
from xml.etree import ElementTree as ET
NS={'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','xdr':'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing','a':'http://schemas.openxmlformats.org/drawingml/2006/main','m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','pr':'http://schemas.openxmlformats.org/package/2006/relationships'}
def rels(z,p):
    d=posixpath.dirname(p);rp=posixpath.join(d,'_rels',posixpath.basename(p)+'.rels')
    if rp not in z.namelist(): return {}
    out={}
    for r in ET.fromstring(z.read(rp)).findall('pr:Relationship',NS):
        out[r.get('Id')]=posixpath.normpath(posixpath.join(d,r.get('Target'))) if not r.get('Target').startswith('/') else r.get('Target')[1:]
    return out
def anchors(path):
    z=zipfile.ZipFile(path);wb=ET.fromstring(z.read('xl/workbook.xml'));wr=rels(z,'xl/workbook.xml')
    res=[]
    for s in wb.find('m:sheets',NS):
        name=s.get('name');sp=wr[s.get('{%s}id'%NS['r'])]
        for rid,t in rels(z,sp).items():
            if 'drawings/drawing' not in t: continue
            dr=ET.fromstring(z.read(t));drl=rels(z,t)
            for anc in list(dr):
                fr=anc.find('xdr:from',NS);to=anc.find('xdr:to',NS)
                for pic in anc.iter('{%s}pic'%NS['xdr']):
                    bl=pic.find('.//a:blip',NS)
                    if bl is None: continue
                    img=drl.get(bl.get('{%s}embed'%NS['r']))
                    res.append(dict(hoja=name,img=img,r0=int(fr.find('xdr:row',NS).text)+1,c0=int(fr.find('xdr:col',NS).text)+1,
                        r1=int(to.find('xdr:row',NS).text)+1 if to is not None else None,c1=int(to.find('xdr:col',NS).text)+1 if to is not None else None))
    return res
if __name__=='__main__':
    for p in sys.argv[1:]:
        a=anchors(p);print('####',p.split('/')[-1],len(a))
        for x in a[:12]: print('  ',x)
