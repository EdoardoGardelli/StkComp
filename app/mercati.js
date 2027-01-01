/* StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only */
"use strict";
/* ---------- seconda schermata: mercati e notizie ---------- */
{
let GR=[],CATAL=new Map();                       // catalogo: [gruppo, titolo] e simbolo -> strumento
let miei=mem.get("ct-mmiei",[]);if(!Array.isArray(miei))miei=[];  // strumenti trovati con la ricerca
const apertiG=new Set(mem.get("ct-mgr",["indici","metalli","energia"]));
const PM=[["5g","5 g"],["1m","1 m"],["6m","6 m"],["ytd","Inizio anno"],["1a","1 anno"]];
const Q={},err={};let sel=mem.get("ct-msel",["FTSEMIB.MI","^GSPC","GC=F"]),perM=mem.get("ct-mper","6m"),giorno="rialzi",liste={},ultimo=0,timerM;
if(!Array.isArray(sel))sel=[];const posti={};
/* i nomi dei Paesi arrivano come "paese:IT" e si scrivono nella lingua della pagina */
const PAESE=(c,l)=>{try{return new Intl.DisplayNames([l||LOC()],{type:"region"}).of(c)||c}catch{return c}},MON=(c,l)=>{if(c=="CNH")return MON("CNY",l)+" offshore";try{const n=new Intl.DisplayNames([l||LOC()],{type:"currency"}).of(c)||c;return n[0].toUpperCase()+n.slice(1)}catch{return c}},
  NM=n=>n.startsWith("paese:")?PAESE(n.slice(6)):n.startsWith("moneta:")?MON(n.slice(7)):L(n);
/* monete del mondo: quanto vale 1 unita' della moneta di base nelle altre */
let base=mem.get("ct-mbase","EUR");if(!/^[A-Z]{3}$/.test(base))base="EUR";const PRIME=["EUR","USD","GBP","JPY","CHF","CNY","CAD","AUD","NZD","SEK","NOK","DKK"],eFX=s=>s.startsWith("FX:"),finta=s=>eFX(s)||s.startsWith("TS:");
const perNome=l=>l.sort((a,b)=>{const i=PRIME.indexOf(a),j=PRIME.indexOf(b);return i>=0||j>=0?(i<0?99:i)-(j<0?99:j):MON(a).localeCompare(MON(b),LOC())});
const cifre=v=>nf(v,v>=1000?0:v>=20?2:v>=.1?4:Math.min(10,3-Math.floor(Math.log10(v))));
function monete(){const l=Q.monete||[],m=new Map(l.map(x=>[x.cod,x])),codici=l.length?[base,...m.keys()]:[...CATAL.values()].filter(v=>eFX(v.s)).map(v=>v.s.slice(3));
  let su=0,giu=0;for(const x of l){if(x.c.length<2)continue;const i=taglio(x,perM),r=x.c.at(-1)/x.c[i]-1;if(r>.0005)su++;else if(r<-.0005)giu++}
  return`<div class="fila mbase"><label for="mbase">${L("Moneta di base")}</label><select id="mbase" data-h="mbase">${perNome(codici).map(c=>`<option value="${c}" ${c==base?"selected":""}>${esc(MON(c))} (${c})</option>`).join("")}</select></div>`+
  (l.length?`<p class="pic tenue">${L("Ogni riquadro dice quanto vale 1 {0} in un'altra moneta. Se sale, la moneta di base si rafforza.",base)} ${L("Nel periodo scelto, {0}: più forte contro {1} monete, più debole contro {2}.",esc(MON(base)),su,giu)} ${L("Il segno ≈ indica le monete poco scambiate, con un andamento indicativo.")}</p><div class="quot">${perNome([...m.keys()]).map(c=>tessera(m.get(c),"monete")).join("")}</div>`:`<p class="tenue">${err.monete?esc(err.monete):L("Carico…")}</p>`)}
const tutti=()=>[...(Q.miei||[]),...GR.flatMap(([g])=>Q[g]||[])],tasso=x=>(Q.tassi||[]).includes(x)||(Q.stati||[]).includes(x),nome=x=>eFX(x.s)?base+"/"+x.cod:NM(x.nome)+((Q.stati||[]).includes(x)?" "+L("10 anni"):"")+((Q.futures||[]).includes(x)?" fut.":(Q.etftemi||[]).includes(x)?" ETF":"");
const posto=s=>{if(!posti[s]){const o=new Set(sel.filter(k=>k!=s).map(k=>posti[k]));let n=1;while(o.has(n))n++;posti[s]=n}return posti[s]};
/* i periodi usano le stesse regole del confronto titoli: 5 g = 5 sedute, gli altri = mesi di calendario */
const taglio=(x,p)=>x.mese?Math.max(0,x.c.length-({ytd:new Date(x.d.at(-1)).getMonth()+2,"1a":13}[p]||7)):tratto(x,p);  // medie mensili: almeno 6 mesi
function mini(x){const i=taglio(x,perM),c=x.c.slice(i);if(c.length<2)return"";const a=Math.min(...c),b=Math.max(...c)-a||1,W=140;
  return`<svg viewBox="0 0 ${W} 30" preserveAspectRatio="none" aria-hidden="true"><polyline points="${c.map((v,j)=>`${(j/(c.length-1)*W).toFixed(1)},${(28-(v-a)/b*26).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--${c.at(-1)>=c[0]?"su":"giu"})" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`}
const valore=(x,g)=>g=="monete"?cifre(x.c.at(-1)):tasso(x)?nf(x.c.at(-1),2)+"%":nf(x.c.at(-1),g=="valute"&&x.c.at(-1)<20?4:2);
const varia=x=>{if(x.c.length<2||x.incerta)return{v:0,t:x.incerta?"≈":""};const a=x.c.at(-1),b=x.c.at(-2);return tasso(x)?{v:a-b,t:L("{0} pb",(a>b?"+":a<b?"−":"")+nf(Math.abs(a-b)*100,1))}:{v:a-b,t:perc((a/b-1)*100,2)}};
const tessera=(x,g)=>{const v=varia(x),on=sel.includes(x.s);
   return`<button class="qm" data-s="${esc(x.s)}" aria-pressed="${on}" data-t="${esc((x.fissa?L("Cambio fissato ufficialmente con {0}.",x.fissa)+" ":x.incerta?L("Lo storico di Yahoo per questa moneta è irregolare: l'andamento è ricostruito e indicativo.")+" ":x.cod&&x.c.length<2?L("Yahoo fornisce solo il valore attuale, senza storico.")+" ":"")+(x.mese?L("Media mensile: {0}",new Date(x.d.at(-1)+"T12:00").toLocaleDateString(LOC(),{month:"long",year:"numeric"})):L("Ultimo dato: {0}",data(x.d.at(-1)))))}"><span class="n">${on?`<span class="pt" style="background:var(--s${posto(x.s)})"></span>`:""}${esc(g=="miei"?x.nome:g=="monete"?`${x.cod} · ${NM(x.nome)}`:NM(x.nome))}</span><b>${valore(x,g)}</b><span class="v ${cls(v.v)}">${v.t}</span>${mini(x)}</button>`};
const serve=g=>apertiG.has(g)||(CATAL.size&&[...sel].some(s=>CATAL.get(s)?.g==g));
function griglie(){$("#gruppi").innerHTML=(miei.length?`<div><h2 data-h="g-miei">${L("Scelti da te")}</h2><div class="quot">${(Q.miei||[]).map(x=>tessera(x,"miei")).join("")||`<p class="tenue">${err.miei?esc(err.miei):L("Carico…")}</p>`}</div></div>`:"")+
  GR.map(([g,n,q])=>`<details class="mg" data-g="${g}" ${apertiG.has(g)?"open":""}><summary data-h="g-${g}"><h2>${L(n)}</h2> <span class="tenue">${g=="monete"&&Q[g]?Q[g].length+1:q}</span></summary>${!apertiG.has(g)?"":g=="monete"?monete():Q[g]?`<div class="quot">${Q[g].map(x=>tessera(x,g)).join("")}</div>`:`<p class="tenue">${err[g]?esc(err[g]):L("Carico…")}</p>`}</details>`).join("")}
async function caricaG(g){const b=base;try{const r=await api(g=="monete"?"/api/monete?b="+b:"/api/mercati?g="+g);if(g=="monete"&&b!=base)return;Q[g]=r;delete err[g]}catch(e){err[g]=e.message}}
async function caricaMiei(){const v=[];delete err.miei;await Promise.all(miei.map(async m=>{try{v.push({...await api("/api/strumento?s="+encodeURIComponent(m.s)),nome:m.nome})}catch(e){err.miei=e.message}}));
  Q.miei=miei.map(m=>v.find(x=>x.s==m.s)).filter(Boolean)}
const catalogo=api("/api/catalogo").then(l=>{GR=l.map(x=>[x.g,x.titolo,x.voci.length]);for(const x of l)for(const v of x.voci)CATAL.set(v.s,{...v,g:x.g,titolo:x.titolo})}).catch(()=>{});
function grafico(){tabs("#mper",PM,perM);const X=tutti(),S=sel.map(s=>X.find(x=>x.s==s)).filter(x=>x&&x.c.length>1&&!(x.mese&&(perM=="5g"||perM=="1m"))).map(x=>{const i=taglio(x,perM);
   return{t:{s:nome(x),posto:posto(x.s),dati:{valuta:tasso(x)?"%":""}},pts:x.c.slice(i).map((v,j)=>({x:+new Date(x.d[i+j]+"T12:00"),y:(v/x.c[i]-1)*100,q:x.d[i+j],v}))}});
  linee($("#mg"),S,perM=="5g"?"1m":perM,[],sel.length?X.some(x=>x.mese&&sel.includes(x.s))?L("Questi rendimenti sono medie mensili: scegli un periodo da 6 mesi in su."):sel.every(s=>X.some(x=>x.s==s&&x.c.length<2))?L("Yahoo fornisce solo il valore attuale, senza storico."):L("Carico…"):L("Scegli almeno un riquadro qui sotto."));nota()}
function delGiorno(){tabs("#tgiorno",[["rialzi","Rialzi"],["ribassi","Ribassi"],["scambi","Più scambiati"]],giorno);const l=liste[giorno];
  $("#giorno").innerHTML=!l?`<p class="tenue">${L("Carico…")}</p>`:l.err?`<p class="tenue">${esc(l.err)}</p>`:l.map((x,i)=>`<div class="res"><div><b data-t="${esc(x.nome)}">${esc(x.nome)}</b><span class="pic tenue">${esc(x.s)}</span></div><div class="n pic">${x.prezzo==null?"":nf(x.prezzo,2)+" $"}<br><span class="${cls(x.var)}">${perc(x.var,2)}</span></div><button data-g="${i}" ${titoli.some(t=>t.s==x.s)?"disabled":""} aria-label="${esc(L("Aggiungi {0} al confronto",x.nome))}" >${titoli.some(t=>t.s==x.s)?"✓":"+"}</button>${stella(x)}</div>`).join("")}
async function prendiLista(k){try{liste[k]=await api("/api/giorno?l="+k)}catch(e){if(!Array.isArray(liste[k]))liste[k]={err:e.message}}if(k==giorno)delGiorno()}
function nota(){$("#mnota").textContent=L("Dati Yahoo Finance, anche in ritardo di 15 minuti o più. I riquadri mostrano la variazione dall'ultima chiusura; per i rendimenti è in punti base (pb).")+(ultimo?" "+L("Aggiornato alle {0}, si aggiorna da solo ogni 5 minuti.",new Date(ultimo).toLocaleTimeString(LOC(),{hour:"2-digit",minute:"2-digit"})):"")+(Q.stati?" "+L("Titoli di Stato: rendimenti di OCSE (medie mensili) e Sveriges Riksbank (giornalieri)."):"")}
async function mercatiTutti(){await catalogo;griglie();if(miei.length){await caricaMiei();griglie();grafico()}for(const[g]of GR)if(serve(g)){await caricaG(g);griglie();grafico()}else delete Q[g];
  await prendiLista(giorno);for(const k in liste)if(k!=giorno)delete liste[k];ultimo=Date.now();nota()}
const salvaSel=()=>{mem.set("ct-msel",sel);mem.set("ct-mmiei",miei)};
function accendi(s){if(sel.includes(s))return;if(sel.length>=8){const v=sel.shift();delete posti[v]}sel.push(s)}
$("#gruppi").onclick=e=>{const b=e.target.closest("[data-s]");if(!b)return;const s=b.dataset.s;
  if(sel.includes(s)){sel=sel.filter(x=>x!=s);delete posti[s];if(miei.some(m=>m.s==s)){miei=miei.filter(m=>m.s!=s);Q.miei=(Q.miei||[]).filter(x=>x.s!=s)}}else accendi(s);
  salvaSel();griglie();grafico();document.querySelector(`#gruppi [data-s="${CSS.escape(s)}"]`)?.focus({preventScroll:true})};
$("#gruppi").addEventListener("toggle",async e=>{const g=e.target.dataset?.g;if(!g||e.target.open==apertiG.has(g))return;e.target.open?apertiG.add(g):apertiG.delete(g);mem.set("ct-mgr",[...apertiG]);griglie();
  document.querySelector(`#gruppi [data-g="${g}"] summary`)?.focus({preventScroll:true});if(apertiG.has(g)&&!Q[g]){await caricaG(g);griglie();grafico()}},true);

/* ---------- ricerca di tutto cio' che e' quotato e non e' un'azione ---------- */
const nrm=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9&^=.]+/g," ").trim();
const tuttiN=v=>v.nome.startsWith("paese:")?["it","en","es","fr","de"].map(l=>PAESE(v.nome.slice(6),l)):
  v.nome.startsWith("moneta:")?["it","en","es","fr","de"].flatMap(l=>{const c=v.nome.slice(7);return[MON(c,l),...(c[0]=="X"||c=="EUR"?[]:[PAESE(c.slice(0,2),l)])]}):[v.nome,...(DIZ[v.nome]||[])];
