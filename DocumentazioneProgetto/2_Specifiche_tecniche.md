# SPECIFICHE TECNICHE 
### Gestione finanze personali
Schema dati di partenza: [[DB.erd]]; requisiti: [[1_Requisiti_funzionali]].


## METODO DI SVILUPPO

**Scelta:** agile (iterazioni brevi)

**Perché:** i requisiti cambieranno man mano che si vede l'app funzionare, e le 3 fasi già pensate (base, analisi, avanzate) sono di fatto 3 iterazioni consegnabili.


## STACK

**Backend:** Python + FastAPI (con Pydantic per validare i dati)
  - Perché: è il framework dei libri "HTTP e API", "Database nell'API" e "Login e sicurezza"; le rotte CRUD e la validazione di importi/date sono già nel percorso.
  - Test con pytest, ambiente con venv, versioni con Git.

**Database:** PostgreSQL, con SQLAlchemy (le tabelle diventano classi)
  - Perché: è il database del libro "Il database nell'API"; tipi adatti ai soldi (decimal) e alle date, vincoli (CHECK, UNIQUE composti) e aggregazioni veloci per i grafici.
  - Migrazioni con Alembic (da aggiungere: il corso non le cita).

**Autenticazione:** login con JWT, password con pwdlib, chiave segreta in `.env`, rotte protette con `Depends`
  - Perché: è il sistema del libro "Login e sicurezza", incluso il controllo "chi può fare cosa" (proprietario preso dal token, risposta 403 o 404).

**Interfaccia:** web responsive (mobile first), React + Next.js
  - Perché: è il frontend del corso (libri "HTML, CSS e JavaScript" e "React e Next.js"); i movimenti si registrano spesso da telefono. Grafici con una libreria React (es. Recharts o Chart.js).

