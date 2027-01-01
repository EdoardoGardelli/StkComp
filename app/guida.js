/* StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only */
"use strict";
/* ---------- descrizioni al passaggio del cursore ----------
   Regole [selettore, testo]: vale la prima che corrisponde, partendo dall'elemento sotto il cursore e salendo.
   data-h="chiave" rimanda a VOCI_H, data-t="..." e' un testo gia' pronto (nomi lunghi, date) e si mostra per primo. */
{
const PERIODI={"1g":"Ultima seduta di borsa.","5g":"Ultime 5 sedute di borsa.","1m":"Ultimo mese.","6m":"Ultimi 6 mesi.",ytd:"Dal primo giorno dell'anno.","1a":"Ultimo anno.","5a":"Ultimi 5 anni.",tutto:"Dal primo giorno disponibile del fondo."};
const SC=["I titoli che hai scelto, a confronto.","Indici, materie prime, valute, criptovalute, ETF e notizie.","I titoli che tieni d'occhio e i fondi che costruisci tu."];
const VOCI_H={
 rendimenti:"Quanto è salito o sceso ogni titolo, in tutti i periodi.",classifica:"Punteggi per il breve, medio e lungo periodo, con i pesi che scegli tu.",aziende:"Settore, sede, data di quotazione e descrizione delle aziende.",bilanci:"Ricavi, utili, debiti e altre voci degli ultimi 5 anni.",
 settore:"Il settore in cui Yahoo Finance classifica l'azienda.",industria:"Di cosa si occupa l'azienda, più in dettaglio.",prima:"La prima data di quotazione disponibile.",paese:"Il Paese in cui l'azienda ha la sede.",borsa:"La borsa in cui è quotato questo titolo.",
 cap:"Valore in borsa: quanto vale l'intera azienda, convertito in euro.",variazione:"Variazione rispetto alla chiusura precedente. A borsa chiusa vale l'ultima seduta.",pe:"Quanti anni di utili servono per ripagare il prezzo dell'azione.",dividendo:"Quanto paga l'azienda ogni anno, in percentuale del prezzo.",dipendenti:"Quante persone lavorano nell'azienda a tempo pieno.",
 ricavi:"Quanto l'azienda incassa vendendo prodotti e servizi.",lordo:"Ricavi meno il costo diretto di ciò che l'azienda vende.",ebitda:"Guadagno prima di interessi, tasse e ammortamenti.",operativo:"Guadagno dell'attività, prima di interessi e tasse.",utile:"Quanto resta all'azienda dopo tutti i costi e le tasse.",eps:"Utile netto diviso per il numero di azioni.",margine:"Quanta parte dei ricavi diventa utile netto.",
 attivo:"Tutto ciò che l'azienda possiede.",passivo:"Tutto ciò che l'azienda deve ad altri.",patrimonio:"Ciò che resta ai soci: attività meno passività.",debito:"Soldi presi in prestito, da restituire.",cassa:"Denaro disponibile subito.",
 cfo:"Denaro generato dall'attività dell'azienda.",capex:"Denaro speso in impianti, macchinari e immobili.",fcf:"Denaro che resta dopo gli investimenti.",dividendi:"Quanto l'azienda ha pagato in tutto ai soci.",ultimo:"Variazione dell'ultimo bilancio rispetto a quello prima.",sec:"Anno preso dai bilanci depositati alla SEC, l'autorità di borsa americana.",
 prezzo:"Ultimo prezzo, nella valuta in cui il titolo è quotato.",quota:"Valore del fondo: l'importo di oggi, oppure un indice che parte da 100.",
 "f-valore":"Quanto valgono oggi i titoli, nella valuta del fondo.","f-guadagno":"Valore di oggi meno quanto hai speso, compreso l'effetto dei cambi.","f-twr":"Quanto hanno reso i titoli, senza contare i nuovi versamenti. Può essere diverso dal guadagno se hai comprato in più momenti.","f-perc":"Quanto è salito o sceso l'intero fondo in questo periodo.",
 "f-oggi":"Variazione nell'ultimo giorno di borsa, compreso l'effetto dei cambi. Chi quel giorno aveva la borsa chiusa resta fermo.",
 "f-quantita":"Azioni o quote possedute oggi, dopo gli eventuali frazionamenti.","f-peso":"Quanta parte del fondo vale oggi questo titolo.","f-scelto":"La percentuale che hai scelto, ripristinata a ogni inizio mese.","f-periodo":"Variazione del titolo nel periodo scelto, nella valuta del fondo.",
 vincitore:"Il titolo con il punteggio più alto per questo periodo.",punteggio:"Punteggio da 0 a 100 calcolato con i tuoi pesi: più è alto, meglio è.",adatto:"Il periodo in cui il titolo ha il punteggio più alto.",
 "g-miei":"Gli strumenti che hai aperto dalla ricerca. Clicca su uno per toglierlo.","g-indici":"Un indice misura l'andamento medio dei titoli di una borsa.","g-indicieu":"Un indice misura l'andamento medio dei titoli di una borsa.","g-indicimondo":"Un indice misura l'andamento medio dei titoli di una borsa.",
 "g-metalli":"Prezzi dei metalli. Dove c'è scritto ETC è un fondo che ne segue il prezzo.","g-energia":"Prezzi di petrolio, gas, carburanti, uranio e quote di CO2.","g-agricoli":"Prezzi di cereali, caffè, zucchero, carne, latte e altri prodotti.",
 "g-valute":"Quanto vale una moneta rispetto a un'altra.","g-monete":"Scegli una moneta di base e guarda quanto vale in tutte le altre.","mbase":"La moneta con cui misuri tutte le altre.","g-euro":"Quanto vale un euro nelle altre valute.","g-dollaro":"Il cambio del dollaro con le altre valute.","g-cripto":"Prezzi in dollari delle principali criptovalute.","g-tassi":"Interesse annuo pagato dai titoli di Stato USA, per durata.",
 "g-stati":"Interesse annuo che i titoli di Stato a 10 anni rendono a chi li compra oggi. Se il rendimento sale, il loro prezzo scende.",
 "g-futures":"Contratti sul valore futuro: danno un'idea di come potrebbe aprire la borsa.","g-etf":"Fondi quotati in borsa che contengono molti titoli insieme.","g-etftemi":"Fondi quotati in borsa dedicati a un solo tema.","g-volatilita":"Misurano quante oscillazioni si aspetta il mercato: più salgono, più c'è timore."};
const R=[
 ["#q","Scrivi un'azienda, un settore, una materia prima, una valuta, un ETF, un'obbligazione o un simbolo."],["#foto","Carica la foto di una lista di titoli: StkComp la legge sul tuo PC e li aggiunge."],
 ["#viste [data-v]",e=>SC[e.dataset.v]],["#avanti",()=>SC[pagina+1]],["#indietro",()=>SC[pagina-1]],
 [".st",e=>e.getAttribute("aria-pressed")=="true"?"Toglie questo titolo dai preferiti.":"Aggiunge questo titolo ai preferiti, nella terza schermata."],["#fnuovo","Crea un fondo con i titoli che vuoi tu."],["[data-fo]","Valore o indice del fondo e variazione dell'ultima seduta. Clicca per vedere i dettagli."],
 ["[data-fa=confronta]","Mette il fondo nel grafico del confronto, accanto ai titoli."],["[data-fa=modifica]","Cambia nome, titoli, percentuali o acquisti."],["[data-fa=elimina]","Elimina il fondo. Serve una conferma."],["[data-mo=p]","Mostra quanto ha reso il fondo, in percentuale."],["[data-mo=v]","Mostra il valore del fondo e quanto hai speso."],
 ["#fper button",e=>PERIODI[e.dataset.k]],["#pref h2","I titoli con la stella."],["#fcorpo h2","Gruppi di titoli seguiti come se fossero uno solo."],["[data-tk=p]","Scegli quanto pesa ogni titolo, senza importi."],["[data-tk=a]","Scrivi cosa hai comprato davvero: vedi valore e guadagno."],["#fe-c","La valuta in cui vedi i valori del fondo."],
 ["#fe-n","Il nome con cui riconosci il fondo."],["#fe-q","Cerca per nome o simbolo, poi premi + per inserire."],["[data-ag],[data-av]","Inserisce questo titolo nel fondo."],["[data-dup]","Aggiunge un altro acquisto dello stesso titolo."],["[data-del]","Toglie questa riga dal fondo."],["[data-c=peso]","Quanto pesa questo titolo, in percentuale del fondo."],["[data-c=q]","Quante azioni o quote hai comprato, come quel giorno."],["[data-c=d]","Il giorno dell'acquisto."],["[data-c=p]","Prezzo di un'azione quel giorno. Vuoto: uso il prezzo di chiusura."],
 ["[data-fx=uguali]","Divide il fondo in parti uguali."],["[data-fx=cento]","Ridimensiona le percentuali in proporzione, fino a fare 100."],["[data-fx=ok]","Controlla i dati e salva il fondo."],["[data-fx=via]","Chiude senza salvare."],
 ["#nuova","È uscita una versione nuova: clicca per leggere le novità e installarla."],["#lang,#benv-l button,#lingue [data-l]","Cambia la lingua dell'app."],["#aiuto,#guida-info","Mostra come si usa StkComp, in pochi passaggi."],
 ["#piu","Scrivi uno o più titoli da aggiungere."],["#lista","Separa i titoli con una virgola, poi premi Invio."],["#agg","Aggiunge questi titoli a quelli già a confronto."],["#conf","Toglie i titoli attuali e mette solo questi."],["#esito select","Scegli in quale borsa seguire il titolo."],
 ["#ricarica","Scarica di nuovo i dati di tutti i titoli."],["#svuota","Toglie tutti i titoli dal confronto."],["#voci label",e=>VOCI_H[e.querySelector("input").value]],["#drop h2","Trascina qui i titoli dalla ricerca: fino a 10."],
 ["#info>summary","Descrizione dell'app, licenza, avvisi via mail e aggiornamenti."],["#cerca-agg","Controlla se è uscita una versione nuova."],["#benv-lic summary","Apre qui il testo della licenza GNU GPL v3."],["#benv-guida","Mostra come si usa StkComp, in pochi passaggi."],["#benv-ok","Chiude questa finestra."],
 [".avvisi [data-g]","Apre una mail già pronta in Gmail, nel browser."],[".avvisi [data-i='1']","Apre una mail già pronta nel tuo programma di posta."],[".avvisi [data-i='0']","Apre una mail già pronta per non ricevere più gli avvisi."],
 ["#agg-ora","Scarica e installa la versione nuova: StkComp si riapre da solo."],["#agg-dopo","Chiude questa finestra. Potrai aggiornare quando vuoi dal pulsante in alto."],
 [".chip .x","Toglie questo titolo dal confronto."],[".chip [data-ri]","Prova di nuovo a scaricare i dati."],[".px>div:first-child",e=>L("Ultimo prezzo, in {0}.",e.dataset.v||"?")],[".px>.pic",()=>VOCI_H.variazione],[".chip .pt","Il colore di questo titolo nei grafici."],
 [".presa","Trascina il titolo nel menu a sinistra."],["#ris button:disabled,#giorno button:disabled,.str button:disabled,[data-pc]:disabled","Questo titolo è già a confronto."],["#ris [data-i] button,#giorno button,[data-conf],[data-pc]","Aggiunge questo titolo al confronto."],["#obb a","Cerca nel browser il prezzo di questa obbligazione, sulla borsa in cui è trattata."],["[data-tutticat]","Mostra altri risultati."],["[data-ved]","Apre il grafico nella schermata dei mercati."],
 ["[data-altre],[data-piu]","Mostra altri risultati."],["[data-tema],[data-area]","Mostra le aziende di quest'area."],[".cat summary","Apre o chiude i temi di questa categoria."],["[data-tutti-temi]","Torna all'elenco delle categorie."],["#merc .pill","Includi o escludi le aziende di questi mercati."],
 ["#tper button,#mper button",e=>PERIODI[e.dataset.k]],["#trend th[data-k]",e=>PERIODI[e.dataset.k]],["#trend td+td","Variazione del prezzo in questo periodo, dividendi esclusi."],["#andamento h2,#mgraf h2","Tutte le linee partono da zero, così si vede subito chi è salito di più."],
 ["#leg>summary","Scegli quali titoli mostrare nel grafico."],["#lista-leg label","Mostra o nasconde questo titolo nel grafico."],["[data-tutti='1']","Mostra tutti i titoli nel grafico."],["[data-tutti='0']","Nasconde tutti i titoli dal grafico."],
 ["#rendimenti h2",()=>VOCI_H.rendimenti],["#classifica h2",()=>VOCI_H.classifica],["#aziende h2",()=>VOCI_H.aziende],["#bilanci h2",()=>VOCI_H.bilanci],["#classifica .pesi h3","Sposta i cursori per decidere cosa conta di più nella classifica."],
 ["#reset","Riporta i pesi ai valori iniziali."],["[data-modo=s]","Cinque pesi facili da capire."],["[data-modo=a]","Un peso per ogni singolo criterio, da 0 a 5."],[".az a","Cerca la data di quotazione su Google."],["[data-desc]","Mostra o riduce la descrizione dell'azienda."],
 ["#tvoce button",e=>VOCI_H[e.dataset.k]],["#taz button","Mostra il bilancio completo di questo titolo."],
 [".qm","Valore più recente e variazione dalla chiusura precedente. Clicca per metterlo nel grafico o toglierlo."],["#tgiorno [data-k=rialzi]","I titoli USA saliti di più oggi."],["#tgiorno [data-k=ribassi]","I titoli USA scesi di più oggi."],["#tgiorno [data-k=scambi]","I titoli USA più comprati e venduti oggi."],["#giorno .n","Ultimo prezzo in dollari e variazione di oggi."],
 ["#nagg","Aggiorna subito notizie e mercati."],["#ningl","Aggiunge le notizie in inglese, tradotte sul tuo PC."],["#trad button","Scarica una volta sola il traduttore di Firefox, che lavora sul tuo PC."],["#ncat .pill","Mostra solo le notizie di questo argomento."],[".not>summary","Clicca per leggere la descrizione e aprire l'articolo."],
 ["#lingue .x","Chiude questa barra."],["a[target=_blank]","Si apre nel browser."]];
const B=document.createElement("div");B.id="dida";B.setAttribute("role","tooltip");B.popover="manual";document.body.append(B);
let ora=null,timer=0,chiusa=0;
function trova(e){for(let t="";e&&e!=document.documentElement;e=e.parentElement){
  if(e.dataset?.t&&!t)t=e.dataset.t;
  if(e.matches(".graf svg,.tip,.peso"))return null;                       // hanno gia' una spiegazione propria
  const h=e.dataset?.h&&VOCI_H[e.dataset.h]||(r=>r&&(typeof r[1]=="function"?r[1](e):r[1]))(R.find(r=>e.matches(r[0])));
  if(h)return{e,testo:[t,DIZ[h]?L(h):h].filter(Boolean)};
  if(t&&e.matches("[data-t]"))return{e,testo:[t]}}
  return null}
function via(){clearTimeout(timer);if(ora){ora.e.removeAttribute("aria-describedby");ora=null;chiusa=Date.now();try{B.hidePopover()}catch{}}}
function mostra(d){ora=d;B.textContent="";d.testo.forEach((x,i)=>{const p=document.createElement("div");p.textContent=x;if(!i&&d.testo.length>1)p.className="capo";B.append(p)});
  try{B.showPopover()}catch{return}d.e.setAttribute("aria-describedby","dida");
  const r=d.e.getBoundingClientRect(),w=B.offsetWidth,h=B.offsetHeight,sotto=r.bottom+8+h<innerHeight;
  B.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+Math.min(r.width,400)/2-w/2))+"px";B.style.top=Math.max(8,sotto?r.bottom+8:r.top-h-8)+"px"}