const parole=v=>v.pp??=nrm([...tuttiN(v),v.parole,v.s,v.titolo].join(" ")).split(" ");
const nomiDi=v=>tuttiN(v).map(x=>nrm(x).replace(/ (etc|fondo sprott)$/,""));
function nelCatalogo(q){const w=nrm(q).split(" ").filter(Boolean);if(!w.length)return[];const o=[];
  for(const v of CATAL.values()){const p=parole(v);if(!w.every(x=>p.some(y=>x.length<3?y==x:y.startsWith(x)||x.length>4&&y.length>3&&(y.startsWith(x.slice(0,-1))||v.s.startsWith("TS:")&&x.startsWith(y)))))continue;
    const n=nomiDi(v),t=w.join(" ");o.push([n.includes(t)||nrm(v.s)==t?0:n.some(x=>x.startsWith(t))||nrm(v.parole).startsWith(t)?1:2,v])}
  return o.sort((a,b)=>a[0]-b[0]).map(x=>x[1])}
/* cose senza un prezzo quotato su Yahoo: si dice perche' e si propone il tema con le aziende */
const SENZA=[[/^(tungst|wolfram|volfram)/,"tungsteno"],[/^(cobalt|kobalt)/,"nichel"],[/^(litio|lithium)$/,"litio"],[/^(terre|terres|tierras|rare|seltene|neodim|neodym|disprosi|dysprosi|terbi|lantani|lanthan|praseodi|samari|scandi)/,"terrerare"],
 [/^(antimon|gallio|gallium|galio|germanio|germanium|indio|indium|telluri|beril|beryll|bismut|tantal|niobi|selenio|selenium)/,"metallirari"],[/^(vanadi|molibd|molybd|mangan|cromo|chrom)/,"leghe"],[/^(titanio|titanium|titane|titan)$/,"titanio"],[/^(grafit|graphit)/,"grafite"],
 [/^(elio|helium|helio|neon|argon|kripton|krypton|xeno)$/,"gasindustriali"],[/^(rodio|rhodium|iridi|ruteni|rutheni|osmi)/,"platino"],[/^(diamant|diamond)/,"gioielli"],[/^(fertilizz|fertiliz|potass|fosfat|phosphat|urea|dunger)/,"fertilizzanti"],[/^(idrogen|hidrogen|hydrogen|wasserstoff)/,"idrogeno"],[/^(elettricita|electricity|electricidad|electricite|strom|pun)$/,"reti"],[/^(silicio|silicon|silicium|polisilicio)$/,"solare"]];
