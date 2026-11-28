# SPECIFICHE TECNICHE
### Gestione finanze personali
Requisiti: [[1_Requisiti_funzionali]]. Database: [[Il_Database]], [[Schema_DB]], script `gestione_finanze.sql`. Roadmap: [[3_Roadmap_Backend]].

## METODO DI SVILUPPO

**Scelta:** agile (iterazioni brevi)

**Perché:** i requisiti cambieranno man mano che si vede l'app funzionare, e le 3 fasi già pensate (base, analisi, avanzate) sono di fatto 3 iterazioni consegnabili.

## STACK

**Backend:** Python + FastAPI (con Pydantic per validare i dati)
  - Perché: è il framework dei libri "HTTP e API", "Database nell'API" e "Login e sicurezza"; le rotte CRUD e la validazione di importi/date sono già nel percorso.
  - Test con pytest, ambiente con venv, versioni con Git.
  - Import CSV con `csv` (o `pandas`); validazione degli IBAN con la libreria `schwifty`.

**Database:** PostgreSQL 15 o superiore, con SQLAlchemy (le tabelle diventano classi)
  - Perché: è il database del libro "Il database nell'API"; tipi adatti ai soldi (decimal) e alle date, vincoli (CHECK, UNIQUE composti e parziali, chiavi esterne composte) e aggregazioni veloci per i grafici. La versione 15 serve per `ON DELETE SET NULL (colonna)`.
  - **Per l'MVP il database si crea sempre da zero** con lo script (`DROP SCHEMA ... CASCADE` e poi `psql -f gestione_finanze.sql`), con il fuso del database in ora italiana (`ALTER DATABASE nome_db SET timezone = 'Europe/Rome'`), perché `current_date` (default di `opening_date`, controllo dei 14 anni) dipende dal fuso della sessione.
  - Le tabelle sono nello schema `gestione_finanze`, non in `public`: SQLAlchemy si collega con `connect_args={"options": "-csearch_path=gestione_finanze"}`.
  - Migrazioni con Alembic **dopo l'MVP**, quando nel database ci saranno dati da non perdere (il corso non le cita).

**Autenticazione:** login con JWT, password con pwdlib, chiave segreta in `.env`, rotte protette con `Depends`
  - Perché: è il sistema del libro "Login e sicurezza", incluso il controllo "chi può fare cosa" (proprietario preso dal token, risposta 403 o 404).
  - La dipendenza `get_current_user` carica l'utente dal database a ogni richiesta (vedi "Sicurezza").

**Interfaccia:** web responsive (mobile first), React + Next.js
  - Perché: è il frontend del corso (libri "HTML, CSS e JavaScript" e "React e Next.js"); i movimenti si registrano spesso da telefono. Grafici con una libreria React (es. Recharts o Chart.js).
  - Il frontend chiama l'API tramite i **rewrites di Next.js** (`/api/...` sul dominio del frontend, inoltrato a FastAPI), così il cookie di login è sulla stessa origine (vedi "Sicurezza").
  - **Pagine protette caricate lato client** (per la demo): una `fetch` fatta da un server component di Next.js non porta il cookie del browser, e la pagina sembrerebbe non loggata. In alternativa si inoltra il cookie a mano con `cookies()` di `next/headers`, ma lato client è più semplice.
  - **Importi nei grafici:** l'API manda gli importi come stringhe (`"12.50"`), giusto per i calcoli. Recharts e Chart.js vogliono numeri: si convertono con `Number()` **solo** nel componente del grafico, mai per fare conti.