function passa(e,ritardo){const d=trova(e);if(d&&ora&&d.e==ora.e)return;via();if(d)timer=setTimeout(()=>d.e.isConnected&&mostra(d),Date.now()-chiusa<250?60:ritardo)}
document.addEventListener("pointerover",e=>{if(e.pointerType!="touch")passa(e.target,450)});
document.addEventListener("pointerdown",via,true);document.addEventListener("scroll",via,true);document.addEventListener("dragstart",via,true);document.documentElement.addEventListener("pointerleave",via);
document.addEventListener("keydown",e=>{if(e.key!="Shift")via()},true);
document.addEventListener("focusin",e=>{if(e.target.matches(":focus-visible")&&!e.target.matches("input[type=search],textarea"))passa(e.target,700)});document.addEventListener("focusout",via);
window.didascalia=trova; // usata dalle prove

/* ---------- guida rapida ---------- */
const PASSI=[
 ["#barra","Cerca","Scrivi un'azienda, un settore, una materia prima, una valuta o un ETF. Se clicchi senza scrivere, sfogli i temi. Con la macchina fotografica carichi la foto di una lista."],
 ["#drop","Metti a confronto","Trascina qui un titolo dalla ricerca, oppure premi + accanto al nome. Puoi confrontarne fino a 10."],
 ["#andamento","Guarda l'andamento","Le linee partono tutte da zero: quella più in alto è salita di più. Sopra il grafico scegli il periodo."],
 ["#voci","Scegli cosa vedere","Aggiungi sotto il grafico rendimenti, classifica, dati delle aziende e bilanci. Nella classifica decidi tu quanto conta ogni criterio."],
 ["#avanti","Mercati e notizie","Con questa freccia, o scorrendo di lato, trovi indici, materie prime, valute, criptovalute, ETF e le notizie più importanti."],
 ["#viste [data-v='2']","Preferiti e fondi","Clicca sulla stella accanto a un titolo per tenerlo d'occhio. Nella stessa schermata costruisci i tuoi fondi: più titoli insieme, con un solo andamento."],
 ["#aiuto","Hai un dubbio?","Ferma il cursore su qualsiasi elemento per leggere cos'è. Da questo pulsante riapri la guida quando vuoi. Ricorda: StkComp mostra dati passati e non dà consigli di investimento."]];