const OBBL=/^(btp|bot|cct|bund|oat|bono|bonos|bond|obbligazion|obligacion|obligation|anleihe)|^(it|xs|de|fr|es|us|eu)\d[a-z0-9]{9}$/;
const TIPO={ETF:"ETF",Fondo:"Fondo",Indice:"Indice",Future:"Future",Valuta:"Valuta",Criptovaluta:"Criptovaluta"};
let trovati=[];
const rigaS=x=>{const i=trovati.push(x)-1,gia=titoli.some(t=>t.s==x.s);return`<div class="res str"><div><b data-t="${esc(x.nome)}">${esc(x.nome)}</b><span class="pic tenue">${esc([finta(x.s)?"":x.s,x.tipo?L(TIPO[x.tipo]):L(x.titolo),x.borsa].filter(Boolean).join(" · "))}</span></div><button data-ved="${i}">${L("Andamento")}</button>${finta(x.s)?"":`<button data-conf="${i}" ${gia?"disabled":""} aria-label="${esc(L("Aggiungi {0} al confronto",x.nome))}">${gia?"✓":"+"}</button>${stella(x)}`}</div>`};
const daCat=v=>({s:v.s,nome:eFX(v.s)?`${NM(v.nome)} (${v.s.slice(3)})`:v.s.startsWith("TS:")?`${NM(v.nome)}: ${L("titoli di Stato a 10 anni")}`:L(v.nome),titolo:v.titolo,cat:true});
/* due riquadri: sopra le aziende il catalogo, sotto gli strumenti trovati su Yahoo. Rende quanti risultati ha mostrato */
window.cercaStrumenti=async(q,vale)=>{trovati=[];const A=$("#cat"),B=$("#alt");A.innerHTML=B.innerHTML=$("#obb").innerHTML="";await catalogo;if(!vale())return 0;
  const w=nrm(q).split(" "),nota=[];
  // per "btp 2035 4,15%" il catalogo cerca solo "btp": anno e cedola servono alle singole obbligazioni
  let c=nelCatalogo(w.some(x=>OBBL.test(x)||/^(titol|stato|state|govern|staat|etat|estado)/.test(x))?q.replace(/\b(20|21)\d\d\b|\d+([.,]\d+)?\s*%|\d+[.,]\d+/g," "):q);
  if(w.some(x=>OBBL.test(x)))c=[...c.filter(v=>v.s.startsWith("TS:")),...c.filter(v=>!v.s.startsWith("TS:"))];
  if(c.some(v=>v.s=="TUG=F")){let ok=false;try{await api("/api/strumento?s=TUG%3DF");ok=true}catch{}if(!vale())return 0;if(!ok)c=c.filter(v=>v.s!="TUG=F")}
  const sz=c.length&&nomiDi(c[0]).includes(nrm(q))?null:SENZA.find(([r])=>w.some(x=>r.test(x)));
  if(sz)nota.push(`<p class="pic nq">${esc(sz[1]=="tungsteno"?L("Il tungsteno ha un future in borsa solo da dicembre 2026 e Yahoo Finance non ne fornisce ancora il prezzo. Puoi seguire le aziende che lo producono o lo usano."):L("Per \"{0}\" Yahoo Finance non fornisce un prezzo quotato. Puoi seguire le aziende collegate.",q))} <button class="pill" data-tema="t:${sz[1]}">${esc(NOME("t:"+sz[1]))}</button></p>`);
  let obbl=w.some(x=>OBBL.test(x));
  if(obbl&&w.length==1&&/\d/.test(w[0])){try{obbl=!(await api("/api/cerca?q="+encodeURIComponent(q))).length}catch{}if(!vale())return 0} // un ISIN puo' essere di un'azione
  if(obbl&&!c.length&&!(w.length==1&&/\d/.test(w[0])))c=nelCatalogo("obbligazioni").filter(v=>/^Obbl|^Titoli di Stato/.test(v.nome));
  A.innerHTML=nota.join("")+(c.length?`<span class="pic tenue">${L("Mercati, materie prime e valute")}</span>`+c.slice(0,8).map(v=>rigaS(daCat(v))).join("")+(c.length>8?`<button data-tutticat="1">${L("Mostra altre {0}",c.length-8)}</button>`:""):"");
  const tc=A.querySelector("[data-tutticat]");if(tc)tc.onclick=()=>{tc.insertAdjacentHTML("beforebegin",c.slice(8).map(v=>rigaS(daCat(v))).join(""));tc.remove()};
  const nob=await obbligazioni(q,vale);if(!vale())return 0;
  let y=[];try{y=await api("/api/strumenti?q="+encodeURIComponent(q))}catch{}if(!vale())return 0;
  const noti=new Set(c.map(v=>v.s));y=y.filter(x=>!noti.has(x.s));
  if(y.length){const n=8,tab=k=>{B.innerHTML=`<span class="pic tenue">${L("ETF, fondi, indici, futures, valute e cripto")}</span>`+y.slice(0,k).map(rigaS).join("")+(y.length>k?`<button data-piu="1">${L("Mostra altre {0}",y.length-k)}</button>`:"");const b=B.querySelector("[data-piu]");if(b)b.onclick=()=>tab(99)};tab(n)}
  return c.length+y.length+nota.length+nob};
