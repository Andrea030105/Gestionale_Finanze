# Gestione finanze personali
Vedi anche [[Le Funzioni]], [[Le Schermate]], [[Canvas]], [[Il_Database]], [[2_Specifiche_tecniche]].

## PROBLEMA
Chi gestisce i propri soldi tra app della banca, fogli Excel e appunti non ha un unico posto dove vedere quanto possiede, dove finiscono i suoi soldi e come andranno i prossimi mesi.

## UTENTE PRINCIPALE

**Chi è:** giovane adulto (circa 20-35 anni) con entrate regolari (stipendio o simili) e più "contenitori" di soldi: conto corrente, carta, contanti, risparmi.

**Cosa vuole ottenere:** sapere in pochi secondi quanto ha in totale, quanto ha speso e per cosa, e se a fine mese sarà in positivo.

**Cosa lo frustra oggi:** i dati sono sparsi (più conti, più app), l'inserimento a mano è noioso, le app complete sono complicate o a pagamento, nessuna dice con chiarezza "cosa succederà ai miei soldi".

## ALTRI UTENTI
- **Visitatore (non registrato):** vede la home, la pagina di esempio con dati fittizi e l'informativa privacy; può registrarsi o fare login. Non è un ruolo salvato nel database.
- **Amministratore:** vede statistiche aggregate di utilizzo (numero utenti, registrazioni, account attivi e sospesi, cancellazioni con motivo e durata d'uso). **Non** vede i movimenti finanziari degli utenti. La pagina admin si fa **solo se avanza tempo** prima del demo day (vedi "Se avanza tempo").

## FUNZIONALITÀ

### Indispensabili (MVP)
- **Registrazione, login, logout.** Ogni utente vede solo i propri dati. Età minima 14 anni; alla registrazione l'utente accetta l'informativa privacy.
- **Un conto per utente** (nome, tipologia, saldo iniziale e data del saldo iniziale). Il saldo non si salva: si calcola come saldo iniziale + movimenti dalla data del saldo iniziale in poi (vedi "Saldo iniziale" sotto).
- **Movimenti (CRUD):** inserimento, modifica, eliminazione e consultazione di entrate e uscite sul proprio conto, ognuno con una categoria.
- **Categorie:** ogni utente ha le sue. Alla registrazione riceve un set di categorie predefinite (copiate per lui), che può modificare e a cui può aggiungere le proprie.
  - Una delle sue categorie è la **categoria predefinita** (all'inizio si chiama "Altro"): l'utente può rinominarla, ma non archiviarla né cancellarla. È quella in cui finiscono i movimenti importati con una categoria sconosciuta.
  - Una categoria **non si cancella, si archivia**: sparisce dall'elenco di scelta per i nuovi movimenti, ma i movimenti già registrati la mantengono e restano visibili.
  - Una categoria archiviata occupa ancora il suo nome: se l'utente prova a crearne una nuova con lo stesso nome, l'app gli propone di riattivare quella archiviata.
  - Ogni categoria ha sempre un colore, scelto da una palette fissa (se l'utente non lo sceglie, ne riceve uno di default).
- **Importazione CSV da template** (vedi sezione sotto): l'utente carica un file con colonne e formato fissi, vede un'anteprima con errori e possibili duplicati e, se conferma, i movimenti vengono inseriti nel suo conto. **Non si usa nessun LLM.**
- **Filtri combinabili:** periodo (giorno, settimana, mese, anno), tipo (entrata/uscita), categoria.
- **Dashboard con 3 grafici:** entrate vs uscite per mese, spese per categoria, andamento del saldo nel tempo.
- **Pagine pubbliche minime:** Home (come funziona), Esempio con dati fittizi, Informativa privacy.
- **Cancellazione dell'account** da parte dell'utente: tutti i suoi dati vengono eliminati. Può indicare un motivo da un elenco fisso (facoltativo). Resta solo una **riga anonima** per le statistiche (mese di registrazione e di cancellazione, fascia d'età, numero di movimenti, motivo), senza nulla che lo identifichi.

### Se avanza tempo (prima del demo day)
Fanno parte del progetto, ma si fanno solo se il resto dell'MVP è pronto e provato. Altrimenti passano a dopo l'MVP.
- **Pagina admin con le statistiche aggregate** (utenti, registrazioni, cancellazioni per motivo e mesi d'uso). Il database raccoglie già i dati anonimi delle cancellazioni anche senza la pagina.
- **Importi con il punto delle migliaia nel CSV** (`-1.234,56` oltre a `-1234,56`).

### Utili (dopo l'MVP)
- **Recupero della password** ("password dimenticata") e **verifica dell'email** alla registrazione. Richiedono un servizio di invio email (es. Brevo). Senza il recupero, chi perde la password non può nemmeno cancellare l'account.
- **Sospensione account:** l'utente può sospendere il proprio account (non è una cancellazione): i dati restano intatti e può riattivarlo con il login. L'amministratore vede nelle statistiche quanti account sono sospesi e quanti attivi. Nel database è la colonna `users.suspended_at` (vuota = account attivo).
- **Più conti** per utente (nome, tipologia, saldo iniziale), con patrimonio totale = somma dei saldi e filtro per conto. Va fatto insieme ai trasferimenti; i conti con movimenti si archiviano, non si cancellano.
- **Trasferimenti tra i propri conti** (non contano come entrata/uscita).
- **Obiettivi di risparmio** con percentuale di completamento. Il risparmiato non si scrive a mano: è la somma dei movimenti che l'utente collega all'obiettivo. Si fanno insieme a più conti e trasferimenti.
- **Spese/entrate ricorrenti (fisse):** le dichiara l'utente (non le ricava il backend). Ogni occorrenza registrata resta collegata alla regola da cui nasce, così non viene contata due volte; un'occorrenza cancellata dall'utente non viene ricreata.
- **Previsioni finanziarie** (capitale, uscite, entrate) basate sulle ricorrenti + stima delle spese variabili.
- **Riepilogo annuale:** spese ed entrate ripartite per anno e per categoria.
- **Importazione CSV evoluta:** mappatura delle colonne scelta dall'utente (per accettare file di banche diverse).
- **Sottocategorie.**
- **Esportazione CSV** dei propri dati.
- **Pagina Contatti** con form.

### Non ora
- Gruppi familiari, condivisione e ripartizione automatica delle spese.
- Report PDF.
- Notifiche e avvisi sui budget.
- Importazione Excel (XLS/XLSX).
- Collegamento diretto alla banca.
- Ruoli e permessi articolati oltre admin/utente.

## SALDO INIZIALE

Il saldo iniziale vale **all'inizio di un giorno preciso** (la data del saldo iniziale), che l'utente indica insieme all'importo. Di default è il giorno in cui crea il conto.

- I movimenti **da quella data in poi** si sommano al saldo iniziale e danno il saldo attuale.
- I movimenti **precedenti** (per esempio quelli importati dei mesi passati) non cambiano il saldo attuale: servono a ricostruire il grafico "saldo nel tempo" all'indietro.

Esempio: Mario si registra il 1° dicembre, scrive 1.000 € come saldo di oggi e poi importa i movimenti di settembre, ottobre e novembre. Il saldo attuale resta 1.000 € (più eventuali movimenti di dicembre) e il grafico mostra come ci è arrivato.

L'interfaccia lo spiega accanto al campo: "Quanto avevi sul conto all'inizio di questo giorno?".

## IMPORTAZIONE SENZA LLM

L'idea iniziale era far "normalizzare" i dati da un LLM e poi inserirli nel database. È stata scartata per **privacy**: un estratto conto contiene dati finanziari molto sensibili e mandarli a un servizio esterno richiederebbe un consenso esplicito, un contratto con il fornitore e una gestione GDPR molto più pesante. In più un LLM può sbagliare in silenzio un importo o una data, cosa inaccettabile in un'app di finanza.

Si fa invece **a regole fisse**, tutto nel nostro backend, in due passaggi.

**Il template**
- L'utente scarica il **template CSV** dall'app. Colonne: `data`, `nome`, `descrizione`, `importo`, `categoria`.
- Formato fisso: separatore `;`, date `gg/mm/aaaa`, codifica UTF-8 (va bene anche il file salvato da Excel, che aggiunge all'inizio un carattere invisibile).
- **Importi:** virgola decimale, segno meno per le uscite (`-12,50` = uscita), **al massimo 2 decimali** e **senza il punto delle migliaia** (`1234,56`, non `1.234,56`). Il template lo dice nella riga di esempio. Accettare anche il punto delle migliaia si fa solo se avanza tempo.

**Passaggio 1: anteprima**
1. L'utente carica il file. Il backend lo legge (`csv` o `pandas`) e **valida ogni riga con Pydantic** (data valida nel formato `gg/mm/aaaa`, importo diverso da zero e con al massimo 2 decimali, nome non vuoto). Il tipo (entrata/uscita) si deduce dal segno dell'importo.
2. Il backend restituisce l'anteprima e **scarta subito il file**: non lo salva da nessuna parte.
3. In anteprima l'utente vede le righe valide, quelle con un errore (con il motivo) e quelle segnate come **possibile duplicato**. Può correggere la categoria delle righe.
4. Una categoria che l'utente non ha viene segnalata; se non la corregge, il movimento va nella categoria predefinita.

**Passaggio 2: conferma**
1. Il client rimanda al backend, in JSON, **le righe scelte e già corrette**. Il server non tiene nulla tra i due passaggi.
2. Il backend non si fida del client: **rivalida le righe con lo stesso modello Pydantic** e **rifà il controllo dei duplicati** (nel frattempo l'utente potrebbe aver inserito movimenti a mano).
3. L'inserimento è **tutto o niente**, dentro una sola transazione di database.
4. Dopo il primo clic il pulsante "Conferma" si disattiva, così un doppio clic non importa le righe due volte.

**Duplicati**
- Un movimento è un **possibile duplicato** se ha stessi **data, importo e nome** di un movimento già presente nel conto, oppure di un'altra riga dello stesso file.
- Il possibile duplicato non viene scartato in automatico (due caffè lo stesso giorno allo stesso prezzo possono essere veri): in anteprima appare **deselezionato**, e l'utente decide riga per riga se importarlo.

## USER STORIES (solo MVP)

1. Come utente registrato voglio registrare un'entrata o un'uscita sul mio conto per tenere traccia di ogni movimento.
   - Finita quando: importo (diverso da zero), data e categoria sono obbligatori e validati; il tipo (entrata/uscita) viene salvato e deve essere coerente con il segno dell'importo (entrate positive, uscite negative); dopo il salvataggio il movimento compare nell'elenco e il saldo si aggiorna; se archivio una categoria, i suoi movimenti restano e non spariscono; un altro utente non può leggere né modificare il mio movimento.

2. Come utente voglio impostare il mio conto con un saldo iniziale per vedere quanto ho.
   - Finita quando: il conto ha nome, tipologia, saldo iniziale e data del saldo iniziale; il saldo mostrato è uguale a saldo iniziale + somma dei movimenti da quella data in poi; i movimenti precedenti compaiono nel grafico del saldo ma non cambiano il saldo attuale.

3. Come utente voglio filtrare i movimenti per periodo, tipo e categoria, anche insieme, per capire dove ho speso.
   - Finita quando: con più filtri attivi compaiono solo i movimenti che li rispettano tutti; il totale mostrato coincide con la somma delle righe; i confini di giorno e mese seguono l'ora italiana (un movimento all'1 del 1° dicembre è di dicembre); posso azzerare i filtri con un clic.

4. Come utente voglio vedere una dashboard con grafici per capire se sto spendendo più di quanto guadagno.
   - Finita quando: sono presenti entrate vs uscite per mese, spese per categoria e saldo nel tempo, tutti sullo stesso periodo selezionato; i numeri dei grafici coincidono con quelli dell'elenco movimenti; un utente senza dati vede un messaggio che lo invita a inserire il primo movimento, non grafici vuoti.

5. Come visitatore voglio registrarmi e accedere con email e password per avere i miei dati privati.
   - Finita quando: l'email è unica; la password non è mai salvata in chiaro; accetto l'informativa privacy; registrazione e login funzionano anche se scrivo l'email con le maiuscole; le pagine del backoffice non sono raggiungibili senza login; dopo il logout l'app mi riporta al login e non mostra più i miei dati; se il mio account viene cancellato, il login rimasto nel browser smette subito di funzionare.

6. Come utente voglio importare i movimenti da un file CSV per non inserirli a mano uno a uno.
   - Finita quando: posso scaricare il template; un file salvato da Excel viene letto correttamente; vedo un'anteprima con righe valide, righe con errore (con il motivo) e possibili duplicati (stessi data, importo e nome, anche dentro lo stesso file) deselezionati; posso correggere la categoria; confermando, le righe scelte vengono rivalidate e entrano tutte insieme o non entra nessuna; il file non resta salvato sul server; i movimenti importati compaiono nell'elenco e nel grafico del saldo.

7. Come utente voglio cancellare il mio account e tutti i miei dati.
   - Finita quando: dopo la conferma (con password) i miei dati non esistono più nel database; non posso più fare login; posso indicare un motivo, ma non sono obbligato; nel database resta solo una riga anonima per le statistiche.

## FUORI DALL'MVP
- **Gruppi familiari, spese condivise, PDF, notifiche e budget:** sono funzioni "di crescita" che presuppongono che il nucleo (conto, movimenti, grafici) funzioni e venga usato; ognuna è un mini-progetto a sé (multi-utente sullo stesso dato, calcolo delle quote, generazione documenti, scheduler).
- **Pagina admin e punto delle migliaia nel CSV:** se non c'è tempo prima del demo day si spostano qui (vedi "Se avanza tempo").
- **Recupero password e verifica email:** per il demo day non servono, ma vanno fatti prima di aprire l'app al pubblico. Richiedono l'invio di email, quindi un servizio in più nello stack.
- **Più conti, trasferimenti e obiettivi di risparmio:** vanno insieme e richiedono che il singolo conto sia solido. Il database è predisposto, ma il passaggio non è solo "togliere un vincolo": servono un nuovo tipo di movimento (trasferimento) e l'archiviazione dei conti al posto della cancellazione.
- **Ricorrenti e previsioni:** le previsioni richiedono le spese ricorrenti già solide, quindi si fanno subito dopo l'MVP, non insieme.
- **Importazione con mappatura delle colonne:** il template fisso copre il bisogno con molta meno complessità; la mappatura personalizzata serve solo per accettare file di banche diverse.
- **Importazione Excel:** il CSV copre lo stesso bisogno.
- **Collegamento diretto alla banca:** richiede servizi regolamentati (PSD2), fuori portata.

## PRIVACY (GDPR) IN BREVE
- Dati raccolti ridotti al minimo; l'IBAN è facoltativo (accettati anche IBAN esteri).
- Pagina con l'informativa privacy e accettazione alla registrazione; prima del rilascio pubblico l'informativa va fatta bene (anche con servizi come iubenda).
- L'amministratore vede solo dati aggregati, mai i movimenti.
- L'utente può cancellare il proprio account: la cancellazione elimina a cascata tutti i suoi dati. Resta solo una riga anonima (senza id, email, nome, date esatte o movimenti) per capire perché le persone lasciano l'app; va citata nell'informativa. Dopo l'MVP l'utente potrà anche esportare i suoi dati.
- Nessun dato finanziario viene mandato a servizi esterni (niente LLM).
- Età minima: 14 anni.