**Invio email (dopo l'MVP):** un servizio SMTP o un provider esterno (es. Brevo), per recupero password e verifica dell'email.

## DATI PRINCIPALI
Il dettaglio di colonne e vincoli è in [[Schema_DB]]; il perché delle scelte in [[Il_Database]].

- **users:** nome, cognome, email (unica, minuscola), hash della password, ruolo (`admin` / `subscriber`, default `subscriber`), data di nascita (al posto dell'età, che invecchia; sotto i 14 anni non si registra), data di creazione, `suspended_at` (vuota = account attivo).
- **current_accounts (conto):** nome, tipologia (`checking`, `card`, `cash`, `savings`), saldo iniziale (default 0) e **data del saldo iniziale** (`opening_date`), IBAN e BIC facoltativi. Un solo conto per utente nell'MVP. Il saldo **non è salvato**: è saldo iniziale + movimenti da `opening_date` in poi.
- **categories:** nome (unico per utente, senza distinguere maiuscole), colore del badge (obbligatorio, da una palette fissa), `archived_at` (vuota = attiva), `is_default` (vero per la sola categoria predefinita, all'inizio "Altro").
- **transactions:** nome, descrizione, importo (decimal 12,2, con segno: positivo entrata, negativo uscita, mai 0), tipo (`inflows` / `outflows`, salvato e coerente con il segno), data (solo data, non timestamp), conto, categoria, utente, ricorrenza di origine e data dell'occorrenza (facoltative).
- **recurring_transactions (dopo l'MVP):** nome, importo, conto, categoria, frequenza (`weekly` / `monthly` / `yearly`), data della prima occorrenza (`add_date`), fine facoltativa (`end_date`), `generated_until` (fin dove il job ha già generato le occorrenze).
- **savings_goals (dopo l'MVP):** nome, descrizione, importo obiettivo (> 0), scadenza facoltativa, raggiunto sì/no e data di raggiungimento. Il risparmiato non è salvato.
- **goal_contributions (dopo l'MVP):** collega un movimento a un obiettivo (un movimento al massimo a un obiettivo).
- **account_deletions:** una riga anonima per ogni account cancellato (mesi di registrazione e cancellazione, mesi d'uso, fascia d'età, numero di movimenti, uso di ricorrenze e obiettivi, motivo da elenco fisso). Nessun collegamento a `users`. La scrive un trigger `BEFORE DELETE` su `users`; il motivo lo passa il backend con `SELECT set_config('app.deletion_reason', :reason, true)` (non con `SET LOCAL`, che non accetta parametri).

## VINCOLI
- Si usa soprattutto da telefono: layout responsive e inserimento di un movimento in pochi tocchi.
- Accesso solo con login; ogni utente vede esclusivamente i propri dati.
- Pochi utenti all'inizio; nessuna esigenza di scalabilità spinta.
- Solo euro e solo ora italiana (Europe/Rome) nella prima versione.
- Importi sempre con tipo Decimal (mai float).
- Interfaccia in italiano.

## SICUREZZA E DATI PERSONALI

**Dati sensibili trattati:** dati anagrafici di base (nome, email, data di nascita), IBAN facoltativo e movimenti finanziari. Non sono "categorie particolari" in senso GDPR, ma sono ad alto impatto sulla persona; inoltre le descrizioni libere dei movimenti ("visita oncologica", "offerta parrocchia") possono rivelare salute o religione.

**Come li proteggiamo:**
- **Password:** hash con pwdlib (argon2 o bcrypt), mai in chiaro, mai nei log. Il database rifiuta un `password_hash` che non abbia il formato di un hash.
- **Trasporto e token:** HTTPS; JWT con scadenza breve e chiave segreta fuori dal codice (`.env`); token in un cookie httpOnly con `SameSite=Lax` invece che in localStorage, che è esposto a XSS; limite ai tentativi di login (FastAPI non lo include). La **protezione CSRF** completa (double submit cookie) e l'header **`Cache-Control: no-store`** sulle rotte protette si aggiungono **dopo la demo**: per il demo day bastano `SameSite=Lax` e un frontend che dopo il logout reindirizza al login e svuota lo stato.
- **Email sempre in minuscolo** (`strip().lower()`) sia in registrazione sia al login: altrimenti `Mario@x.it` viene rifiutata dal CHECK in registrazione o non viene trovata al login.
- **Token di un account cancellato o sospeso:** il JWT da solo resta valido fino alla scadenza. Per questo `get_current_user` non si limita a leggere il token: carica l'utente dal database a ogni richiesta, risponde **401** se l'utente non esiste più e blocca le rotte se `suspended_at` è valorizzato (l'unica azione permessa a un account sospeso è la riattivazione). Con pochi utenti una query in più per richiesta non pesa.
- **Cookie e domini:** se frontend e API stanno su domini diversi (es. Vercel e un altro hosting), il browser tratta il cookie come di terze parti e può bloccarlo. Con i rewrites di Next.js tutto passa dalla stessa origine: il cookie funziona e non serve configurare CORS. In locale il problema non c'è, quindi si può sistemare al momento del deploy.
- **Proprietà dei dati:** controllo di proprietà su OGNI query (`users_id` preso dal token, mai dalla richiesta), con test automatici. In più il database, con le chiavi esterne composte, rifiuta un movimento che usi il conto o la categoria di un altro utente.
- **Admin:** vede solo dati aggregati, non i movimenti. La pagina admin si fa solo se avanza tempo prima del demo day.
- **Minimizzazione:** IBAN facoltativo (solo per il tasto di condivisione), niente età salvata, solo i campi necessari; il file CSV importato non viene conservato.
- **Diritti GDPR:** cancellazione dell'account con tutti i dati (a cascata nel database); resta solo una riga anonima in `account_deletions`, che non è un dato personale (citarla comunque nell'informativa); l'admin la vede solo aggregata. Esportazione CSV dopo l'MVP.
- **Informativa e consenso:** pagina pubblica con l'informativa privacy, accettata alla registrazione; soglia di età per registrarsi (in Italia 14 anni per il consenso digitale autonomo).
- Dati di esempio sempre fittizi, mai dati reali.
- Backup del database protetti.

## SCELTE TECNICHE PRINCIPALI

**Saldo calcolato, non salvato.** Saldo attuale = `opening_balance` + somma dei movimenti con data ≥ `opening_date`. Il grafico del saldo nel tempo parte da `opening_balance` meno i movimenti precedenti a `opening_date` e somma mese per mese (query in [[Il_Database]]).

**Categorie.** Si archiviano (`archived_at`), non si cancellano: il database rifiuta la cancellazione di una categoria usata da movimenti. La categoria predefinita si riconosce da `is_default` (non dal nome): il database garantisce che ce ne sia al massimo una per utente e che non sia archiviata; al backend resta il divieto di cancellarla e di toglierle il flag.

**Conti.** Un conto con movimenti non si può cancellare (`NO ACTION`). Con un solo conto nell'MVP non cambia nulla per l'utente; con più conti eviterà di perdere i movimenti con un clic (si archivieranno, come le categorie).

**Import CSV in due passaggi.** Anteprima: il backend valida il file con Pydantic, segnala errori e possibili duplicati e scarta il file. Conferma: il client rimanda le righe scelte in JSON, il backend le rivalida con lo stesso modello e rifà il controllo dei duplicati, poi inserisce tutto in una sola transazione. Duplicato = stessi data, importo e nome (rispetto al conto o a un'altra riga del file); viene mostrato deselezionato e decide l'utente.

Dettagli di lettura del file:
- **Codifica `utf-8-sig`:** Excel salva i CSV UTF-8 con un carattere invisibile all'inizio (BOM); con `utf-8` normale la prima colonna risulterebbe `\ufeffdata` e la colonna `data` "non trovata".
- **Date `gg/mm/aaaa`:** Pydantic accetta solo il formato ISO, quindi serve un validatore con `datetime.strptime(valore, "%d/%m/%Y")`.
- **Importi:** virgola → punto, poi `Decimal` (mai `float`); più di 2 decimali → errore sulla riga. Il punto delle migliaia non è ammesso (`1234,56`, non `1.234,56`) e il template lo dice; accettarlo è tra le cose "se avanza tempo".
- **Doppio clic su "Conferma":** due conferme in parallelo importerebbero le righe due volte. Per la demo il frontend disattiva il pulsante dopo il clic; dopo la demo si blocca la riga del conto durante l'import (`SELECT ... FOR UPDATE`).
- Il file per la demo va preparato **salvandolo davvero da Excel**, non scritto a mano.

**Errori del database tradotti.** Se un CHECK o un vincolo unico blocca un dato, FastAPI risponderebbe 500 e l'app sembrerebbe rotta. Un exception handler su `IntegrityError` legge il nome del vincolo (`ck_…`, `uq_…`, `fk_…`) e risponde 409 o 422 con un messaggio leggibile; un vincolo sconosciuto → 500 generico, senza mostrare il messaggio di Postgres.

**Grafici e date.** `date_trunc('month', date)` restituisce un timestamp con fuso orario, che in JavaScript può diventare il mese prima: nelle query si scrive `date_trunc('month', date)::date`. Il grafico del saldo su un periodo si calcola sull'intera serie e si filtra il periodo sul risultato finale, altrimenti la somma progressiva riparte da zero.

**Ricorrenze (dopo l'MVP).** Un job periodico genera le occorrenze tra `generated_until` e oggi, poi aggiorna `generated_until`: se l'utente cancella un'occorrenza (quel mese non l'ha pagata), il job non la ricrea. L'indice unico `(ricorrenza, occurrence_date)` impedisce i doppioni anche se il job gira due volte. Una ricorrenza che ha già generato occorrenze non cambia `add_date` né `frequency`: si chiude (`end_date`) e se ne crea una nuova. Per le previsioni le occorrenze future si calcolano al volo, senza salvarle.

**Obiettivi (dopo l'MVP).** `goal_achieved` e `date_goal_achieved` registrano un evento storico ("raggiunto il 3 marzo"): restano anche se poi l'utente scollega un movimento e il risparmiato scende sotto il target.

## RISCHI TECNICI
- **Accesso ai dati di altri utenti** cambiando l'id nell'URL (IDOR) → filtro per utente in ogni query + chiavi esterne composte nel database + test dedicati.
- **Token ancora valido dopo cancellazione o sospensione** → `get_current_user` ricarica l'utente a ogni richiesta.
- **Cookie bloccato in produzione** (domini diversi) → rewrites di Next.js.
- **Tipo e segno dell'importo incoerenti** (entrata con importo negativo, importo 0) → validazione Pydantic + CHECK nel database come rete di sicurezza.
- **Saldo iniziale interpretato male** (saldo di oggi o di prima dei movimenti importati?) → data del saldo iniziale salvata (`opening_date`) e spiegata nell'interfaccia.
- **Import:** dati persi tra anteprima e conferma, duplicati, formati bancari diversi → due passaggi con righe rimandate dal client e rivalidate; un solo template fisso; duplicati segnalati e non scartati.
- **CSV salvato da Excel non letto** (BOM, date non ISO, importi con la virgola) → `utf-8-sig`, `strptime`, conversione degli importi a `Decimal`; prova con un file salvato davvero da Excel.
- **Errori del database che diventano 500 in demo** → exception handler su `IntegrityError` che traduce i nomi dei vincoli.
- **Pagine protette che sembrano non loggate** (fetch da server component senza cookie) → per la demo caricamento lato client.
- **Categoria predefinita persa** (rinominata o archiviata) → flag `is_default` con vincoli nel database.
- **Perdita di dati cancellando un conto** (con più conti) → `NO ACTION` sui movimenti e archiviazione dei conti.
- **Trasferimenti tra conti contati come entrata + uscita** falserebbero grafici e statistiche → quando arriveranno, un tipo "trasferimento" escluso dai totali (cambia il CHECK su `type`).
- **Filtri per mese sbagliati per via del fuso orario** → la data dei movimenti è solo `date`, senza ora.
- **Previsioni lette come promesse** → chiamarle "scenari", mostrare le ipotesi usate, non fingere precisione.
- **Troppe funzioni insieme (scope creep)** → si consegna prima l'MVP, poi un blocco alla volta.
- **Auth, ruoli, CORS e validazione a nostro carico** (FastAPI non li fornisce come Django) → seguire i libri "Login e sicurezza" e usare dipendenze (`Depends`) riutilizzabili per "utente corrente" e "è admin", con test per ogni rotta protetta.
- **Due progetti da mantenere** (API + frontend Next.js) e dati non allineati tra i due → definire il contratto dell'API prima (schemi Pydantic, pagina `/docs`) e ricavare da lì i tipi del frontend.
- **Statistiche sulle cancellazioni dimenticate o sbagliate** → la riga anonima la scrive un trigger nel database; un motivo non valido annulla la cancellazione, quindi il backend lo valida prima con un `Enum` Pydantic.
- **Cambi di schema senza migrazioni** (SQLAlchemy non le fa da solo) → durante l'MVP si ricrea il database da zero con lo script (non ci sono dati veri da salvare); Alembic dopo l'MVP.