/* singole obbligazioni: elenco della BCE. Il prezzo si apre nel browser, perche' le borse non ne permettono la lettura automatica */
const BORSE={IT:"Borsa Italiana",ES:"BME",FR:"Euronext",BE:"Euronext",NL:"Euronext",PT:"Euronext",IE:"Euronext"};
const pct=(v,m)=>nf(v,Math.max(m,(String(+v.toFixed(3)).split(".")[1]||"").length));
const rigaO=x=>{const ced=x.var?L("cedola variabile"):x.ced?L("cedola {0}%",pct(x.ced,0)):L("senza cedola"),n=x.stato?x.sigla||`${L("Titolo di Stato")} ${x.paese?PAESE(x.paese):""}`:x.nome;
  return`<div class="res str ob"><div><b data-t="${esc(x.nome)}">${esc(n)}${x.ced&&!x.var?" "+pct(x.ced,2)+"%":""} ${x.scad.slice(0,4)}</b><span class="pic tenue">${esc([L("scade il {0}",data(x.scad)),ced,x.val,x.isin].join(" · "))}</span></div><a target="_blank" rel="noopener noreferrer" href="https://www.google.com/search?q=${encodeURIComponent(x.isin+" "+(x.stato&&BORSE[x.paese]||(x.isin.startsWith("IT")?"Borsa Italiana":"Börse Frankfurt")))}">${L("Vedi il prezzo")}</a></div>`};
