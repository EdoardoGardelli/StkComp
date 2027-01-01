# StkComp

App per Windows e Mac che confronta fino a 10 titoli di borsa: andamenti, rendimenti, classifica per il breve, medio e lungo periodo, bilanci, mercati e notizie. Ha una lista di preferiti e i fondi personali, per seguire più titoli come se fossero uno solo. In italiano, inglese, spagnolo, francese e tedesco.

## Scarica

| Computer | File |
|---|---|
| Windows 10 o 11 a 64 bit | **[Scarica per Windows](../../releases/latest/download/StkComp-Setup.exe)** |
| Mac con chip Apple (M1 e successivi), macOS 14 o successivo | **[Scarica per Mac Apple](../../releases/latest/download/StkComp-Mac-AppleSilicon.dmg)** |
| Mac con processore Intel, macOS 14 o successivo | **[Scarica per Mac Intel](../../releases/latest/download/StkComp-Mac-Intel.dmg)** |

Per sapere quale Mac hai: menu Apple, **Informazioni su questo Mac**. Se il file per Mac Apple non è ancora disponibile, puoi usare quello per Intel: macOS propone da solo di installare Rosetta, che serve a farlo funzionare. Scarica StkComp solo da questa pagina.

**Windows:** al primo avvio può comparire "PC protetto da Windows", perché il programma non ha una firma digitale a pagamento. Premi **Ulteriori informazioni** e poi **Esegui comunque**.

**Mac:** apri il file e trascina StkComp in **Applicazioni**. Alla prima apertura macOS la blocca, perché non ha la firma a pagamento di Apple: premi **Fine**, vai in **Impostazioni di Sistema**, **Privacy e sicurezza**, scorri in basso e premi **Apri comunque**. Serve una volta sola.

## Dati e privacy

- I dati vengono da Yahoo Finance (fonte non ufficiale), dalla SEC, dall'OCSE, dalla Banca centrale europea, dalla Sveriges Riksbank e dai feed pubblici dei giornali: possono essere in ritardo o incompleti. I punteggi descrivono il passato e **non sono una consulenza finanziaria**.
- Titoli, preferiti, fondi personali, pesi e impostazioni restano sul tuo computer, dove vengono lette anche le foto.
- L'app chiede a GitHub se esiste una versione nuova.
- Se ti iscrivi agli avvisi, il tuo indirizzo arriva solo al creatore e serve solo per quelli. Puoi cancellarti quando vuoi.

## Pubblicare una versione nuova

1. Cambia il numero in `app/versione.py` e scrivi le novità in `NOVITA.md`.
2. Apri **Actions**, **Pubblica StkComp**, **Run workflow**, metti la spunta e conferma. GitHub costruisce il programma, lo prova su Windows e lo pubblica.
3. Apri **StkComp per Mac**, **Run workflow**, metti la spunta e conferma: i due file per Mac si aggiungono alla stessa versione.
4. Firma la versione dalla finestra **Gestione** e aggiungi i tre file `.firma` alla pagina della versione. Senza firma, l'app non propone l'aggiornamento.

## Licenza

Copyright (C) 2026 Edoardo Gardelli. Realizzata con l'aiuto di Claude. Licenza [GNU GPL v3](LICENSE), senza alcuna garanzia. Componenti di altri autori: [app/LICENZE_TERZI.txt](app/LICENZE_TERZI.txt).