## DATI PRINCIPALI
- users: nome, cognome, email (unica), password in forma di hash, ruolo (ENUM admin/subscriber, default subscriber), data di nascita (al posto dell'età, che invecchia; sotto i 14 anni non si registra), data di creazione (timestamptz).
- current_accounts (conti): nome, tipologia (corrente, carta, contanti, risparmio...) [da aggiungere allo schema], saldo iniziale (0 se l'utente non lo inserisce; il campo oggi si chiama "amount", da rinominare), IBAN (facoltativo, serve per il tasto di condivisione), appartiene a un utente. Il saldo NON è un campo salvato: si calcola da saldo iniziale + movimenti.
- categories: nome, appartiene a un utente; nome unico per utente, NON in assoluto (unique composto su utente + nome). Esiste sempre una categoria "Altro" non eliminabile. Colore dei badge e sottocategorie: da decidere / dopo.
- transactions: nome, descrizione, importo (decimal 12,2, con segno: positivo entrata, negativo uscita, mai 0), tipo (ENUM inflows/outflows, SALVATO e coerente con il segno, con un CHECK come rete di sicurezza), data (solo data, non timestamp), conto, categoria, utente, ricorrenza di origine (opzionale, vuota per i movimenti singoli).
- recurring_transactions (dopo; nello schema oggi la chiave si chiama "fixed_transactions_id", da allineare): nome, importo, conto, categoria, frequenza (tupla: settimanale/mensile/annuale), data di inizio. Le dichiara l'utente. Il collegamento è una chiave opzionale in transactions verso la regola, più una data di scadenza per riconoscere l'occorrenza (unica per regola + scadenza) [campo scadenza da aggiungere].
- savings_goals (dopo): nome, descrizione, importo obiettivo (> 0), scadenza (opzionale). Il risparmiato si ricava dai contributi, collegati ciascuno a un movimento (tabella dei contributi: nome da correggere, "goal_contibutions").
- Nota: l'IBAN è facoltativo e serve solo per condividerlo facilmente; vale come dato sensibile (vedi sotto).


## VINCOLI
- Si usa soprattutto da telefono: layout responsive e inserimento di un movimento in pochi tocchi.
- Accesso solo con login; ogni utente vede esclusivamente i propri dati.
- Pochi utenti all'inizio; nessuna esigenza di scalabilità spinta.
- Solo euro e solo ora italiana (Europe/Rome) nella prima versione.
- Importi sempre con tipo Decimal (mai float).
- Interfaccia in italiano.


## SICUREZZA E DATI PERSONALI

**Dati sensibili trattati:** dati anagrafici di base (nome, email, data di nascita) e movimenti finanziari. Non sono "categorie particolari" in senso GDPR, ma sono ad alto impatto sulla persona; inoltre le descrizioni libere dei movimenti ("visita oncologica", "offerta parrocchia") possono rivelare salute o religione.

**Come li proteggiamo:**
- password con hash (pwdlib: scegliere un algoritmo robusto, argon2 o bcrypt), mai in chiaro, mai in log.
- HTTPS, JWT con scadenza breve e chiave segreta fuori dal codice (`.env`); token conservato in un cookie httpOnly (con protezione CSRF) invece che in localStorage, che è esposto a XSS; CORS limitato al dominio dell'app; limite ai tentativi di login (FastAPI non lo include).
- controllo di proprietà su OGNI query (un utente non può leggere o modificare risorse altrui cambiando l'id nell'URL), con test automatici.
- l'admin vede solo dati aggregati e gestione account, non i movimenti.
- minimizzazione: IBAN facoltativo (solo per la condivisione), niente età salvata, solo i campi necessari.
- diritto alla cancellazione (elimina account e tutti i dati) ed esportazione dei propri dati in CSV.
- informativa privacy e consenso alla registrazione; soglia di età per registrarsi (in Italia 14 anni per il consenso digitale autonomo).
- dati di esempio sempre fittizi, mai dati reali.
- backup del database protetti.

## RISCHI TECNICI (dalla critica dell'AI)
- Saldo del conto salvato e duplicato rispetto ai movimenti: prima o poi non coincide -> calcolarlo dai movimenti (o aggiornarlo sempre dentro la stessa transazione del database).
- Accesso ai dati di altri utenti cambiando l'id nell'URL (i movimenti hanno ora anche l'utente, ma non basta) -> filtro per utente in ogni query + test dedicati; il backend verifica anche che conto e categoria siano dello stesso utente.
- Errori ancora aperti nello schema: categories con due UNIQUE separati su utente e nome (serve un unique composto), password_hash con UNIQUE globale, nomi con refusi (goal_contibutions, amout), id dei contributi senza autoincrement -> correggere lo schema prima di scrivere codice. Già risolti: chiave della ricorrenza opzionale, ruolo ENUM.
- Tipo e segno dell'importo incoerenti (entrata con importo negativo, importo 0) -> CHECK nel DB come rete di sicurezza, oltre alla validazione del backend (da scrivere).
- Cancellazioni: categoria eliminata -> il backend sposta movimenti e ricorrenze in "Altro" e il DB impedisce orfani; per le altre 10 relazioni (conti, utenti, ricorrenze, obiettivi, contributi) la regola CASCADE / RESTRICT / SET NULL / NO ACTION è ancora da decidere (vedi il foglio "Eliminazioni"), da provare con SQL reale per via delle cascate multiple.
- Trasferimenti tra conti contati come entrata + uscita falserebbero grafici e statistiche -> prevedere il tipo "trasferimento" escluso dai totali (anche se si implementa dopo).
- Filtri per mese sbagliati per via del fuso orario (timestamp in UTC) -> usare la sola data per i movimenti.
- Importazione CSV da banche diverse (separatore ";", virgola decimale, date gg/mm/aaaa, codifica) e duplicati -> partire da un solo modello di file, anteprima prima di salvare, duplicati riconosciuti da data+importo+descrizione.
- Previsioni lette come promesse -> chiamarle "scenari", mostrare le ipotesi usate, non fingere precisione.
- Ricorrenze: chi crea i movimenti futuri? -> per le previsioni calcolarli "al volo", per lo storico usare un job periodico che non crei doppioni.
- Troppe funzioni insieme (scope creep) -> si consegna prima l'MVP, poi un blocco alla volta.
- Amministratore con accesso ai dati degli utenti -> escluso per progetto.

- Con FastAPI + React auth, ruoli, CORS e validazione sono a nostro carico (niente Django che li fornisce già) -> seguire i libri "Login e sicurezza" e usare dipendenze (`Depends`) riutilizzabili per "utente corrente" e "è admin", con test per ogni rotta protetta.
- Due progetti da mantenere (API + frontend Next.js) e rischio di dati non allineati tra i due -> definire il contratto dell'API prima (schemi Pydantic, pagina /docs) e ricavare da lì i tipi del frontend.
- Cambi di schema senza migrazioni (SQLAlchemy non le fa da solo) -> usare Alembic fin dall'inizio.