async function obbligazioni(q,vale){const O=$("#obb");let r;
  for(let i=0;i<20;i++){try{r=await api("/api/obbligazioni?q="+encodeURIComponent(q))}catch{return 0}if(!vale())return 0;if(r.stato!="scarico")break;
    if(OBBL.test(nrm(q).split(" ")[0])||i>2)O.innerHTML=`<span class="pic tenue">${L("Scarico l'elenco delle obbligazioni dalla BCE…")}</span>`;await new Promise(f=>setTimeout(f,700));if(!vale())return 0}
  if(r.stato=="errore"&&nrm(q).split(" ").some(x=>OBBL.test(x))){O.innerHTML=`<p class="pic nq">${L("L'elenco delle obbligazioni della BCE non è disponibile ora. Riprova tra poco.")}</p>`;return 1}
  if(!r.n){O.innerHTML="";return 0}
  const tab=k=>{O.innerHTML=`<span class="pic tenue">${L("Obbligazioni: {0}",nf(r.n,0))} · ${L("fonte BCE, {0}. L'elenco non è completo e non contiene prezzi.",data(r.data))}</span>`+r.voci.slice(0,k).map(rigaO).join("")+(r.voci.length>k?`<button data-piu="1">${L("Mostra altre {0}",r.voci.length-k)}</button>`:r.n>r.voci.length?`<span class="pic tenue">${L("Per vedere le altre aggiungi l'anno di scadenza o la cedola, per esempio: BTP 2035.")}</span>`:"");
    const b=O.querySelector("[data-piu]");if(b)b.onclick=()=>tab(80)};tab(6);return r.n}
