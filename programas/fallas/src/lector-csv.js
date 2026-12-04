/* ==== Lector de archivos de Ventomatic / Ventolink: EWU_*.csv, VCK_*.csv, *_ReportProduction.xlsx y *.alr ==== */
/* EWU (un renglón por ciclo de boquilla, separado por tabulador, sin encabezados):
   0 fecha-hora · 1 línea · 2 receta · 3 día de turno (1 = domingo) · 4 turno · 5 boquilla · 6 estado del ciclo (3 = saco descargado)
   7 peso programado · 8 peso · 9 código de alarma (0 = sin alarma)
   VCK (un renglón por saco que pasa por la Ventocheck):
   0 fecha-hora · 1 línea · 2 receta · 3 día de turno · 4 turno · 5 boquilla · 6–9 banderas · 10 clase de peso (1–5, 0 = sin pesar)
   11 peso nominal · 12 peso · 13 desviación */
const VM_TXT={43:"SACO ROTO POR FAVOR QUITARLO",44:"INTENTO DE CARGA FALLITO",59:"BALANZA EN SOBRECARGA",14:"FALTA DE AIRE. POR FAVOR CONTROLAR",51:"DEFECTO DISPOSITIVO DE DETECCIÓN SACO"};
const VM_EWU_COD=[43,44,59]; /* alarmas que el EWU marca en el ciclo */
const VM_UTC=-6; /* hora de Guadalajara respecto a UTC (los .alr vienen en UTC) */
function vmTipo(n){n=String(n||"").split(/[\\/]/).pop();
  if(/^EWU_\d{4}-\d{2}-\d{2}(-\d{2})?\.csv$/i.test(n))return"ewu";if(/^VCK_\d{4}-\d{2}-\d{2}(-\d{2})?\.csv$/i.test(n))return"vck";
  if(/ReportProduction\.xlsx$/i.test(n))return"prodx";if(/ulAlarmFlags\d+\.\d+\.alr$/i.test(n))return"alr";if(/\.zip$/i.test(n))return"zip";return null}
function vmTexto(u8){if(u8[0]===0xff&&u8[1]===0xfe)return new TextDecoder("utf-16le").decode(u8.subarray(2));if(u8[0]===0xfe&&u8[1]===0xff)return new TextDecoder("utf-16be").decode(u8.subarray(2));
  return new TextDecoder().decode(u8)}
/* fecha local "AAAA-MM-DD HH:MM:SS.mmm" -> ms con la convención del tablero (hora local guardada como UTC) */
function vmTs(s){const m=s.match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?/);if(!m)return null;
  return Date.UTC(+m[1],+m[2]-1,+m[3],+m[4],+m[5],+m[6],m[7]?+(m[7]+"00").slice(0,3):0)}
const vmIso=ms=>new Date(ms).toISOString().slice(0,10);
/* día de producción (el turno 3 cuenta para el día en que termina) y hora dentro del turno (0–7) */
function vmTurno(ts){const d=new Date(ts),h=d.getUTCHours();const day=Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate());
  if(h>=7&&h<15)return{t:1,dia:vmIso(day),o:h-7};if(h>=15&&h<23)return{t:2,dia:vmIso(day),o:h-15};return{t:3,dia:vmIso(h>=23?day+864e5:day),o:h>=23?0:h+1}}
/* textos: {ewu:[texto...],vck:[texto...]} -> {pesos,eventos,cob,filas} ; se quitan renglones repetidos (los archivos por hora vienen dentro del diario) */
function vmLeerCSV(txt){
  const uniq=a=>{const s=new Set();a.forEach(t=>t.split(/\r?\n/).forEach(l=>{l=l.trim();if(l)s.add(l)}));return [...s]};
  const E=uniq(txt.ewu||[]).map(l=>l.split("\t").map(x=>x.trim())).filter(r=>r.length>=10&&vmTs(r[0])!=null);
  const V=uniq(txt.vck||[]).map(l=>l.split("\t").map(x=>x.trim())).filter(r=>r.length>=13&&vmTs(r[0])!=null);
  const pesos={},cob={},get=k=>pesos[k]||(pesos[k]=[null,null,null,null,null,null,null,null,null,0,0]);
  const hora=ts=>{const d=vmIso(ts),h=new Date(ts).getUTCHours();cob[d]=(cob[d]||0)|(1<<h)};
  E.forEach(r=>{const ts=vmTs(r[0]),b=+r[5];if(!(b>=1))return;hora(ts);const T=vmTurno(ts),x=get(T.dia+"|"+T.t+"|"+b);x[9]|=1<<T.o;
    if(r[6]!=="3")return;const w=parseFloat(r[8]);if(!isFinite(w))return;
    x[0]=(x[0]||0)+1;x[1]=(x[1]||0)+w;x[2]=x[2]==null?w:Math.min(x[2],w);x[3]=x[3]==null?w:Math.max(x[3],w)});
  V.forEach(r=>{const ts=vmTs(r[0]),b=+r[5],c=+r[10];if(!(b>=1))return;const T=vmTurno(ts),x=get(T.dia+"|"+T.t+"|"+b);x[10]|=1<<T.o;
    if(c>=1&&c<=5)x[3+c]=(x[3+c]||0)+1});
  Object.values(pesos).forEach(x=>{if(x[1]!=null)x[1]=Math.round(x[1]*100)/100;for(let i=4;i<9;i++)if(x[10]&&x[i]==null)x[i]=0});
  /* fallas: un ciclo tras otro con la misma alarma en la misma boquilla es una sola falla */
  const porB=new Map();E.forEach(r=>{const b=+r[5];if(!(b>=1))return;(porB.get(b)||porB.set(b,[]).get(b)).push(r)});
  const eventos=[];
  porB.forEach((rs,b)=>{rs.sort((a,c)=>a[0]<c[0]?-1:a[0]>c[0]?1:0);let prev=0;
    rs.forEach(r=>{const c=+r[9]||0;if(c&&c!==prev)eventos.push({ts:Math.floor(vmTs(r[0])/1e3)*1e3,d:`L1 EWU ${b} - ${c}) ${VM_TXT[c]||""}`.trim(),t:6});prev=c})});
  eventos.sort((a,b)=>a.ts-b.ts);
  let desde=null,hasta=null;for(const R of [E,V])for(const r of R){const t=vmTs(r[0]);if(desde==null||t<desde)desde=t;if(hasta==null||t>hasta)hasta=t}
  return {pesos,eventos,cob,filas:{ewu:E.length,vck:V.length},desde,hasta}}
