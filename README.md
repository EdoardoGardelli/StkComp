# StkComp

App per Windows e Mac che confronta fino a 10 titoli di borsa: andamenti, rendimenti, classifica per il breve, medio e lungo periodo, bilanci, mercati e notizie. In italiano, inglese, spagnolo, francese e tedesco.

**[Scarica StkComp per Windows](../../releases/latest/download/StkComp-Setup.exe)** (Windows 10 o 11 a 64 bit)

Al primo avvio Windows può mostrare "PC protetto da Windows", perché il programma non ha una firma digitale a pagamento. Scaricalo solo da questa pagina; per proseguire premi **Ulteriori informazioni** e poi **Esegui comunque**.

**Scarica StkComp per Mac** (macOS 14 o successivo): [chip Apple (M1 e successivi)](../../releases/latest/download/StkComp-Mac-AppleSilicon.dmg) oppure [processore Intel](../../releases/latest/download/StkComp-Mac-Intel.dmg). Per sapere quale hai: menu Apple, **Informazioni su questo Mac**.

Apri il file scaricato e trascina StkComp in **Applicazioni**. Alla prima apertura macOS la blocca, perché non ha la firma a pagamento di Apple: premi **Fine**, poi vai in **Impostazioni di Sistema**, **Privacy e sicurezza**, scorri in basso e premi **Apri comunque**. Serve una volta sola.

## Dati e privacy

- I dati vengono da Yahoo Finance (fonte non ufficiale), dalla SEC, dall'OCSE, dalla Banca centrale europea, dalla Sveriges Riksbank e dai feed pubblici dei giornali: possono essere in ritardo o incompleti. I punteggi descrivono il passato e **non sono una consulenza finanziaria**.
- Titoli, pesi e impostazioni restano sul tuo computer, dove vengono lette anche le foto.
- L'app chiede a GitHub se esiste una versione nuova.
- Se ti iscrivi agli avvisi, il tuo indirizzo arriva solo al creatore e serve solo per quelli. Puoi cancellarti quando vuoi.

## Pubblicare una versione nuova

1. Cambia il numero in `app/versione.py` e scrivi le novità in `NOVITA.md`.
2. Apri **Actions**, **Pubblica StkComp**, **Run workflow**, metti la spunta e conferma. GitHub costruisce il programma, lo prova su Windows e su Mac e lo pubblica.
3. Firma la versione dalla finestra **Gestione** e aggiungi i tre file `.firma` alla pagina della versione. Senza firma, l'app non propone l'aggiornamento.

## Licenza

Copyright (C) 2026 Edoardo Gardelli. Realizzata con l'aiuto di Claude. Licenza [GNU GPL v3](LICENSE), senza alcuna garanzia. Componenti di altri autori: [app/LICENZE_TERZI.txt](app/LICENZE_TERZI.txt).