window.svuotaStrumenti=()=>{$("#cat").innerHTML=$("#obb").innerHTML=$("#alt").innerHTML=""};
$("#pannello").addEventListener("click",e=>{const v=e.target.dataset?.ved,k=e.target.dataset?.conf,t=e.target.dataset?.tema;
  if(t){svuotaStrumenti();$("#aree").innerHTML=`<button class="nudo" data-tutti-temi="1">‹ ${L("Tutti i temi e settori")}</button>`;apriArea(t)}
  if(k!=null){const x=trovati[k];aggiungi({s:x.s,nome:x.nome});e.target.disabled=true;e.target.textContent="✓"}
  if(v!=null)vedi(trovati[v])});
/* cambiare base: la moneta che diventa base lascia il posto, tra quelle scelte, alla base di prima */
async function cambiaBase(b){const v=base;if(b==v)return;base=b;mem.set("ct-mbase",b);const i=sel.indexOf("FX:"+b);if(i>=0){sel[i]="FX:"+v;posti["FX:"+v]=posti["FX:"+b];delete posti["FX:"+b];salvaSel()}
  delete Q.monete;delete err.monete;griglie();$("#mbase")?.focus();grafico();await caricaG("monete");griglie();grafico()}
$("#gruppi").addEventListener("change",e=>{if(e.target.id=="mbase")cambiaBase(e.target.value)});
/* per i fondi: dal catalogo solo cio' che ha un prezzo; una moneta diventa il suo cambio con l'euro (l'euro, con il dollaro) */
window.catalogoPrezzi=async q=>{await catalogo;return nelCatalogo(q).filter(v=>!v.s.startsWith("TS:")&&v.g!="tassi").map(v=>{const c=eFX(v.s)?v.s.slice(3):null;return{s:!c?v.s:c=="EUR"?"EURUSD=X":c+"EUR=X",nome:daCat(v).nome}})};
window.vediMercati=x=>vedi(x);
async function vedi(x){if(x.s=="FX:"+base){const n=base=="EUR"?"USD":"EUR";base=n;mem.set("ct-mbase",n);sel=sel.filter(s=>s!="FX:"+n);delete Q.monete}
  if(!CATAL.has(x.s)&&!miei.some(m=>m.s==x.s)){miei=[{s:x.s,nome:x.nome},...miei].slice(0,12)}accendi(x.s);salvaSel();apri(false);vai(1);$("#mercati").scrollTop=0;
  const g=CATAL.get(x.s)?.g;if(g&&!apertiG.has(g)){apertiG.add(g);mem.set("ct-mgr",[...apertiG])}if(partita){if(g){if(!Q[g])await caricaG(g)}else await caricaMiei();griglie();grafico()}}

