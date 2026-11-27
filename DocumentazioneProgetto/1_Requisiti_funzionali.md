# Gestione finanze personali
Vedi anche [[Le Funzioni]], [[Le Schermate]], [[Canvas]], [[Il Database]].

## PROBLEMA
Chi gestisce i propri soldi tra app della banca, fogli Excel e appunti non ha un unico posto dove vedere quanto possiede, dove finiscono i suoi soldi e come andranno i prossimi mesi.

## UTENTE PRINCIPALE

**Chi è:** giovane adulto (circa 20-35 anni) con entrate regolari (stipendio o simili) e più "contenitori" di soldi: conto corrente, carta, contanti, risparmi.

**Cosa vuole ottenere:** sapere in pochi secondi quanto ha in totale, quanto ha speso e per cosa, e se a fine mese sarà in positivo.

**Cosa lo frustra oggi:** i dati sono sparsi (più conti, più app), l'inserimento a mano è noioso, le app complete sono complicate o a pagamento, nessuna dice con chiarezza "cosa succederà ai miei soldi".

## ALTRI UTENTI
- **Visitatore (non registrato):** vede la home, la pagina di esempio con dati fittizi e i contatti; può registrarsi o fare login. Non è un ruolo salvato nel database.
- **Amministratore:** gestisce gli utenti e vede statistiche aggregate di utilizzo (numero utenti, registrazioni, account attivi e sospesi). **Non** vede i movimenti finanziari degli utenti.

## FUNZIONALITÀ

### Indispensabili (MVP)
- **Registrazione, login, logout.** Ogni utente vede solo i propri dati. Età minima 14 anni.
- **Un conto per utente** (nome, tipologia, saldo iniziale). Il saldo non si salva: si calcola come saldo iniziale + somma dei movimenti.
- **Movimenti (CRUD):** inserimento, modifica, eliminazione e consultazione di entrate e uscite sul proprio conto, ognuno con una categoria.
- **Categorie:** ogni utente ha le sue. Alla registrazione ricevono un set di categorie predefinite (copiate per lui), che può modificare e a cui può aggiungere le proprie.
  - "Altro" esiste sempre e non si può archiviare.
  - Una categoria **non si cancella, si archivia**: sparisce dall'elenco di scelta per i nuovi movimenti, ma i movimenti già registrati la mantengono e restano visibili.
  - Ogni categoria ha un colore scelto da una palette fissa.
- **Importazione CSV da template** (vedi sezione sotto): l'utente carica un file con colonne e formato fissi, vede un'anteprima con gli errori riga per riga e, se conferma, i movimenti vengono inseriti nel suo conto. **Non si usa nessun LLM.**
- **Filtri combinabili:** periodo (giorno, settimana, mese, anno), tipo (entrata/uscita), categoria.
- **Dashboard con 3 grafici:** entrate vs uscite per mese, spese per categoria, andamento del saldo nel tempo.
- **Pagine pubbliche minime:** Home (come funziona) ed Esempio con dati fittizi.
- **Cancellazione dell'account** da parte dell'utente: tutti i suoi dati vengono eliminati.

### Utili (dopo l'MVP)
- **Più conti** per utente (nome, tipologia, saldo iniziale), con patrimonio totale = somma dei saldi e filtro per conto.
- **Importazione CSV evoluta:** mappatura delle colonne scelta dall'utente (per accettare file di banche diverse).
- **Spese/entrate ricorrenti (fisse):** le dichiara l'utente (non le ricava il backend). Ogni occorrenza registrata resta collegata alla regola da cui nasce, così non viene contata due volte.
- **Obiettivi di risparmio** con percentuale di completamento. Il risparmiato non si scrive a mano: è la somma dei movimenti che l'utente collega all'obiettivo.
- **Previsioni finanziarie** (capitale, uscite, entrate) basate sulle ricorrenti + stima delle spese variabili.
- **Sottocategorie.**
- **Trasferimenti tra i propri conti** (non contano come entrata/uscita). Si fanno insieme agli obiettivi, perché entrambi richiedono più conti.
- **Esportazione CSV** dei propri dati.
- **Pagina Contatti** con form.
- **Sospensione account:** l'utente può sospendere il proprio account (non è una cancellazione): i dati restano intatti e può riattivarlo con il login. L'amministratore vede nelle statistiche quanti account sono sospesi e quanti attivi. Nel database è la colonna `users.suspended_at` (vuota = account attivo).

### Non ora
- Gruppi familiari, condivisione e ripartizione automatica delle spese.
- Report PDF.
- Notifiche e avvisi sui budget.
- Importazione Excel (XLS/XLSX).
- Collegamento diretto alla banca.
- Ruoli e permessi articolati oltre admin/utente.

## IMPORTAZIONE SENZA LLM

L'idea iniziale era far "normalizzare" i dati da un LLM e poi inserirli nel database. È stata scartata per **privacy**: un estratto conto contiene dati finanziari molto sensibili e mandarli a un servizio esterno richiederebbe un consenso esplicito, un contratto con il fornitore e una gestione GDPR molto più pesante. In più un LLM può sbagliare in silenzio un importo o una data, cosa inaccettabile in un'app di finanza.

Si fa invece **a regole fisse**, tutto nel nostro backend:

1. L'utente scarica il **template CSV** dall'app (colonne: `data`, `nome`, `descrizione`, `importo`, `categoria`).
2. Il formato è fisso: separatore `;`, importi con la virgola decimale e il segno (`-12,50` = uscita), date `gg/mm/aaaa`, codifica UTF-8.
3. Il backend legge il file (`csv` o `pandas`) e **valida ogni riga con Pydantic** (data valida, importo diverso da zero, nome non vuoto).
4. Il tipo (entrata/uscita) si deduce dal segno dell'importo.
5. **Anteprima:** l'utente vede quali righe sono valide, quali hanno un errore (con il motivo) e quali sembrano **duplicati** di movimenti già presenti (stessa data, importo e nome).
6. L'utente conferma: l'inserimento è **tutto o niente** (se una riga fallisce non entra nulla), dentro una sola transazione di database.
7. Il file caricato **non viene conservato**: dopo la conferma o l'annullamento si scarta.

Una categoria scritta nel file che l'utente non ha viene segnalata in anteprima; se l'utente non la corregge, il movimento va in "Altro".

## USER STORIES (solo MVP)

1. Come utente registrato voglio registrare un'entrata o un'uscita sul mio conto per tenere traccia di ogni movimento.
   - Finita quando: importo (diverso da zero), data e categoria sono obbligatori e validati; il tipo (entrata/uscita) viene salvato e deve essere coerente con il segno dell'importo (entrate positive, uscite negative); dopo il salvataggio il movimento compare nell'elenco e il saldo si aggiorna; se archivio una categoria, i suoi movimenti restano e non spariscono; un altro utente non può leggere né modificare il mio movimento.

2. Come utente voglio impostare il mio conto con un saldo iniziale per vedere quanto ho.
   - Finita quando: il conto ha nome, tipologia e saldo iniziale; il saldo mostrato è uguale a saldo iniziale + somma dei movimenti.

3. Come utente voglio filtrare i movimenti per periodo, tipo e categoria, anche insieme, per capire dove ho speso.
   - Finita quando: con più filtri attivi compaiono solo i movimenti che li rispettano tutti; il totale mostrato coincide con la somma delle righe; i confini di giorno e mese seguono l'ora italiana (un movimento all'1 del 1° dicembre è di dicembre); posso azzerare i filtri con un clic.

4. Come utente voglio vedere una dashboard con grafici per capire se sto spendendo più di quanto guadagno.
   - Finita quando: sono presenti entrate vs uscite per mese, spese per categoria e saldo nel tempo, tutti sullo stesso periodo selezionato; i numeri dei grafici coincidono con quelli dell'elenco movimenti; un utente senza dati vede un messaggio che lo invita a inserire il primo movimento, non grafici vuoti.

5. Come visitatore voglio registrarmi e accedere con email e password per avere i miei dati privati.
   - Finita quando: l'email è unica; la password non è mai salvata in chiaro; le pagine del backoffice non sono raggiungibili senza login; dopo il logout il tasto "indietro" non mostra più i miei dati.

6. Come utente voglio importare i movimenti da un file CSV per non inserirli a mano uno a uno.
   - Finita quando: posso scaricare il template; vedo un'anteprima con righe valide, righe con errore (con il motivo) e possibili duplicati; confermando, le righe valide entrano tutte insieme o non entra nessuna; il file non resta salvato sul server; i movimenti importati compaiono nell'elenco e nel saldo.

7. Come utente voglio cancellare il mio account e tutti i miei dati.
   - Finita quando: dopo la conferma (con password) i miei dati non esistono più nel database; non posso più fare login.

## FUORI DALL'MVP
- **Gruppi familiari, spese condivise, PDF, notifiche e budget:** sono funzioni "di crescita" che presuppongono che il nucleo (conto, movimenti, grafici) funzioni e venga usato; ognuna è un mini-progetto a sé (multi-utente sullo stesso dato, calcolo delle quote, generazione documenti, scheduler).
- **Più conti, trasferimenti e obiettivi di risparmio:** vanno insieme e richiedono che il singolo conto sia solido. Il database è già predisposto (la tabella dei conti ha l'utente come riferimento, e basta togliere un vincolo di unicità per averne più d'uno).
- **Ricorrenti e previsioni:** le previsioni richiedono le spese ricorrenti già solide, quindi si fanno subito dopo l'MVP, non insieme.
- **Importazione con mappatura delle colonne:** il template fisso copre il bisogno con molta meno complessità; la mappatura personalizzata serve solo per accettare file di banche diverse.
- **Importazione Excel:** il CSV copre lo stesso bisogno.
- **Collegamento diretto alla banca:** richiede servizi regolamentati (PSD2), fuori portata.

## PRIVACY (GDPR) IN BREVE
- Dati raccolti ridotti al minimo; l'IBAN è facoltativo.
- L'amministratore vede solo dati aggregati, mai i movimenti.
- L'utente può cancellare il proprio account e (dopo l'MVP) esportare i suoi dati.
- Nessun dato finanziario viene mandato a servizi esterni (niente LLM).
- Età minima: 14 anni.

## PUNTI ANCORA DA DECIDERE
Questi due appunti erano nel file originale ma non sono chiari: li ho tolti dal testo e li lascio qui per non perderli.

- **"ripartizione per annuale"**: non è chiaro a cosa si riferisca. Se significa "grafico delle spese ripartite per anno/categoria", è un'aggiunta ai grafici della dashboard e va scritta come tale; se significa "ricorrenze annuali", è già coperta dalla frequenza `yearly` delle ricorrenti.
- **"toglio on cascade per dati tuoi"**: se vuol dire togliere la cancellazione a cascata dei dati dell'utente, va in contrasto con la funzione "cancella il mio account" (che serve proprio a cancellare tutto) e con il diritto alla cancellazione del GDPR. La proposta è tenere `ON DELETE CASCADE` dall'utente verso i suoi dati e usare `NO ACTION` solo dove serve (categorie → movimenti, per costringere ad archiviare invece di cancellare). Se invece l'intenzione era un'altra, va riscritta.