/* combina un registro de peso guardado con uno nuevo; [9] y [10] son las horas del turno que ya se leyeron (EWU y Ventocheck) */
function vmUnir(o,n){
  if(!o)return n.slice();const r=o.slice();while(r.length<11)r.push(undefined);
  const parte=(ix,mi,cnt)=>{const om=r[mi]!=null?r[mi]:(ix.some(i=>r[i]!=null)?255:0),nm=n[mi]||0;if(!nm)return;
    if(!om||!(om&nm)){if(!om){ix.forEach(i=>r[i]=n[i])}else ix.forEach((i,j)=>{if(n[i]==null)return;
        if(mi===9&&j===2)r[i]=r[i]==null?n[i]:Math.min(r[i],n[i]);else if(mi===9&&j===3)r[i]=r[i]==null?n[i]:Math.max(r[i],n[i]);else r[i]=(r[i]||0)+n[i]});r[mi]=om|nm;return}
    if(cnt(n)>=cnt(r)){ix.forEach(i=>r[i]=n[i]);r[mi]=nm}};
  parte([0,1,2,3],9,x=>x[0]||0);parte([4,5,6,7,8],10,x=>[4,5,6,7,8].reduce((s,i)=>s+(x[i]||0),0));
  if(r[1]!=null)r[1]=Math.round(r[1]*100)/100;return r}
/* Excel "Estadísticas de producción" (ReportProduction.xlsx) -> filas de producción */
function vmProdX(wb){
  const out=[];wb.SheetNames.forEach(sn=>{const A=XLSX.utils.sheet_to_json(wb.Sheets[sn],{header:1,raw:true,defval:null});
    const N=v=>String(v??"").replace(/\s+/g," ").trim();
    const hi=A.findIndex(r=>r.some(v=>N(v)==="Turno T")&&r.some(v=>N(v)==="Fecha"));if(hi<0)return;
    const H=A[hi].map(N),col=re=>H.findIndex(h=>re.test(h));
    const cL=col(/^L[ií]nea$/),cR=col(/^Receta$/),cF=col(/^Fecha$/),cT=col(/^Turno T$/),cS=col(/^Tot Sacos/),cP=col(/^Tot Peso/),cM=col(/^Peso Medio/);
    A.slice(hi+1).forEach(r=>{let f=r[cF];const t=+r[cT];if(f==null||!(t>=1&&t<=3))return;
      if(typeof f==="number")f=vmIso(Date.UTC(1899,11,30)+Math.round(f*864e5));else if(f instanceof Date)f=vmIso(Date.UTC(f.getFullYear(),f.getMonth(),f.getDate()));else{const m=String(f).match(/(\d{4})-(\d{2})-(\d{2})/)||String(f).match(/(\d{2})\/(\d{2})\/(\d{4})/);if(!m)return;f=m[1].length===4?m[1]+"-"+m[2]+"-"+m[3]:m[3]+"-"+m[2]+"-"+m[1]}
      out.push({linea:+r[cL]||1,receta:+r[cR]||0,fecha:f,turno:t,sacos:+r[cS]||0,peso:+r[cP]||0,medio:+r[cM]||0})})});
  return out}
/* .alr: última vez que se activó una alarma de una boquilla y cuántas veces lleva (contador de Ventolink) */
function vmAlr(nombre,texto){
  const m=String(nombre).match(/ewu(\d+)_ulAlarmFlags(\d+)\.(\d+)\.alr$/i);if(!m)return null;
  const a={};(texto.match(/<Status\s([^>]*)>/)||["",""])[1].replace(/(\w+)="([^"]*)"/g,(_,k,v)=>{a[k]=v;return""});
  const loc=s=>{const t=Date.parse(s);return isFinite(t)&&t>Date.UTC(2000,0,1)?t+VM_UTC*36e5:null};
  const w=+m[2],bit=+m[3];
  return {b:+m[1],flag:w+"."+bit,cod:32*w+bit+1,on:loc(a.TimeOn),off:loc(a.TimeOff),n:+a.TotNumOn||0,tx:+a.TransactionID||0}}
if(typeof module!=="undefined")module.exports={vmTipo,vmTexto,vmTs,vmTurno,vmLeerCSV,vmUnir,vmProdX,vmAlr,VM_TXT,VM_EWU_COD};