$("#mper").onclick=e=>{const k=e.target.dataset.k;if(k){perM=k;mem.set("ct-mper",k);griglie();grafico()}};
$("#tgiorno").onclick=e=>{const k=e.target.dataset.k;if(k){giorno=k;delGiorno();if(!liste[k])prendiLista(k)}};
$("#giorno").onclick=e=>{const b=e.target.closest("[data-g]");if(b){aggiungi(liste[giorno][b.dataset.g]);delGiorno()}};

/* ---------- notizie ---------- */
const CAT={banche:"Banche centrali e tassi",mercati:"Borse",conflitti:"Conflitti",politica:"Politica",tecnologia:"Tecnologia e IA",energia:"Energia e materie prime",aziende:"Aziende",economia:"Economia"};
let N=null,cat="",aperteN=new Set(),viste=null,nuove=new Set(),ingl=mem.get("ct-ingl",true),tradotti=new Map(),motore=null,statoT=null,errN="",giroT=0;
const servono=()=>LG!="en"&&ingl;
const fa=s=>{const m=(new Date(s)-Date.now())/60000,f=new Intl.RelativeTimeFormat(LOC(),{numeric:"auto",style:"short"});return m>-60?f.format(Math.min(0,Math.round(m)),"minute"):m>-1440?f.format(Math.round(m/60),"hour"):f.format(Math.round(m/1440),"day")};
const T=x=>x.lingua=="en"&&LG!="en"?tradotti.get(LG+x.id):null;
function notizieHtml(){$("#ningl").hidden=LG=="en";$("#ningl input").checked=ingl;
  if(!N){$("#nlista").innerHTML=`<p class="tenue">${errN?esc(errN):L("Cerco le ultime notizie…")}</p>`;$("#ncat").innerHTML=$("#nora").textContent=$("#nfonti").textContent="";return}
  const c=Object.keys(CAT).filter(k=>N.voci.some(v=>v.cat==k));if(cat&&!c.includes(cat))cat="";
  $("#nora").textContent=L("Aggiornate alle {0}. Si aggiornano da sole ogni 5 minuti.",N.ora);
  $("#ncat").innerHTML=[["",L("Tutte")],...c.map(k=>[k,L(CAT[k])])].map(([k,n])=>`<button class="pill" data-c="${k}" aria-pressed="${k==cat}">${n}</button>`).join("");
  const V=N.voci.filter(v=>!cat||v.cat==cat);
  $("#nlista").innerHTML=V.map(v=>{const t=T(v),stra=v.lingua!=LG;
    return`<details class="not" data-n="${v.id}" ${aperteN.has(v.id)?"open":""}><summary><b lang="${t||!stra?LG:v.lingua}">${esc(t?t.titolo:v.titolo)}</b><span>${nuove.has(v.id)?`<span class="nuova">${L("Nuova")}</span> · `:""}${esc(v.fonte)} · ${fa(v.data)} · ${L(CAT[v.cat])}</span></summary>
    <div><p>${esc((t?t.testo:v.testo)||L("Il giornale non fornisce una descrizione: apri l'articolo per leggerlo."))}</p>${t?`<p class="pic tenue">${L("Tradotto automaticamente, può contenere errori. Titolo originale:")} <span lang="en">${esc(v.titolo)}</span></p>`:""}
    <p><a href="${esc(v.url)}" target="_blank" rel="noopener noreferrer">${esc(L("Leggi l'articolo su {0}",v.fonte))}</a>${v.altre.length?`<span class="pic tenue"> · ${L("Ne parlano anche:")} ${v.altre.map(a=>`<a href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">${esc(a.fonte)}</a>`).join(", ")}</span>`:""}</p></div></details>`}).join("")||`<p class="tenue">${L("Nessuna notizia recente dai giornali consultati.")}</p>`;
  $("#nfonti").textContent=(N.fonti.length?L("Fonti: {0}.",N.fonti.join(", ")):"")+(N.mancanti.length?" "+L("Non raggiungibili ora: {0}.",N.mancanti.join(", ")):"")}
