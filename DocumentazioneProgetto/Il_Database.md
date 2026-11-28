# Il Database
Vedi anche [[1_Requisiti_funzionali]], [[2_Specifiche_tecniche]], [[Schema_DB]], [[Le Funzioni]].

Questo file spiega come funziona il database di Gestione Finanze: cosa contiene, perché è fatto così, e che cosa succede nei casi concreti. Fa riferimento allo schema `gestione_finanze.sql` (PostgreSQL 15 o superiore). L'elenco completo di colonne e vincoli è in [[Schema_DB]].

---

## 1. Visione d'insieme

Il database è **relazionale**: i dati stanno in tabelle e le tabelle sono collegate da **chiavi esterne**. Ci sono 8 tabelle:

| Tabella | Cosa rappresenta |
|---|---|
| `users` | gli utenti dell'app (e gli admin) |
| `current_accounts` | il conto di un utente |
| `categories` | le categorie di un utente (Cibo, Casa, ...) |
| `transactions` | i movimenti: entrate e uscite |
| `recurring_transactions` | le regole di spese/entrate che si ripetono (dopo l'MVP) |
| `savings_goals` | gli obiettivi di risparmio (dopo l'MVP) |
| `goal_contributions` | i movimenti collegati a un obiettivo (dopo l'MVP) |
| `account_deletions` | una riga anonima per ogni account cancellato, per le statistiche |

```mermaid
erDiagram
    users ||--o{ current_accounts : possiede
    users ||--o{ categories : possiede
    users ||--o{ transactions : possiede
    users ||--o{ recurring_transactions : possiede
    users ||--o{ savings_goals : possiede
    users ||--o{ goal_contributions : possiede
    current_accounts ||--o{ transactions : contiene
    categories ||--o{ transactions : classifica
    recurring_transactions |o--o{ transactions : genera
    savings_goals ||--o{ goal_contributions : riceve
    transactions ||--o| goal_contributions : collegata
    current_accounts ||--o{ recurring_transactions : su
    categories ||--o{ recurring_transactions : classifica
```

`account_deletions` non compare nel diagramma perché, di proposito, non è collegata a nessuna tabella.

L'idea centrale: **ogni riga appartiene a un utente**. Quasi tutte le tabelle hanno una colonna `users_id`, e il database stesso impedisce di mescolare i dati di utenti diversi (vedi sezione 4.4).

---

## 2. Le tabelle, una per una

### `users`
Chi si registra.
- `email` è unica e sempre minuscola (così `Mario@x.it` e `mario@x.it` non sono due account).
- `password_hash` contiene l'hash della password (pwdlib/argon2). La password in chiaro non esiste mai nel database. L'hash non ha bisogno di essere `UNIQUE`: contiene un salt casuale, quindi due password uguali producono hash diversi.
- `role`: `admin` o `subscriber` (il visitatore non registrato non è nel database).
- `date_of_birth`: il CHECK impone almeno 14 anni.
- `suspended_at`: vuoto = account attivo; con una data = account **sospeso dall'utente stesso**. I dati restano intatti; l'admin può vedere nelle statistiche quanti account sono sospesi e quanti attivi.

### `current_accounts`
Il conto. Contiene nome, tipologia (`checking`, `card`, `cash`, `savings`), saldo iniziale, data del saldo iniziale e, facoltativi, IBAN e BIC.
- **Il saldo non è una colonna.** Si calcola dai movimenti (sezione 5.4). Se lo salvassi, ogni modifica o cancellazione di un movimento potrebbe lasciare il saldo sbagliato; calcolandolo non può mai essere incoerente.
- **`opening_balance` e `opening_date`:** il saldo iniziale vale all'inizio del giorno `opening_date` (di default il giorno di creazione del conto). I movimenti da quella data in poi si sommano al saldo iniziale; quelli precedenti (per esempio importati dei mesi passati) non cambiano il saldo attuale e servono a ricostruire il grafico all'indietro.
- **IBAN:** qualsiasi paese (fino a 34 caratteri), salvato senza spazi e in maiuscolo. Il database controlla il formato; la cifra di controllo (mod 97) la controlla il backend con `schwifty`.
- Nell'MVP c'è **un conto per utente**: lo garantisce l'indice unico `UQ_current_accounts_users_id`.
- **Un conto con movimenti non si può cancellare** (`NO ACTION`, sezione 4.3).
- **Per passare a più conti** non basta togliere quell'indice: servono anche i trasferimenti (un nuovo valore di `type` e il CHECK su `type` da cambiare) e l'archiviazione dei conti, come per le categorie.

### `categories`
Le categorie **di un utente**, con `name`, `badge_color`, `archived_at` e `is_default`.
- Due utenti possono avere entrambi "Cibo": sono due righe diverse, una per utente.
- Per lo stesso utente il nome è unico senza distinguere maiuscole (`UNIQUE (users_id, lower(name))`).
- **`badge_color`** è obbligatorio: nome di un colore della palette fissa, `blue` se l'utente non lo sceglie.
- **Non si cancellano, si archiviano:** `archived_at` è vuoto se la categoria è attiva, ha la data se è archiviata. Una categoria archiviata non compare nella scelta per i nuovi movimenti, ma i vecchi movimenti la mantengono.
- **Il nome resta occupato anche da archiviata.** Se l'utente archivia "Palestra" e poi prova a crearne una nuova con lo stesso nome, il database lo rifiuta: il backend gli propone di riattivare quella archiviata.
- **`is_default` (la categoria predefinita).** All'inizio si chiama "Altro". È quella in cui l'import mette i movimenti con una categoria sconosciuta. Il backend la trova con `is_default = true`, non con il nome, quindi l'utente può rinominarla. Il database garantisce che ogni utente abbia **al massimo una** categoria predefinita (indice unico parziale) e che **non sia archiviata** (CHECK). Al backend resta il divieto di cancellarla o di toglierle il flag.
- Alla registrazione l'app crea per il nuovo utente le sue categorie predefinite, tra cui quella con `is_default = true`.

### `transactions`
Il cuore: ogni entrata o uscita.
- `type`: `inflows` (entrata) o `outflows` (uscita).
- `amount`: **positivo per le entrate, negativo per le uscite, mai zero.** Il CHECK `ck_transactions_type_amount` verifica che tipo e segno siano coerenti.
- `date` è di tipo `date` (non `timestamp`): a un movimento interessa il giorno, non l'ora. Così non ci sono problemi di fuso orario (un movimento del 1° dicembre resta del 1° dicembre).
- `recurring_transactions_id` e `occurrence_date`: se il movimento è nato da una regola ricorrente, dicono quale regola e per quale occorrenza (vedi sezione 5.5).
- `users_id` è ripetuto anche qui apposta, per le chiavi composte (sezione 4.4).

### `recurring_transactions` (dopo l'MVP)
Una regola dichiarata dall'utente: "pago Netflix 12,99 ogni mese dal 5 gennaio".
- `frequency`: `weekly`, `monthly`, `yearly`.
- `add_date`: la data della prima occorrenza; le altre si deducono da qui e dalla frequenza.
- `end_date`: la fine dell'abbonamento (facoltativa).
- `generated_until`: fino a che data il job ha già generato le occorrenze (vuota = nessuna). Serve a non ricreare un'occorrenza che l'utente ha cancellato (sezione 5.5).
- Non è un movimento: è lo **stampo** dei movimenti.

### `savings_goals` (dopo l'MVP)
Gli obiettivi di risparmio: nome, descrizione, `target_amount` (maggiore di zero, nessun default), scadenza facoltativa, `goal_achieved` e `date_goal_achieved`.
- Il CHECK `ck_savings_goals_achieved` impone che flag e data siano coerenti: `goal_achieved` è vero **se e solo se** c'è una data di raggiungimento.
- **L'importo risparmiato non è salvato.** Si calcola sommando i movimenti collegati all'obiettivo.
- **"Raggiunto" è un evento storico:** se dopo aver raggiunto l'obiettivo l'utente scollega un movimento e il risparmiato scende sotto il target, l'obiettivo resta "raggiunto il 3 marzo". È una scelta voluta.

### `goal_contributions` (dopo l'MVP)
Tabella di collegamento: dice "questo movimento conta per questo obiettivo".
- `transactions_id` è `UNIQUE`: un movimento può contribuire al massimo a **un** obiettivo.
- Non ha un importo proprio: il contributo è l'importo del movimento. Così non esistono due cifre che possano divergere.

### `account_deletions`
Statistiche anonime sulle cancellazioni, per capire perché e dopo quanto tempo le persone lasciano l'app.
- Una riga per ogni account `subscriber` cancellato (gli admin non vengono contati).
- Contiene solo: mese di cancellazione, mese di registrazione, mesi di utilizzo, fascia d'età (`14-17`, `18-24`, `25-34`, `35-44`, `45-54`, `55+`), numero di movimenti inseriti, se usava ricorrenze, se aveva obiettivi, motivo facoltativo.
- **Non contiene** id dell'utente, email, nome, date esatte, data di nascita né movimenti: per questo non è un dato personale e può restare dopo la cancellazione, senza andare contro il diritto alla cancellazione del GDPR.
- **Non ha chiavi esterne:** se puntasse a `users`, la cascata la cancellerebbe insieme all'utente.
- Il motivo (`reason`) si sceglie da un elenco fisso: `too_complicated`, `missing_features`, `other_app`, `privacy`, `not_needed`, `other`. Niente testo libero, perché l'utente potrebbe scriverci dati personali.
- La riga la scrive il **database stesso** con un trigger (sezione 5.8): il backend non può dimenticarsene.

---

## 3. Tipi di dato e perché

| Scelta | Motivo |
|---|---|
| `decimal(12,2)` per i soldi | esatto al centesimo. `float` darebbe errori tipo `0.1 + 0.2 = 0.30000000000000004` |
| `date` per le date dei movimenti e per `opening_date` | interessa il giorno, niente fuso orario |
| `timestamptz` per `created_at`, `archived_at`, `suspended_at` | sono istanti precisi nel tempo; Postgres li salva in UTC |
| `text` per i nomi | in Postgres non è più lento di `varchar(n)` e non impone limiti arbitrari |
| `varchar(34)` per l'IBAN | 34 è la lunghezza massima di un IBAN; `varchar` non aggiunge spazi come `char` |
| `bool` per `is_default` e `goal_achieved` | vero/falso, con default `false` |
| `GENERATED ALWAYS AS IDENTITY` per gli id | numeri progressivi creati dal database; non si possono scrivere a mano per errore |

**char vs varchar:** `char(n)` riempie di spazi fino a `n` caratteri; `varchar(n)` salva solo ciò che scrivi. Non c'è nessun vantaggio di velocità per `char`, per questo si usa `varchar` o `text`.

---

## 4. Come il database difende i dati

### 4.1 Chiavi primarie e uniche
- Ogni tabella ha `id` come **chiave primaria**: unica e non nulla per definizione. Per questo non serve scrivere anche `UNIQUE` sugli id.
- `users.email` è **unica**.

### 4.2 Indici
Un **indice** è una struttura ordinata che Postgres tiene accanto alla tabella per trovare le righe senza leggerle tutte (come l'indice di un libro).
- Un indice **`UNIQUE`** è anche una regola: il valore (o la coppia di valori) non può ripetersi.
- Un indice **composto** copre più colonne insieme. L'ordine conta: `(users_id, date)` aiuta le ricerche "per utente" e "per utente + data", non quelle "solo per data".
- Un indice **parziale** vale solo per le righe che rispettano una condizione. `UNIQUE (users_id) WHERE is_default` vuol dire "tra le categorie predefinite, una sola per utente"; le altre categorie non sono coinvolte.
- Esempi: `UNIQUE (users_id, lower(name))` su `categories` (nome unico per utente); `(users_id, date)` su `transactions` (la ricerca più frequente: i movimenti di un utente in un periodo).
- Ogni tabella ha un indice che **inizia con `users_id`**. Quando si cancella un utente, Postgres deve trovare le sue righe in tutte le tabelle: senza questi indici le leggerebbe per intero.

### 4.3 Chiavi esterne semplici
Una chiave esterna dice "questo valore deve esistere nell'altra tabella". Es. `categories.users_id → users.id`: non puoi avere una categoria di un utente che non esiste.
Cosa succede quando si cancella la riga "padre" (`ON DELETE`):
- **`CASCADE`**: si cancellano anche le righe figlie. Usato da `users` verso tutti i suoi dati: cancellando l'account sparisce tutto.
- **`NO ACTION`**: la cancellazione del padre viene **rifiutata** se esistono figli. Usato da `categories` e da `current_accounts` verso i movimenti e le ricorrenze: una categoria o un conto usati non si possono cancellare, quindi si archiviano.
- **`SET NULL`**: il campo figlio diventa vuoto. Usato dai movimenti verso la ricorrenza: se cancelli la regola, i movimenti già registrati restano (e perdono solo il collegamento).

`NO ACTION` non blocca la cancellazione dell'account: Postgres lo controlla **alla fine dell'istruzione**, quando la cascata partita da `users` ha già rimosso anche i movimenti. (`RESTRICT`, che si controlla subito, invece la bloccherebbe.)

### 4.4 Chiavi esterne **composte** (l'integrità tra utenti)
Problema: con una chiave esterna semplice su `categories_id`, basterebbe che la categoria *esista*. Un bug o un attacco (IDOR: cambiare un id nella richiesta) potrebbe far usare a un utente la categoria o il conto **di un altro utente**.

Soluzione: la chiave esterna è sulla **coppia** `(categories_id, users_id)` e punta a `categories (id, users_id)`.

```
transactions (categories_id, users_id)  →  categories (id, users_id)
```

Una transazione dell'utente 1 può usare solo categorie la cui coppia sia `(id, 1)`. Una categoria dell'utente 2 ha `users_id = 2` e viene rifiutata dal database, qualunque cosa faccia il codice.

Perché serve un indice unico su `(id, users_id)`: Postgres richiede che le colonne a cui punta una chiave esterna siano coperte da un vincolo unico. L'`id` è già unico da solo, ma serve l'indice sulla **coppia** (`UQ_categories_id_users_id` e analoghi).

Dove è applicato: transazioni → conto, categoria, ricorrenza; ricorrenze → conto, categoria; contributi → transazione e obiettivo (così un obiettivo e il movimento che lo alimenta appartengono sempre allo stesso utente).

Dettaglio tecnico: `ON DELETE SET NULL (recurring_transactions_id)` azzera **solo** quella colonna. Senza l'elenco delle colonne Postgres proverebbe ad azzerare anche `users_id`, che è `NOT NULL`, e fallirebbe. Questa sintassi richiede PostgreSQL 15 o superiore.

**Nota:** il database è l'ultima difesa. Il backend deve comunque filtrare sempre per `users_id` preso dal token (non dal corpo della richiesta) e avere test per questo.

### 4.5 CHECK
Regole sui valori di una riga, controllate dal database a ogni inserimento o modifica.

| Tabella | Regole |
|---|---|
| `users` | nome e cognome non vuoti; email minuscola e con formato valido; `password_hash` che inizia con `$` (evita di salvare per sbaglio una password in chiaro); ruolo `admin`/`subscriber`; almeno 14 anni |
| `current_accounts` | nome non vuoto; tipologia ammessa; `opening_date` tra il 1900 e il 2100; IBAN di qualsiasi paese (2 lettere, 2 cifre, 11-30 lettere o cifre maiuscole, senza spazi) o vuoto; BIC di 8 o 11 caratteri o vuoto |
| `categories` | nome non vuoto; colore nella palette; la categoria predefinita non può essere archiviata |
| `transactions` | nome non vuoto; tipo valido; segno coerente col tipo e importo diverso da zero; data tra il 1900 e il 2100; se c'è una ricorrenza deve esserci `occurrence_date` |
| `recurring_transactions` | nome non vuoto; importo diverso da zero; frequenza valida; `end_date` e `generated_until` non prima di `add_date` |
| `savings_goals` | nome non vuoto; importo obiettivo maggiore di zero; flag raggiunto coerente con la data |

I CHECK sono una rete di sicurezza: i controlli "belli" con messaggi chiari li fa Pydantic nel backend, ma il database garantisce che nessun dato sbagliato entri mai, anche da script, import o bug.

---

## 5. Cosa succede nei casi concreti

### 5.1 Registrazione
1. Il backend riceve i dati, controlla l'età e l'accettazione dell'informativa, calcola l'hash della password.
2. Inserisce la riga in `users`.
3. Crea il suo conto (`current_accounts`, saldo iniziale 0 e `opening_date` = oggi) e le sue categorie predefinite (`categories`, una con `is_default = true`), tutto **in una sola transazione di database**: o entra tutto o niente.
4. L'utente poi imposta saldo iniziale e data dal suo profilo.

### 5.2 Login e richieste protette
1. Al login il backend verifica email e password e crea il JWT, salvato in un cookie httpOnly.
2. A ogni richiesta protetta, `get_current_user` legge il token **e carica l'utente dal database**:
   - se l'utente non esiste più (account cancellato) → **401**;
   - se `suspended_at` è valorizzato → accesso bloccato, l'unica azione permessa è la riattivazione.
3. Senza questo controllo un token rimasto nel browser funzionerebbe fino alla scadenza anche dopo la cancellazione dell'account.

### 5.3 Inserire un movimento
1. Il backend prende `users_id` dal token.
2. Inserisce in `transactions` con il conto e la categoria scelti.
3. Il database verifica: conto e categoria sono dello stesso utente (chiavi composte); tipo e segno coerenti; importo non zero.
4. Il saldo si aggiorna da solo, perché è calcolato.

### 5.4 Calcolare il saldo e i dati dei grafici
```sql
-- saldo attuale del conto: saldo iniziale + movimenti da opening_date in poi
SELECT a.opening_balance
       + COALESCE(SUM(t.amount) FILTER (WHERE t.date >= a.opening_date), 0) AS saldo
FROM current_accounts a
LEFT JOIN transactions t
       ON t.current_accounts_id = a.id AND t.users_id = a.users_id
WHERE a.users_id = :user_id
GROUP BY a.id;

-- saldo a fine mese, anche per i mesi prima di opening_date
WITH conto AS (
  SELECT id, users_id, opening_balance, opening_date
  FROM current_accounts WHERE users_id = :user_id
),
partenza AS (   -- saldo "prima di tutti i movimenti"
  SELECT c.id,
         c.opening_balance - COALESCE((
           SELECT SUM(t.amount) FROM transactions t
           WHERE t.current_accounts_id = c.id AND t.users_id = c.users_id
             AND t.date < c.opening_date), 0) AS saldo_partenza
  FROM conto c
),
mesi AS (
  SELECT current_accounts_id AS id, date_trunc('month', date)::date AS mese,
         SUM(amount) AS netto
  FROM transactions WHERE users_id = :user_id
  GROUP BY 1, 2
)
SELECT m.mese,
       p.saldo_partenza + SUM(m.netto) OVER (ORDER BY m.mese) AS saldo_fine_mese
FROM mesi m JOIN partenza p USING (id)
ORDER BY m.mese;

-- entrate vs uscite per mese
-- ::date perché date_trunc restituisce un timestamp con fuso orario,
-- che in JavaScript può diventare l'ultimo giorno del mese prima
SELECT date_trunc('month', date)::date AS mese,
       SUM(amount) FILTER (WHERE type = 'inflows')  AS entrate,
       -SUM(amount) FILTER (WHERE type = 'outflows') AS uscite
FROM transactions
WHERE users_id = :user_id
GROUP BY mese ORDER BY mese;

-- spese per categoria
SELECT c.name, -SUM(t.amount) AS totale
FROM transactions t
JOIN categories c ON c.id = t.categories_id AND c.users_id = t.users_id
WHERE t.users_id = :user_id AND t.type = 'outflows'
GROUP BY c.name ORDER BY totale DESC;
```
Esempio provato sullo schema: saldo iniziale 1.000 € al 1° dicembre, movimenti importati di settembre (−100), ottobre (+500), novembre (−200) e uno di dicembre (−50). Saldo attuale: 950 €. Saldo a fine mese: settembre 700, ottobre 1.200, novembre 1.000, dicembre 950.

Il segno negativo delle uscite rende il saldo una semplice somma. L'indice `(users_id, date)` rende veloci le query per periodo.

**Saldo nel tempo su un periodo (es. solo ottobre–dicembre).** La query sopra fa una somma progressiva dall'inizio di tutti i movimenti. Se metti il filtro del periodo dentro il CTE `mesi`, la somma riparte da zero e i saldi vengono sbagliati. Calcola tutta la serie e **filtra il periodo sul risultato finale**:
```sql
SELECT * FROM ( ...query del saldo a fine mese... ) s
WHERE s.mese BETWEEN date_trunc('month', CAST(:date_from AS date))::date
                 AND CAST(:date_to AS date);
```
(`CAST(... AS date)` invece di `:date_from::date`: con SQLAlchemy i `::` subito dopo un parametro creano confusione.)

Per entrate/uscite e spese per categoria invece il filtro del periodo va direttamente nel `WHERE`: lì non c'è nessuna somma progressiva.

### 5.5 Ricorrenze (dopo l'MVP)
- L'utente crea una regola in `recurring_transactions`.
- Un job periodico genera le occorrenze **tra `generated_until` e oggi** (dalla `add_date` la prima volta), inserendo normali movimenti in `transactions` con `recurring_transactions_id` e `occurrence_date`, e poi aggiorna `generated_until`. Tutto in una transazione di database.
- **Occorrenza cancellata dall'utente** (quel mese non l'ha pagata): resta cancellata, perché il job non torna mai su date già elaborate.
- **Doppioni:** l'indice unico `(recurring_transactions_id, occurrence_date)` impedisce di generare due volte la stessa occorrenza, anche se il job gira due volte in parallelo: il secondo inserimento viene rifiutato.
- **Modificare una regola:** nome, importo e categoria si possono cambiare (valgono per le occorrenze future). `add_date` e `frequency` invece no, se la regola ha già generato occorrenze, perché le date calcolate non coinciderebbero più con quelle già create: si chiude la regola (`end_date`) e se ne crea una nuova.
- Se cancelli la regola, i movimenti già generati restano e perdono solo il collegamento.
- Per le **previsioni** le occorrenze future si calcolano al volo dalla regola, senza salvarle.

### 5.6 Archiviare una categoria
- `UPDATE categories SET archived_at = now() WHERE id = ... AND users_id = ...`
- I movimenti non cambiano e non spariscono.
- Il frontend non mostra più la categoria nel menu di scelta, ma la mostra negli elenchi dei vecchi movimenti.
- La categoria predefinita non si può archiviare: lo vieta il CHECK `ck_categories_default_not_archived`.
- Cancellare una categoria con movimenti è rifiutato dal database (`NO ACTION`): è voluto.
- Per riattivarla: `archived_at = NULL`. È anche quello che l'app propone se l'utente prova a ricreare una categoria con lo stesso nome.

### 5.7 Obiettivi di risparmio (dopo l'MVP)
- L'utente crea l'obiettivo; poi collega dei movimenti (di solito versamenti verso un conto risparmio, quando ci saranno più conti e i trasferimenti) inserendo righe in `goal_contributions`.
- Risparmiato = somma degli importi dei movimenti collegati; percentuale = risparmiato / `target_amount`.
- Quando raggiunge il target, il backend imposta insieme `goal_achieved = true` e `date_goal_achieved`. Non li toglie più, anche se il risparmiato scende (evento storico).

### 5.8 Cancellazione dell'account
Il backend, dopo aver chiesto la password e (facoltativo) il motivo, esegue in una sola transazione:
```sql
BEGIN;
SELECT set_config('app.deletion_reason', :reason, true);   -- facoltativo; solo valori dell'elenco
DELETE FROM users WHERE id = :user_id;
COMMIT;
```
`SET LOCAL app.deletion_reason = :reason` sembrerebbe più semplice, ma `SET` non accetta parametri e con SQLAlchemy dà errore. `set_config(..., true)` fa la stessa cosa (vale fino alla fine della transazione) e accetta parametri. Con SQLAlchemy:
```python
db.execute(text("SELECT set_config('app.deletion_reason', :r, true)"), {"r": reason or ""})
db.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
```
1. **Prima** della cancellazione parte il trigger `trg_users_log_deletion` (`BEFORE DELETE`): conta i movimenti, guarda se c'erano ricorrenze e obiettivi, calcola fascia d'età e mesi di utilizzo e scrive la riga anonima in `account_deletions`. Deve partire prima, perché dopo la cascata i movimenti non ci sono più.
2. Poi `DELETE FROM users` cancella a cascata conto, categorie, movimenti, ricorrenze, obiettivi e contributi. Una sola istruzione, nessun dato orfano: è la base del diritto alla cancellazione (GDPR).
I vincoli `NO ACTION` su conti e categorie non la bloccano, perché sono controllati alla fine dell'istruzione, quando la cascata ha già rimosso anche i movimenti (provato sullo schema).
Subito dopo, il token rimasto nel browser smette di funzionare (sezione 5.2).

Se il motivo passato non è nell'elenco, il CHECK su `account_deletions` fallisce e **l'intera cancellazione viene annullata**: niente dati sbagliati nelle statistiche. Per questo il backend valida il motivo con un `Enum` Pydantic prima di inviarlo.

Statistiche per l'admin (la pagina admin si fa solo se avanza tempo prima del demo day; la tabella si riempie comunque), sempre aggregate:
```sql
-- perché se ne vanno e dopo quanto
SELECT reason, count(*) AS account, round(avg(months_active), 1) AS mesi_medi
FROM account_deletions
GROUP BY reason ORDER BY account DESC;

-- cancellazioni per mese
SELECT deleted_month, count(*) FROM account_deletions
GROUP BY deleted_month ORDER BY deleted_month;
```
Nell'interfaccia admin conviene mostrare solo i totali e non le singole righe: con pochi utenti, una riga molto particolare (es. fascia 14-17 in un mese con una sola cancellazione) potrebbe far intuire di chi si tratta.

### 5.9 Sospensione dell'account (da parte dell'utente, dopo l'MVP)
Sospendere non è cancellare: è un "mettimi in pausa".
- L'utente sospende il proprio account dalle impostazioni: `UPDATE users SET suspended_at = now() WHERE id = :user_id`.
- Finché è sospeso l'account non è attivo (le rotte sono bloccate, sezione 5.2), ma **tutti i dati restano** (conto, categorie, movimenti).
- Per riattivarlo l'utente fa login e conferma la riattivazione: `suspended_at = NULL`.
- Per l'admin è un dato statistico, insieme a numero di utenti e registrazioni:
```sql
SELECT COUNT(*) FILTER (WHERE suspended_at IS NULL)     AS attivi,
       COUNT(*) FILTER (WHERE suspended_at IS NOT NULL) AS sospesi
FROM users
WHERE role = 'subscriber';
```
La query restituisce solo conteggi: l'admin non legge i movimenti di nessuno.

### 5.10 Importazione CSV
L'import avviene in due richieste separate, e il server non conserva nulla tra l'una e l'altra.

**Anteprima**
1. Il backend legge il file, valida ogni riga con Pydantic e poi scarta il file.
2. Per ogni riga valida controlla se è un **possibile duplicato**: stessi `date`, `amount` e `name` di un movimento già presente nel conto, oppure di un'altra riga dello stesso file.
```sql
SELECT 1 FROM transactions
WHERE users_id = :user_id AND current_accounts_id = :account_id
  AND date = :date AND amount = :amount AND lower(name) = lower(:name)
LIMIT 1;
```
3. Restituisce le righe con il loro stato: valida, errore (con il motivo), possibile duplicato (mostrata deselezionata).

**Conferma**
1. Il client rimanda in JSON le righe scelte dall'utente, con le eventuali correzioni (per esempio la categoria).
2. Il backend le **rivalida con lo stesso modello Pydantic** e **rifà il controllo dei duplicati**, perché nel frattempo l'utente potrebbe aver inserito movimenti a mano. Le righe che l'utente ha scelto di importare anche se segnate come duplicato vengono importate; se invece compaiono duplicati nuovi, non segnalati in anteprima, il backend non inserisce nulla e li rimanda all'utente perché decida.
3. Una categoria sconosciuta e non corretta diventa la categoria con `is_default = true`.
4. Inserisce tutto in **una sola transazione** di database (tutto o niente). Se anche una sola riga viola un vincolo, la transazione viene annullata (`ROLLBACK`) e nulla entra.

**Doppio clic su "Conferma".** Due richieste di conferma in parallelo non si vedono a vicenda: entrambe controllano i duplicati prima che l'altra abbia inserito, e le righe entrano due volte. Il database non lo impedisce, perché due movimenti uguali possono essere veri. Per la demo basta che il frontend disattivi il pulsante dopo il primo clic; dopo la demo si può bloccare la riga del conto durante l'import (`SELECT ... FROM current_accounts WHERE id = :id FOR UPDATE`), così la seconda conferma aspetta la prima e trova i duplicati.

---

## 6. Transazioni di database (ACID)
Una **transazione di database** raggruppa più operazioni in un blocco atomico: o vanno a buon fine tutte (`COMMIT`) o nessuna (`ROLLBACK`). Si usa in registrazione, import, generazione delle ricorrenze e cancellazione account. Non va confusa con la tabella `transactions` (i movimenti finanziari): stesso nome, concetto diverso.

---

## 7. Cosa NON è nel database (di proposito)
- **Il saldo** e **l'importo risparmiato**: si calcolano, così non possono andare fuori sincrono.
- **Il file CSV caricato**: non viene salvato, nemmeno tra anteprima e conferma.
- **Le occorrenze future delle ricorrenze**: si calcolano al volo per le previsioni.
- **I dati di chi ha cancellato l'account**: resta solo la riga anonima in `account_deletions`.
- **Il visitatore**: non è un ruolo.
- **Le password in chiaro**: mai.

---

## 8. Come lavorare con lo schema
- **Per l'MVP il database si crea sempre da zero** con lo script `gestione_finanze.sql`:
  ```sql
  DROP SCHEMA IF EXISTS gestione_finanze CASCADE;       -- solo per ripartire da zero
  ALTER DATABASE nome_db SET timezone = 'Europe/Rome';  -- una volta per database
  ```
  poi `psql -d nome_db -f gestione_finanze.sql`. Lo script usa `CREATE TABLE IF NOT EXISTS`, quindi rilanciato su un database esistente non lo svuota: per ripartire serve il `DROP SCHEMA`.
- **Fuso orario:** `current_date` (default di `opening_date` e controllo dei 14 anni) usa il fuso della sessione. Senza `ALTER DATABASE ... SET timezone`, tra mezzanotte e l'una (o le due d'estate) il database penserebbe di essere ancora al giorno prima.
- **Schema `gestione_finanze`:** le tabelle non sono in `public`. Il backend lo deve sapere, altrimenti non le trova:
  ```python
  engine = create_engine(DATABASE_URL, connect_args={"options": "-csearch_path=gestione_finanze"})
  ```
- **Dopo l'MVP** le modifiche si fanno con **Alembic** (migrazioni versionate), non ricreando il database.
- **Testa i vincoli** con pytest: inserimenti sbagliati che il database deve rifiutare (movimento con la categoria di un altro utente, importo col segno sbagliato, ricorrenza duplicata, seconda categoria predefinita, conto con movimenti cancellato, motivo di cancellazione non valido); e, dopo la cancellazione di un account, l'esistenza della riga in `account_deletions`.
- Per vedere come Postgres usa gli indici: `EXPLAIN ANALYZE <query>`.