const D=document.createElement("dialog");D.id="guida";D.setAttribute("aria-labelledby","guida-t");
D.innerHTML=`<div class="luce"></div><div class="scheda"><p class="pic tenue" id="guida-n"></p><h2 id="guida-t"></h2><p id="guida-p"></p><div class="fila fine"><button class="nudo" id="guida-via"></button><span style="flex:1"></span><button id="guida-ind"></button><button class="pieno" id="guida-av"></button></div></div>`;document.body.append(D);
let p=0;const Z=s=>D.querySelector(s);
function passo(n){p=n;const[s,t,x]=PASSI[p],fine=p==PASSI.length-1;Z("#guida-n").textContent=L("{0} di {1}",p+1,PASSI.length);Z("#guida-t").textContent=L(t);Z("#guida-p").textContent=L(x);
  Z("#guida-via").textContent=L("Salta");Z("#guida-via").hidden=fine;Z("#guida-ind").textContent=L("Indietro");Z("#guida-ind").hidden=!p;Z("#guida-av").textContent=fine?L("Fine"):L("Avanti");
  $(s).scrollIntoView({block:"nearest"});dove();Z("#guida-av").focus()}
function dove(){if(!D.open)return;const r=$(PASSI[p][0]).getBoundingClientRect(),m=6,W=innerWidth,H=innerHeight,S=Z(".scheda"),l=Z(".luce").style;
  const a=Math.max(4,r.left-m),b=Math.max(4,r.top-m),c=Math.min(W-4,r.right+m),d=Math.min(H-4,r.bottom+m);l.left=a+"px";l.top=b+"px";l.width=c-a+"px";l.height=d-b+"px";
  const w=S.offsetWidth,h=S.offsetHeight,g=14;let x,y;
  if(c+g+w<=W-8){x=c+g;y=b}else if(d+g+h<=H-8){x=a;y=d+g}else if(a-g-w>=8){x=a-g-w;y=b}else if(b-g-h>=8){x=a;y=b-g-h}else{x=(W-w)/2;y=H-h-16}
  S.style.left=Math.max(8,Math.min(W-w-8,x))+"px";S.style.top=Math.max(8,Math.min(H-h-8,y))+"px"}
window.guida=()=>{apri(false);if(pagina){Pg.scrollTo({left:0,behavior:"instant"});segna(0)}via();D.showModal();passo(0)};
Z("#guida-av").onclick=()=>p<PASSI.length-1?passo(p+1):D.close();Z("#guida-ind").onclick=()=>passo(p-1);Z("#guida-via").onclick=()=>D.close();
D.addEventListener("keydown",e=>{if(e.key=="ArrowRight"&&p<PASSI.length-1)passo(p+1);if(e.key=="ArrowLeft"&&p)passo(p-1)});addEventListener("resize",dove);
$("#aiuto").onclick=$("#guida-info").onclick=guida;$("#benv-guida").onclick=()=>{$("#benv").close();guida()};
window.testiGuida=[...Object.values(VOCI_H),...Object.values(PERIODI),...SC,"Toglie questo titolo dai preferiti.","Aggiunge questo titolo ai preferiti, nella terza schermata.",...R.map(r=>r[1]).filter(x=>typeof x=="string"),...PASSI.flatMap(x=>x.slice(1))];
}