async function prendiNotizie(){const l=LG;try{const r=await api("/api/notizie?l="+[LG,...(servono()?["en"]:[])].join());if(l!=LG)return;
    nuove=viste?new Set(r.voci.filter(v=>!viste.has(v.id)).map(v=>v.id)):new Set();viste=new Set([...(viste||[]),...r.voci.map(v=>v.id)]);N=r;errN=""}catch(e){errN=e.message}
  notizieHtml();traduci()}
/* traduzione dall'inglese: modello di Mozilla, eseguito qui dentro */
function avvisoT(){const D=$("#trad"),s=statoT?.stato;D.hidden=!servono()||!N||s=="pronta"||!s||s=="assente";
  if(D.hidden)return;D.innerHTML=s=="scarico"?L("Scarico il traduttore: {0}%",statoT.perc||0):`${s=="errore"?L("Il traduttore non si è scaricato, oppure il file non era quello originale ed è stato rifiutato."):L("Le notizie in inglese si possono tradurre sul tuo PC con il traduttore di Firefox (Mozilla). Si scarica una volta sola: {0} MB.",statoT.mb)}<br><button data-scarica="1">${s=="errore"?L("Riprova"):L("Scarica il traduttore")}</button>`}
async function chiediT(avvia){try{statoT=await api(`/api/traduttore?l=${LG}${avvia?"&avvia=1":""}`)}catch{statoT=null}avvisoT();if(statoT?.stato=="scarico")setTimeout(()=>chiediT(),700);else if(avvia||statoT?.stato=="pronta")traduci(true)}
async function creaMotore(l){const{LatencyOptimisedTranslator,TranslatorBacking}=await import("./trad/translator.js");
  class Locale extends TranslatorBacking{async loadModelRegistery(){return[{from:"en",to:l,files:{model:{name:"model"},lex:{name:"lex"},vocab:{name:"vocab"}}}]}
    async fetch(p){const r=await fetch(`/api/modello?l=${l}&p=${p}`);if(!r.ok)throw Error("modello");return r.arrayBuffer()}}
  const o={pivotLanguage:null}; // le opzioni passano al worker: niente funzioni qui dentro
  return new LatencyOptimisedTranslator(o,new Locale(o))}
let fila=Promise.resolve();
function traduci(gia){if(!servono()||!N)return;if(!statoT||statoT.l!=LG&&!gia){return chiediT().then(()=>{if(statoT)statoT.l=LG})}
  if(statoT.stato!="pronta")return;const g=++giroT,l=LG;
  fila=fila.then(async()=>{try{if(g!=giroT)return;if(motore?.l!=l){motore?.t.delete().catch(()=>{});motore={l,t:await creaMotore(l)}}
    let n=0;for(const v of N.voci){if(g!=giroT)return;if(v.lingua!="en"||tradotti.has(l+v.id))continue;
      const f=async x=>x?(await motore.t.translate({from:"en",to:l,text:x,html:false})).target.text:"";
      tradotti.set(l+v.id,{titolo:await f(v.titolo),testo:await f(v.testo)});if(++n%6==0)notizieHtml()}
    if(n)notizieHtml()}catch(e){console.log("Traduzione non riuscita",e);motore=null}})}
$("#nlista").addEventListener("toggle",e=>{const k=e.target.dataset?.n;if(k)e.target.open?aperteN.add(k):aperteN.delete(k)},true);
$("#ncat").onclick=e=>{const k=e.target.dataset.c;if(k!=null){cat=k;notizieHtml()}};
$("#ningl input").onchange=e=>{ingl=e.target.checked;mem.set("ct-ingl",ingl);prendiNotizie();avvisoT()};
$("#trad").onclick=e=>{if(e.target.dataset.scarica)chiediT(true)};
$("#nagg").onclick=()=>{prendiNotizie();mercatiTutti()};

/* ---------- aggiornamento: solo mentre la schermata e' visibile ---------- */
let partita=false;const visibile=()=>pagina==1&&!document.hidden;
const giro=()=>{if(visibile()&&Date.now()-ultimo>290000){ultimo=Date.now();mercatiTutti();prendiNotizie()}};
addEventListener("pagina",()=>{if(pagina!=1)return;if(!partita){partita=true;griglie();grafico();delGiorno();nota();notizieHtml()}else delGiorno();giro()});
document.addEventListener("visibilitychange",giro);setInterval(giro,20000);
addEventListener("lingua",()=>{statoT=null;if(!partita)return;griglie();grafico();delGiorno();nota();N=null;viste=null;notizieHtml();avvisoT();prendiNotizie()});
addEventListener("resize",()=>{if(partita){clearTimeout(timerM);timerM=setTimeout(grafico,150)}});
}
