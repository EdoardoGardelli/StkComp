/* StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only */
"use strict";
/* ---------- terza schermata: preferiti e fondi personali ---------- */
{
const PF=[["5g","5 g"],["1m","1 m"],["6m","6 m"],["ytd","Inizio anno"],["1a","1 anno"],["5a","5 anni"],["tutto","Dall'inizio"]];
const VALUTE=["EUR","USD","GBP","CHF","JPY","CAD","AUD","SEK","NOK","DKK","PLN","CNY"];
/* fondo: {id, nome, tipo: "p" percentuali | "a" acquisti, valuta, voci: [{s, nome, peso} | {s, nome, q, d, p}]} */
let F=mem.get("ct-fondi",[]);F=(Array.isArray(F)?F:[]).filter(f=>f?.id&&Array.isArray(f.voci)&&(f.tipo=="p"||f.tipo=="a"));
let att=mem.get("ct-fsel",null),perF=mem.get("ct-fper","1a"),mon=mem.get("ct-fmon","p"),partita=false,ultimo=0;
if(!PF.some(p=>p[0]==perF))perF="1a";
const R={},P={};                                  // risultati dei fondi per id, prezzi dei preferiti per simbolo
const salvaF=()=>{mem.set("ct-fondi",F);mem.set("ct-fsel",att)};
const soldi=(v,f)=>(v<0?"−":"")+nf(Math.abs(v),2)+" "+f.valuta,piu=(v,f)=>(v>0?"+":"")+soldi(v,f);
const oggiIso=()=>{const d=new Date();return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`};

/* ---------- conti: li fa il programma, con i prezzi di Yahoo ---------- */
async function chiedi(f){let r;try{r=await fetch("/api/fondo",{method:"POST",headers:{"X-StkComp":"1"},body:JSON.stringify({tipo:f.tipo,valuta:f.valuta,voci:f.voci.map(v=>f.tipo=="p"?{s:v.s,peso:v.peso}:{s:v.s,q:v.q,d:v.d,p:v.p??null})})})}
  catch{throw Error(L("Il programma non risponde: chiudi l'app e riaprila."))}
  const j=await r.json();if(!r.ok)throw Object.assign(errSrv(j),{dati:r.status==400||r.status==404});return j}
async function calcola(f){const k=JSON.stringify(f.voci)+f.tipo+f.valuta;try{const D=await chiedi(f);if(!F.includes(f)||k!=JSON.stringify(f.voci)+f.tipo+f.valuta)return R[f.id]?.D;R[f.id]={D}}catch(e){R[f.id]={D:R[f.id]?.D,err:e.message};throw e}return R[f.id].D}
/* per il confronto: come un titolo, senza bilanci */
window.datiFondo=async id=>{const f=F.find(x=>x.id==id);if(!f)throw Error(L("Questo fondo non esiste più."));const D=await calcola(f);return{nome:f.nome,valuta:"",quota:D.v?D.v.at(-1):D.c.at(-1),d:D.d,c:D.c}};

/* ---------- preferiti ---------- */
function mini(c){if(c.length<2)return"";const a=Math.min(...c),b=Math.max(...c)-a||1;
  return`<svg viewBox="0 0 140 30" preserveAspectRatio="none" aria-hidden="true"><polyline points="${c.map((v,j)=>`${(j/(c.length-1)*140).toFixed(1)},${(28-(v-a)/b*26).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--${c.at(-1)>=c[0]?"su":"giu"})" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`}
function preferiti(){$("#plista").innerHTML=pref.map(x=>{const D=P[x.s],r=D?.c&&rend(D,"1g").v,c=titoli.some(t=>t.s==x.s);
  return`<div class="pr">${stella(x)}<div><b data-t="${esc(x.nome)}">${esc(x.nome)}</b><span class="s pic tenue">${esc(x.s)}</span></div>${D?.c?mini(D.c.slice(tratto(D,"6m"))):"<span></span>"}
  <div class="n">${D?.c?`<div data-v="${esc(D.valuta)}" data-h="prezzo">${nf(D.c.at(-1),2)}</div><div data-h="variazione" class="pic ${cls(r)}">${perc(r,2)}</div>`:`<span class="pic ${D?.err?"err":"tenue"}" ${D?.err?`data-t="${esc(D.err)}"`:""}>${D?.err?L("n.d."):L("Carico…")}</span>`}</div>
  <button data-pc="${esc(x.s)}" ${c?"disabled":""} aria-label="${esc(L("Aggiungi {0} al confronto",x.nome))}">${c?"✓":"+"}</button></div>`}).join("")||`<p class="tenue" style="margin-top:12px">${L("Ancora nessun preferito. Cerca un titolo qui sopra e clicca sulla stella accanto al nome.")}</p>`;
  $("#pnota").textContent=pref.length?L("Variazione dall'ultima chiusura; la linea mostra gli ultimi 6 mesi.")+(pref.length>=MAXPREF?" "+L("Hai raggiunto il massimo di {0} preferiti.",MAXPREF):""):""}
async function prezziPref(tutti){await Promise.all(pref.filter(x=>tutti||!P[x.s]?.c).map(async x=>{try{P[x.s]=await api("/api/strumento?s="+encodeURIComponent(x.s))}catch(e){if(!P[x.s]?.c)P[x.s]={err:e.message}}}));preferiti()}
$("#plista").onclick=e=>{const s=e.target.closest("[data-pc]")?.dataset.pc;if(!s)return;aggiungi(pref.find(x=>x.s==s));preferiti()};
addEventListener("preferiti",()=>{if(!partita)return;preferiti();prezziPref()});

/* ---------- elenco dei fondi ---------- */
const taglioF=(D,p)=>p=="tutto"?0:tratto(D,p);
function elenco(){$("#flista").innerHTML=F.map(f=>{const{D,err}=R[f.id]||{},r=D&&rend(D,"1g").v;
  return`<button class="qm" data-fo="${f.id}" aria-pressed="${f.id==att}"><span class="n">${esc(f.nome)}</span><b>${D?f.tipo=="a"?soldi(D.v.at(-1),f):nf(D.c.at(-1),2):err?L("n.d."):"…"}</b><span class="v ${cls(r)}">${D?perc(r,2):""}</span>${D?mini(D.c.slice(taglioF(D,perF))):""}</button>`}).join("")
  ||`<p class="tenue">${L("Un fondo personale riunisce più titoli e ne mostra l'andamento complessivo, come se fosse uno solo. Puoi indicare le percentuali, oppure gli acquisti che hai fatto davvero.")}</p>`}
function dettaglio(){const f=F.find(x=>x.id==att),S=$("#fdett");S.hidden=!f;if(!f)return;const{D,err}=R[f.id]||{};
  $("#fnome").textContent=f.nome;$("#ferr").textContent=err||"";$("#ferr").hidden=!err;$("#fmon").hidden=f.tipo!="a";
  const inC=titoli.some(t=>t.f==f.id),b=S.querySelector("[data-fa=confronta]");b.disabled=inC;b.textContent=inC?L("Già nel confronto"):L("Aggiungi al confronto");
  for(const s of["#fstat","#fvista","#fg","#fnota","#ftab","#favv"])$(s).hidden=!D;if(!D){if(!err){$("#ferr").hidden=false;$("#ferr").className="tenue";$("#ferr").textContent=L("Carico i prezzi…")}return}$("#ferr").className="err";
  const box=(h,n,v,c,x)=>`<div data-h="${h}"><div class="tenue pic">${n}</div><div class="chi ${c}">${v}</div>${x?`<p class="pic ${c||"tenue"}">${x}</p>`:""}</div>`,n=D.c.length,ry=p=>rend(D,p);
  if(f.tipo=="a"){const v=D.v.at(-1),k=D.k.at(-1),g=v-k,og=D.v[n-2]==null?v-k:v-D.v[n-2]-(k-D.k[n-2]),t=D.c[n-1]-100;
    $("#fstat").innerHTML=box("f-valore",L("Valore di oggi"),soldi(v,f),"",L("Speso: {0}",soldi(k,f)))+box("f-guadagno",L("Guadagno o perdita"),piu(g,f),cls(g),perc(g/k*100,2))+box("f-oggi",L("Ultima seduta"),piu(og,f),cls(og),perc(ry("1g").v,2))+box("f-twr",L("Rendimento del fondo"),perc(t,2),cls(t),L("dal {0}",data(D.d[1]||D.d[0])))}
  else $("#fstat").innerHTML=[["1g","Ultima seduta"],["1m","Ultimo mese"],["ytd","Inizio anno"],["1a","1 anno"],["5a","5 anni"]].map(([p,t])=>{const r=ry(p);return box(p=="1g"?"f-oggi":"f-perc",L(t),perc(r.v,p=="1g"?2:1),cls(r.v),r.corto?L("dal {0}",data(r.dal)):"")}).join("");
  grafico(f,D);tabella(f,D);avvertenze(f,D)}
function grafico(f,D){tabs("#fper",PF,perF);const i=taglioF(D,perF),n=D.d.length,passo=Math.max(1,Math.floor((n-i)/500)),soldiG=f.tipo=="a"&&mon=="v";
  document.querySelectorAll("#fmon button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.mo==mon));
  const punti=y=>{const o=[];for(let j=i;j<n;j++)if(((n-1-j)%passo==0||j==i)&&y(j)!=null)o.push({x:+new Date(D.d[j]+"T12:00"),y:y(j),q:D.d[j],v:soldiG?y(j):D.c[j]});return o};
  const S=soldiG?[{t:{s:L("Valore"),posto:1,dati:{valuta:""}},pts:punti(j=>D.v[j])},{t:{s:L("Speso"),posto:10,dati:{valuta:""}},pts:punti(j=>D.k[j])}]:[{t:{s:f.nome,posto:1,dati:{valuta:""}},pts:punti(j=>(D.c[j]/D.c[i]-1)*100)}];
  const lungo=(new Date(D.d[n-1])-new Date(D.d[i]))/864e5;
  linee($("#fg"),S.filter(s=>s.pts.length),perF=="5g"||lungo<45?"1m":lungo>800?"5a":"1a",[],"",soldiG?f.valuta:null);
  $("#fnota").textContent=[soldiG?L("La linea \"Speso\" sale a ogni nuovo acquisto."):f.tipo=="a"?L("I nuovi versamenti non contano come guadagno: la linea mostra solo il movimento dei prezzi."):L("Le percentuali tornano a quelle scelte all'inizio di ogni mese."),L("Importi in {0} al cambio di ogni giorno; dividendi, commissioni e tasse esclusi.",f.valuta),perF!="tutto"&&rend(D,perF).corto?L("Dati solo dal {0}.",data(D.d[i])):"",ultimo?L("Aggiornato alle {0}, si aggiorna da solo ogni 5 minuti.",new Date(ultimo).toLocaleTimeString(LOC(),{hour:"2-digit",minute:"2-digit"})):""].filter(Boolean).join(" ")}
function tabella(f,D){const i=taglioF(D,perF),n=D.c.length,tot=D.v?.at(-1),nm=s=>f.voci.find(v=>v.s==s)?.nome||s,va=(t,j)=>t.c[j]>0&&t.c[n-1]!=null?(t.c[n-1]/t.c[j]-1)*100:null,td=(v,x)=>`<td class="${cls(v)}">${x}</td>`;
  const righe=[...D.titoli].sort((a,b)=>f.tipo=="a"?b.valore-a.valore:b.peso-a.peso);
  const per=`<th data-h="f-periodo">${L(PF.find(p=>p[0]==perF)[1])}</th>`,ora=`<th data-h="f-oggi">${L("Ultima seduta")}</th>`;
  $("#ftab").innerHTML=`<table><thead><tr><th>${L("Titolo")}</th>${f.tipo=="a"?`<th data-h="f-quantita">${L("Quantità")}</th><th data-h="f-valore">${L("Valore")}</th><th data-h="f-peso">${L("Peso")}</th><th data-h="f-guadagno">${L("Guadagno o perdita")}</th>`:`<th data-h="f-scelto">${L("Peso scelto")}</th><th data-h="f-peso">${L("Peso attuale")}</th>`}${ora}${per}</tr></thead><tbody>${righe.map(t=>{const g=t.valore-t.costo,o=va(t,n-2),pr=va(t,i);
    return`<tr><td data-t="${esc(nm(t.s))}">${esc(t.s)}<br><span class="pic tenue">${esc(nm(t.s).length>30?nm(t.s).slice(0,29).trim()+"…":nm(t.s))}</span></td>${f.tipo=="a"?`<td>${t.q.toLocaleString(LOC(),{maximumFractionDigits:6})}</td><td>${nf(t.valore,2)}</td><td>${nf(t.valore/tot*100,1)}%</td>${td(g,(g>0?"+":g<0?"−":"")+nf(Math.abs(g),2)+" · "+perc(g/t.costo*100))}`:`<td>${nf(t.peso,1)}%</td><td>${nf(t.ora,1)}%</td>`}${td(o,perc(o,2))}${td(pr,perc(pr))}</tr>`}).join("")}</tbody></table>`}
function avvertenze(f,D){const o=[];if(f.tipo=="a")f.voci.forEach((v,i)=>{const a=D.acquisti[i],val=D.titoli.find(t=>t.s==v.s)?.valuta||"";if(!a)return;
    if(a.strano)o.push(`<p class="nq pic">${esc(L("Controlla il prezzo di {0}: il {1} chiudeva a {2} {3}, tu hai scritto {4}.",v.s,data(v.d),nf(a.chiusura,2),val,nf(a.p,2)))}${val=="GBp"?" "+esc(L("Yahoo indica questo titolo in pence, cioè centesimi di sterlina.")):""}</p>`);
    if(a.fattore!=1)o.push(`<p class="pic tenue">${esc(L("{0}: dopo i frazionamenti, le {1} azioni comprate il {2} valgono come {3} di oggi.",v.s,v.q.toLocaleString(LOC()),data(v.d),(v.q*a.fattore).toLocaleString(LOC(),{maximumFractionDigits:4})))}</p>`)});
  $("#favv").innerHTML=o.join("")}
const tutto=()=>{elenco();dettaglio()};
async function aggiorna(){ultimo=Date.now();await Promise.all(F.map(f=>calcola(f).catch(()=>{}).then(tutto)))}
$("#flista").onclick=e=>{const b=e.target.closest("[data-fo]");if(!b)return;att=b.dataset.fo;salvaF();tutto();document.querySelector(`[data-fo="${att}"]`)?.focus({preventScroll:true})};
$("#fper").onclick=e=>{const k=e.target.dataset.k;if(k){perF=k;mem.set("ct-fper",k);tutto()}};
$("#fmon").onclick=e=>{const k=e.target.dataset.mo;if(k){mon=k;mem.set("ct-fmon",k);dettaglio()}};
let certo=0;
$("#fazioni").onclick=e=>{const a=e.target.dataset.fa,f=F.find(x=>x.id==att),b=e.target;if(!a||!f)return;
  if(a=="confronta"){aggiungi({s:"FONDO:"+f.id,nome:f.nome});vai(0);dettaglio()}
  if(a=="modifica")apriEd(f);
  if(a=="elimina"){if(Date.now()-certo>4000){certo=Date.now();b.textContent=L("Elimina davvero?");setTimeout(()=>{if(b.isConnected)b.textContent=L("Elimina")},4000);return}
    certo=0;b.textContent=L("Elimina");F=F.filter(x=>x!=f);delete R[f.id];if(titoli.some(t=>t.f==f.id))togli("FONDO:"+f.id);att=F[0]?.id||null;salvaF();tutto()}};

/* ---------- finestra per creare o modificare un fondo ---------- */
const D0=document.createElement("dialog");D0.id="fed";D0.className="fin";D0.setAttribute("aria-labelledby","fe-h");document.body.append(D0);
let E=null,trov=[],giroE=0,tE;
function apriEd(f){E=f?{...f,voci:f.voci.map(v=>({...v}))}:{id:null,nome:"",tipo:"p",valuta:"EUR",voci:[]};trov=[];
  D0.innerHTML=`<h2 id="fe-h">${f?L("Modifica il fondo"):L("Nuovo fondo")}</h2>
  <div class="campi"><label><span class="et" style="display:block;font-weight:600;font-size:14px;margin-bottom:6px">${L("Nome")}</span><input id="fe-n" maxlength="40" autocomplete="off" placeholder="${esc(L("Per esempio: Energia"))}"></label>
   <span class="segm" id="fe-k" role="group" aria-label="${esc(L("Come indichi i titoli"))}"><button data-tk="p">${L("Percentuali")}</button><button data-tk="a">${L("Acquisti reali")}</button></span>
   <label><span class="sr">${L("Valuta del fondo")}</span><select id="fe-c">${[...new Set([...VALUTE,E.valuta])].map(c=>`<option ${c==E.valuta?"selected":""}>${c}</option>`).join("")}</select></label></div>
  <p class="pic tenue" id="fe-s"></p><label class="sr" for="fe-q">${L("Cerca un titolo da inserire")}</label><input type="search" id="fe-q" style="margin-top:10px" autocomplete="off" placeholder="${esc(L("Cerca azioni, ETF, oro, Bitcoin, valute…"))}"><div id="fe-r"></div><div class="fila" id="fe-v"></div>
  <div class="scroll" id="fe-t"></div><div class="fila" id="fe-tot"></div><p class="err" id="fe-e" role="alert"></p><div class="fila fine"><button data-fx="via">${L("Annulla")}</button><button class="pieno" data-fx="ok">${L("Salva")}</button></div>`;
  $("#fe-n").value=E.nome;disegnaEd();if(!D0.open)D0.showModal();$("#fe-n").focus()}
function disegnaEd(){const p=E.tipo=="p";D0.querySelectorAll("[data-tk]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.tk==E.tipo));
  $("#fe-s").textContent=p?L("Scegli quanto pesa ogni titolo: il totale deve fare 100%."):L("Scrivi quantità, data e prezzo di ogni acquisto, nella valuta in cui il titolo è quotato. Se lasci vuoto il prezzo, uso la chiusura di quel giorno.");
  const veloci=[...pref,...titoli.filter(t=>!t.f)].filter((x,i,a)=>a.findIndex(y=>y.s==x.s)==i&&!E.voci.some(v=>v.s==x.s)).slice(0,14);
  $("#fe-v").innerHTML=veloci.length?`<span class="pic tenue">${L("Dai preferiti e dal confronto:")}</span>`+veloci.map(x=>`<button class="pill" data-av="${esc(x.s)}" data-an="${esc(x.nome)}" data-t="${esc(x.nome)}">+ ${esc(x.s)}</button>`).join(""):"";
  const inp=(i,k,x="",tipo="number")=>`<input type="${tipo}" ${tipo=="number"?'step="any" min="0" inputmode="decimal"':`max="${oggiIso()}" min="1990-01-01"`} data-i="${i}" data-c="${k}" value="${E.voci[i][k]??""}" aria-label="${esc(E.voci[i].s+": "+x)}" ${k=="p"?`placeholder="${esc(L("chiusura"))}"`:""}>`;
  $("#fe-t").innerHTML=!E.voci.length?`<p class="tenue pic">${L("Nessun titolo: cercane uno qui sopra.")}</p>`:`<table><thead><tr><th>${L("Titolo")}</th>${p?`<th>${L("Peso")} %</th>`:`<th>${L("Quantità")}</th><th>${L("Data")}</th><th>${L("Prezzo pagato")}</th>`}<th></th></tr></thead><tbody>${E.voci.map((v,i)=>`<tr><td data-t="${esc(v.nome)}"><b>${esc(v.s)}</b><span class="pic tenue">${esc(v.nome)}</span></td>${p?`<td>${inp(i,"peso",L("Peso"))}</td>`:`<td>${inp(i,"q",L("Quantità"))}</td><td>${inp(i,"d",L("Data"),"date")}</td><td>${inp(i,"p",L("Prezzo pagato"))}</td>`}<td style="white-space:nowrap">${p?"":`<button class="nudo pic" data-dup="${i}">${L("+ acquisto")}</button>`}<button class="x" data-del="${i}" aria-label="${esc(L("Togli {0}",v.s))}">×</button></td></tr>`).join("")}</tbody></table>`;totale()}
function totale(){if(E.tipo!="p"||!E.voci.length){$("#fe-tot").innerHTML="";return}const t=E.voci.reduce((a,v)=>a+(v.peso||0),0),ok=Math.abs(t-100)<=.05;
  $("#fe-tot").innerHTML=`<span class="${ok?"":"err"}" style="font-size:14px">${L("Totale: {0}%",nf(t,Math.abs(t-Math.round(t))<.005?0:2))}</span><span class="fila"><button class="pic" data-fx="uguali">${L("Parti uguali")}</button>${!ok&&t>0?`<button class="pic" data-fx="cento">${L("Porta a 100%")}</button>`:""}</span>`}
/* arrotonda a due decimali e mette la differenza sul titolo piu' pesante, cosi' il totale e' 100 esatto */
function aCento(w){const t=w.reduce((a,b)=>a+b,0),r=w.map(x=>Math.round(x/t*1e4)/100),k=r.indexOf(Math.max(...r));r[k]=Math.round((r[k]+100-r.reduce((a,b)=>a+b,0))*100)/100;E.voci.forEach((v,i)=>v.peso=r[i])}
function metti(x){if(E.voci.length>=40){$("#fe-e").textContent=L("Un fondo può avere al massimo {0} righe.",40);return}if(E.tipo=="p"&&E.voci.some(v=>v.s==x.s))return;
  E.voci.push({s:x.s,nome:x.nome||x.s,...(E.tipo=="p"?{}:{d:oggiIso()})});$("#fe-e").textContent="";disegnaEd();const r=D0.querySelectorAll("#fe-t tbody tr");r[r.length-1]?.querySelector("input")?.focus()}
async function cercaE(){const q=$("#fe-q").value.trim(),n=++giroE,B=$("#fe-r");if(q.length<2){B.innerHTML="";return}B.innerHTML=`<p class="tenue pic">${L("Cerco…")}</p>`;
  const r=await Promise.allSettled([catalogoPrezzi(q),api("/api/cerca?q="+encodeURIComponent(q)),api("/api/strumenti?q="+encodeURIComponent(q))]);if(n!=giroE||!D0.open)return;
  const[c,a,s]=r.map(x=>x.value||[]);trov=[...a.slice(0,6),...c.slice(0,6),...s,...a.slice(6)].filter((x,i,l)=>l.findIndex(y=>y.s==x.s)==i).slice(0,24);
  B.innerHTML=trov.map((x,i)=>`<div class="res"><div><b data-t="${esc(x.nome)}">${esc(x.nome)}</b><span class="pic tenue">${esc([x.s,x.borsa].filter(Boolean).join(" · "))}</span></div><button data-ag="${i}" aria-label="${esc(L("Inserisci {0} nel fondo",x.nome))}">+</button></div>`).join("")||`<p class="tenue pic">${esc(r.every(x=>x.status=="rejected")?r[1].reason.message:L("Nessun risultato per \"{0}\". Prova con il nome completo o con il simbolo.",q))}</p>`}
D0.addEventListener("input",e=>{const x=e.target,d=x.dataset;if(x.id=="fe-q"){clearTimeout(tE);tE=setTimeout(cercaE,400);return}if(x.id=="fe-n"){E.nome=x.value;return}
  if(d.c){E.voci[d.i][d.c]=d.c=="d"?x.value:x.value===""?undefined:+x.value;if(d.c=="peso")totale()}});
D0.addEventListener("change",e=>{if(e.target.id=="fe-c")E.valuta=e.target.value});
D0.addEventListener("click",async e=>{const b=e.target.closest("button");if(!b)return;const d=b.dataset;
  if(d.ag!=null){metti(trov[d.ag])}else if(d.av)metti({s:d.av,nome:d.an});
  else if(d.del!=null){E.voci.splice(d.del,1);disegnaEd()}else if(d.dup!=null){const v=E.voci[d.dup];E.voci.splice(+d.dup+1,0,{s:v.s,nome:v.nome,d:oggiIso()});disegnaEd();D0.querySelector(`[data-i="${+d.dup+1}"]`).focus()}
  else if(d.tk&&d.tk!=E.tipo){E.tipo=d.tk;if(d.tk=="p")E.voci=E.voci.filter((v,i,a)=>a.findIndex(y=>y.s==v.s)==i);else E.voci.forEach(v=>v.d??=oggiIso());$("#fe-e").textContent="";disegnaEd()}
  else if(d.fx=="via")D0.close();else if(d.fx=="uguali"){aCento(E.voci.map(()=>1));disegnaEd()}else if(d.fx=="cento"){aCento(E.voci.map(v=>v.peso||0));disegnaEd()}
  else if(d.fx=="ok")conserva(b)});
async function conserva(b){const M=$("#fe-e"),p=E.tipo=="p",no=t=>{M.textContent=t};M.textContent="";E.nome=E.nome.trim();
  if(!E.nome){no(L("Dai un nome al fondo."));$("#fe-n").focus();return}if(!E.voci.length)return no(L("Inserisci almeno un titolo."));
  const male=E.voci.findIndex(v=>p?!(v.peso>0):!(v.q>0)||!v.d||v.p!==undefined&&v.p!==null&&!(v.p>0));
  if(male>=0){no(p?L("Scrivi un peso maggiore di zero per {0}, oppure toglilo.",E.voci[male].s):L("Completa quantità e data di {0}.",E.voci[male].s));D0.querySelector(`[data-i="${male}"]`)?.focus();return}
  if(p&&Math.abs(E.voci.reduce((a,v)=>a+v.peso,0)-100)>.05)return no(L("Le percentuali devono fare 100."));
  const f={id:E.id||Date.now().toString(36)+Math.random().toString(36).slice(2,6),nome:E.nome,tipo:E.tipo,valuta:E.valuta,voci:E.voci.map(v=>p?{s:v.s,nome:v.nome,peso:v.peso}:{s:v.s,nome:v.nome,q:v.q,d:v.d,p:v.p??null})};
  b.disabled=true;b.textContent=L("Calcolo…");let D=null,err=null;try{D=await chiedi(f)}catch(e){err=e}
  b.disabled=false;b.textContent=L("Salva");if(!D0.open)return;if(err?.dati)return no(err.message); // dati da correggere: la finestra resta aperta. Se invece manca la rete si salva lo stesso
  const i=F.findIndex(x=>x.id==f.id);i>=0?F[i]=f:F.push(f);R[f.id]={D,err:err?.message};att=f.id;if(!ultimo)ultimo=Date.now();salvaF();D0.close();tutto();
  const t=titoli.find(x=>x.f==f.id);if(t){t.nome=f.nome;carica(t)}}
$("#fnuovo").onclick=()=>apriEd(null);

/* ---------- aggiornamento: solo mentre la schermata e' visibile ---------- */
const giro=()=>{if(pagina==2&&!document.hidden&&Date.now()-ultimo>290000){aggiorna();prezziPref(true)}};
addEventListener("pagina",()=>{if(pagina!=2)return;if(!F.some(f=>f.id==att))att=F[0]?.id||null;partita=true;preferiti();tutto();giro();prezziPref()});
document.addEventListener("visibilitychange",giro);setInterval(giro,20000);
addEventListener("lingua",()=>{if(D0.open)D0.close();if(partita){preferiti();tutto()}});
let tR;addEventListener("resize",()=>{if(partita){clearTimeout(tR);tR=setTimeout(dettaglio,150)}});
}
