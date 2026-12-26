/* StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only */
"use strict";
/* ---------- seconda schermata: mercati e notizie ---------- */
{
const GR=[["indici","Indici di borsa"],["futures","Futures sugli indici e sui tassi"],["materie","Materie prime"],["valute","Valute"],["cripto","Criptovalute"],["tassi","Titoli di Stato USA: rendimenti"]];
const PM=[["5g","5 g"],["1m","1 m"],["6m","6 m"],["ytd","Inizio anno"],["1a","1 anno"]];
const Q={},err={};let sel=mem.get("ct-msel",["FTSEMIB.MI","^GSPC","GC=F"]),perM=mem.get("ct-mper","6m"),giorno="rialzi",liste={},ultimo=0,timerM;
if(!Array.isArray(sel))sel=[];const posti={};
const tutti=()=>GR.flatMap(([g])=>Q[g]||[]),tasso=x=>(Q.tassi||[]).includes(x),nome=x=>L(x.nome)+((Q.futures||[]).includes(x)?" fut.":"");
const posto=s=>{if(!posti[s]){const o=new Set(sel.filter(k=>k!=s).map(k=>posti[k]));let n=1;while(o.has(n))n++;posti[s]=n}return posti[s]};
/* i periodi usano le stesse regole del confronto titoli: 5 g = 5 sedute, gli altri = mesi di calendario */
const taglio=(x,p)=>tratto(x,p);
function mini(x){const i=taglio(x,perM),c=x.c.slice(i);if(c.length<2)return"";const a=Math.min(...c),b=Math.max(...c)-a||1,W=140;
  return`<svg viewBox="0 0 ${W} 30" preserveAspectRatio="none" aria-hidden="true"><polyline points="${c.map((v,j)=>`${(j/(c.length-1)*W).toFixed(1)},${(28-(v-a)/b*26).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--${c.at(-1)>=c[0]?"su":"giu"})" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`}
const valore=(x,g)=>tasso(x)?nf(x.c.at(-1),2)+"%":nf(x.c.at(-1),g=="valute"&&x.c.at(-1)<20?4:2);
const varia=x=>{const a=x.c.at(-1),b=x.c.at(-2);return tasso(x)?{v:a-b,t:L("{0} pb",(a>b?"+":a<b?"−":"")+nf(Math.abs(a-b)*100,1))}:{v:a-b,t:perc((a/b-1)*100,2)}};
function griglie(){$("#gruppi").innerHTML=GR.map(([g,n])=>`<div><h2>${L(n)}</h2>${Q[g]?`<div class="quot">${Q[g].map(x=>{const v=varia(x),on=sel.includes(x.s);
   return`<button class="qm" data-s="${esc(x.s)}" aria-pressed="${on}" title="${esc(L("Ultimo dato: {0}",data(x.d.at(-1))))}"><span class="n">${on?`<span class="pt" style="background:var(--s${posto(x.s)})"></span>`:""}${esc(L(x.nome))}</span><b>${valore(x,g)}</b><span class="v ${cls(v.v)}">${v.t}</span>${mini(x)}</button>`}).join("")}</div>`:`<p class="tenue">${err[g]?esc(err[g]):L("Carico…")}</p>`}</div>`).join("")}
function grafico(){tabs("#mper",PM,perM);const X=tutti(),S=sel.map(s=>X.find(x=>x.s==s)).filter(Boolean).map(x=>{const i=taglio(x,perM);
   return{t:{s:nome(x),posto:posto(x.s),dati:{valuta:tasso(x)?"%":""}},pts:x.c.slice(i).map((v,j)=>({x:+new Date(x.d[i+j]+"T12:00"),y:(v/x.c[i]-1)*100,q:x.d[i+j],v}))}});
  linee($("#mg"),S,perM=="5g"?"1m":perM,[],sel.length?L("Carico…"):L("Scegli almeno un riquadro qui sotto."))}
function delGiorno(){tabs("#tgiorno",[["rialzi","Rialzi"],["ribassi","Ribassi"],["scambi","Più scambiati"]],giorno);const l=liste[giorno];
  $("#giorno").innerHTML=!l?`<p class="tenue">${L("Carico…")}</p>`:l.err?`<p class="tenue">${esc(l.err)}</p>`:l.map((x,i)=>`<div class="res"><div><b title="${esc(x.nome)}">${esc(x.nome)}</b><span class="pic tenue">${esc(x.s)}</span></div><div class="n pic">${x.prezzo==null?"":nf(x.prezzo,2)+" $"}<br><span class="${cls(x.var)}">${perc(x.var,2)}</span></div><button data-g="${i}" ${titoli.some(t=>t.s==x.s)?"disabled":""} aria-label="${esc(L("Aggiungi {0} al confronto",x.nome))}" title="${esc(L("Aggiungi {0} al confronto",x.nome))}">${titoli.some(t=>t.s==x.s)?"✓":"+"}</button></div>`).join("")}
async function prendiLista(k){try{liste[k]=await api("/api/giorno?l="+k)}catch(e){if(!Array.isArray(liste[k]))liste[k]={err:e.message}}if(k==giorno)delGiorno()}
const nota=()=>$("#mnota").textContent=L("Dati Yahoo Finance, anche in ritardo di 15 minuti o più. I riquadri mostrano la variazione dall'ultima chiusura; per i rendimenti è in punti base (pb).")+(ultimo?" "+L("Aggiornato alle {0}, si aggiorna da solo ogni 5 minuti.",new Date(ultimo).toLocaleTimeString(LOC(),{hour:"2-digit",minute:"2-digit"})):"");
async function mercatiTutti(){for(const[g]of GR){try{Q[g]=await api("/api/mercati?g="+g);delete err[g]}catch(e){err[g]=e.message}griglie();grafico()}
  await prendiLista(giorno);for(const k in liste)if(k!=giorno)delete liste[k];ultimo=Date.now();nota()}
$("#gruppi").onclick=e=>{const b=e.target.closest("[data-s]");if(!b)return;const s=b.dataset.s;
  if(sel.includes(s)){sel=sel.filter(x=>x!=s);delete posti[s]}else{if(sel.length>=8){const v=sel.shift();delete posti[v]}sel.push(s)}
  mem.set("ct-msel",sel);griglie();grafico();document.querySelector(`#gruppi [data-s="${CSS.escape(s)}"]`)?.focus({preventScroll:true})};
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
