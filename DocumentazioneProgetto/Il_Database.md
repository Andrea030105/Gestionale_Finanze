# Il Database
Vedi anche [[1_Requisiti_funzionali]], [[2_Specifiche_tecniche]], [[Le Funzioni]].

Questo file spiega come funziona il database di Gestione Finanze: cosa contiene, perché è fatto così, e che cosa succede nei casi concreti. Fa riferimento allo schema `gestione_finanze_corretto.sql` (PostgreSQL 15 o superiore).

---

## 1. Visione d'insieme

Il database è **relazionale**: i dati stanno in tabelle e le tabelle sono collegate da **chiavi esterne**. Ci sono 6 tabelle:

| Tabella | Cosa rappresenta |
|---|---|
| `users` | gli utenti dell'app (e gli admin) |
| `current_accounts` | il conto di un utente |
| `categories` | le categorie di un utente (Cibo, Casa, ...) |
| `transactions` | i movimenti: entrate e uscite |
| `recurring_transactions` | le regole di spese/entrate che si ripetono |
| `savings_goals` + `goal_contributions` | gli obiettivi di risparmio e i movimenti collegati |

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

L'idea centrale: **ogni riga appartiene a un utente**. Quasi tutte le tabelle hanno una colonna `users_id`, e il database stesso impedisce di mescolare i dati di utenti diversi (vedi sezione 4).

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
Il conto. Contiene nome, tipologia (`checking`, `card`, `cash`, `savings`), `opening_balance` e, facoltativi, IBAN e BIC.
- **Il saldo non è una colonna.** Si calcola: `opening_balance + SUM(amount dei movimenti)`. Se lo salvassi, ogni modifica o cancellazione di un movimento potrebbe lasciare il saldo sbagliato; calcolandolo non può mai essere incoerente.
- Nell'MVP c'è **un conto per utente**: lo garantisce l'indice unico `UQ_current_accounts_users_id`. Per supportare più conti basta eliminare quell'indice.

### `categories`
Le categorie **di un utente**, con `name` e `badge_color` (nome di un colore della palette fissa).
- Due utenti possono avere entrambi "Cibo": sono due righe diverse, una per utente.
- Per lo stesso utente il nome è unico senza distinguere maiuscole (`UNIQUE (users_id, lower(name))`).
- **Non si cancellano, si archiviano:** `archived_at` è vuoto se la categoria è attiva, ha la data se è archiviata. Una categoria archiviata non compare nella scelta per i nuovi movimenti, ma i vecchi movimenti la mantengono.
- Alla registrazione l'app crea per il nuovo utente le sue categorie predefinite (incluso "Altro").

### `transactions`
Il cuore: ogni entrata o uscita.
- `type`: `inflows` (entrata) o `outflows` (uscita).
- `amount`: **positivo per le entrate, negativo per le uscite, mai zero.** Il CHECK `ck_transactions_type_amount` verifica che tipo e segno siano coerenti.
- `date` è di tipo `date` (non `timestamp`): a un movimento interessa il giorno, non l'ora. Così non ci sono problemi di fuso orario (un movimento del 1° dicembre resta del 1° dicembre).
- `recurring_transactions_id` e `occurrence_date`: se il movimento è nato da una regola ricorrente, dicono quale regola e per quale occorrenza (vedi sezione 5.4).
- `users_id` è ripetuto anche qui apposta, per le chiavi composte (sezione 4).

### `recurring_transactions`
Una regola dichiarata dall'utente: "pago Netflix 12,99 ogni mese dal 5 gennaio".
- `frequency`: `weekly`, `monthly`, `yearly`.
- `add_date`: la data della prima occorrenza; le altre si deducono da qui e dalla frequenza.
- `end_date`: la fine dell'abbonamento (facoltativa).
- Non è un movimento: è lo **stampo** dei movimenti futuri.

### `savings_goals`
Gli obiettivi di risparmio: nome, descrizione, `target_amount` (maggiore di zero, nessun default), scadenza facoltativa, `goal_achieved` e `date_goal_achieved`.
- Il CHECK `ck_savings_goals_achieved` impone che flag e data siano coerenti: `goal_achieved` è vero **se e solo se** c'è una data di raggiungimento.
- **L'importo risparmiato non è salvato.** Si calcola sommando i movimenti collegati all'obiettivo.

### `goal_contributions`
Tabella di collegamento: dice "questo movimento conta per questo obiettivo".
- `transactions_id` è `UNIQUE`: un movimento può contribuire al massimo a **un** obiettivo.
- Non ha un importo proprio: il contributo è l'importo del movimento. Così non esistono due cifre che possano divergere.

---

## 3. Tipi di dato e perché

| Scelta | Motivo |
|---|---|
| `decimal(12,2)` per i soldi | esatto al centesimo. `float` darebbe errori tipo `0.1 + 0.2 = 0.30000000000000004` |
| `date` per le date dei movimenti | interessa il giorno, niente fuso orario |
| `timestamptz` per `created_at`, `archived_at`, `suspended_at` | sono istanti precisi nel tempo; Postgres li salva in UTC |
| `text` per i nomi | in Postgres non è più lento di `varchar(n)` e non impone limiti arbitrari |
| `varchar(27)` per l'IBAN | lunghezza massima, senza gli spazi aggiunti di `char` |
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
- Esempi: `UNIQUE (users_id, lower(name))` su `categories` (nome unico per utente); `(users_id, date)` su `transactions` (la ricerca più frequente: i movimenti di un utente in un periodo).

### 4.3 Chiavi esterne semplici
Una chiave esterna dice "questo valore deve esistere nell'altra tabella". Es. `categories.users_id → users.id`: non puoi avere una categoria di un utente che non esiste.
Cosa succede quando si cancella la riga "padre" (`ON DELETE`):
- **`CASCADE`**: si cancellano anche le righe figlie. Usato da `users` verso tutti i suoi dati: cancellando l'account sparisce tutto.
- **`NO ACTION`**: la cancellazione del padre viene **rifiutata** se esistono figli. Usato da `categories` verso `transactions`: una categoria con movimenti non si può cancellare, quindi si archivia.
- **`SET NULL`**: il campo figlio diventa vuoto. Usato dai movimenti verso la ricorrenza: se cancelli la regola, i movimenti già registrati restano (e perdono solo il collegamento).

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
| `current_accounts` | nome non vuoto; tipologia ammessa; IBAN italiano (`IT` + 25 caratteri) o vuoto; BIC di 8 o 11 caratteri o vuoto |
| `categories` | nome non vuoto; colore nella palette |
| `transactions` | nome non vuoto; tipo valido; segno coerente col tipo e importo diverso da zero; data tra il 1900 e il 2100; se c'è una ricorrenza deve esserci `occurrence_date` |
| `recurring_transactions` | importo diverso da zero; frequenza valida; `end_date` non prima di `add_date` |
| `savings_goals` | importo obiettivo maggiore di zero; flag raggiunto coerente con la data |

I CHECK sono una rete di sicurezza: i controlli "belli" con messaggi chiari li fa Pydantic nel backend, ma il database garantisce che nessun dato sbagliato entri mai, anche da script, import o bug.

---

## 5. Cosa succede nei casi concreti

### 5.1 Registrazione
1. Il backend riceve email e password, controlla l'età, calcola l'hash.
2. Inserisce la riga in `users`.
3. Crea il suo conto (`current_accounts`) e le sue categorie predefinite (`categories`), tutto **in una sola transazione di database**: o entra tutto o niente.

### 5.2 Inserire un movimento
1. Il backend prende `users_id` dal token.
2. Inserisce in `transactions` con il conto e la categoria scelti.
3. Il database verifica: conto e categoria sono dello stesso utente (chiavi composte); tipo e segno coerenti; importo non zero.
4. Il saldo si aggiorna da solo, perché è calcolato.

### 5.3 Calcolare il saldo e i dati dei grafici
```sql
-- saldo del conto
SELECT a.opening_balance + COALESCE(SUM(t.amount), 0) AS saldo
FROM current_accounts a
LEFT JOIN transactions t ON t.current_accounts_id = a.id
WHERE a.users_id = :user_id
GROUP BY a.id;

-- entrate vs uscite per mese
SELECT date_trunc('month', date) AS mese,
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
Il segno negativo delle uscite rende il saldo una semplice somma. L'indice `(users_id, date)` rende veloci le query per periodo.

### 5.4 Ricorrenze
- L'utente crea una regola in `recurring_transactions`.
- Quando un'occorrenza va registrata, si inserisce un normale movimento in `transactions` con `recurring_transactions_id` e `occurrence_date` valorizzati.
- L'indice unico `(recurring_transactions_id, occurrence_date)` impedisce di generare **due volte** la stessa occorrenza (es. se il job gira due volte): il secondo inserimento viene rifiutato.
- Se cancelli la regola, i movimenti già generati restano e perdono solo il collegamento.

### 5.5 Archiviare una categoria
- `UPDATE categories SET archived_at = now() WHERE id = ... AND users_id = ...`
- I movimenti non cambiano e non spariscono.
- Il frontend non mostra più la categoria nel menu di scelta, ma la mostra negli elenchi dei vecchi movimenti.
- "Altro" non si può archiviare: lo vieta il backend (e i test).
- Cancellare una categoria con movimenti è rifiutato dal database (`NO ACTION`): è voluto.

### 5.6 Obiettivi di risparmio (dopo l'MVP)
- L'utente crea l'obiettivo; poi collega dei movimenti (di solito versamenti verso un conto risparmio) inserendo righe in `goal_contributions`.
- Risparmiato = somma degli importi dei movimenti collegati; percentuale = risparmiato / `target_amount`.
- Quando raggiunge il target, il backend imposta insieme `goal_achieved = true` e `date_goal_achieved`.

### 5.7 Cancellazione dell'account
`DELETE FROM users WHERE id = ...` cancella a cascata conto, categorie, movimenti, ricorrenze, obiettivi e contributi. Una sola istruzione, nessun dato orfano: è la base del diritto alla cancellazione (GDPR).
(L'ordine interno non crea problemi: la cancellazione a cascata dell'utente rimuove tutte le righe prima che il vincolo `NO ACTION` tra categorie e movimenti possa bloccarla.)

### 5.8 Sospensione dell'account (da parte dell'utente)
Sospendere non è cancellare: è un "mettimi in pausa".
- L'utente sospende il proprio account dalle impostazioni: `UPDATE users SET suspended_at = now() WHERE id = :user_id`.
- Finché è sospeso l'account non è attivo, ma **tutti i dati restano** (conto, categorie, movimenti).
- Per riattivarlo l'utente fa login e conferma la riattivazione: `suspended_at = NULL`.
- Per l'admin è un dato statistico, insieme a numero di utenti e registrazioni:
```sql
SELECT COUNT(*) FILTER (WHERE suspended_at IS NULL)     AS attivi,
       COUNT(*) FILTER (WHERE suspended_at IS NOT NULL) AS sospesi
FROM users
WHERE role = 'subscriber';
```
La query restituisce solo conteggi: l'admin non legge i movimenti di nessuno.

### 5.9 Importazione CSV
Il backend valida le righe, e inserisce tutti i movimenti validi in **una sola transazione** di database (tutto o niente). Se anche una sola riga viola un vincolo, la transazione viene annullata (`ROLLBACK`) e nulla entra.

---

## 6. Transazioni di database (ACID)
Una **transazione di database** raggruppa più operazioni in un blocco atomico: o vanno a buon fine tutte (`COMMIT`) o nessuna (`ROLLBACK`). Si usa in registrazione, import e cancellazione account. Non va confusa con la tabella `transactions` (i movimenti finanziari): stesso nome, concetto diverso.

---

## 7. Cosa NON è nel database (di proposito)
- **Il saldo** e **l'importo risparmiato**: si calcolano, così non possono andare fuori sincrono.
- **Il file CSV caricato**: non viene salvato.
- **Il visitatore**: non è un ruolo.
- **Le password in chiaro**: mai.

---

## 8. Come lavorare con lo schema
- Lo script `gestione_finanze_corretto.sql` è **rieseguibile** (`IF NOT EXISTS`, `DROP CONSTRAINT IF EXISTS` prima di ogni `ADD`): puoi lanciarlo più volte senza errori.
- Per le modifiche future usa **Alembic** (migrazioni versionate), non modifiche a mano.
- Testa i vincoli: scrivi con pytest dei test che provano a inserire dati sbagliati (movimento con categoria di un altro utente, importo col segno sbagliato, ricorrenza duplicata) e verificano che il database li rifiuti.
- Per vedere come Postgres usa gli indici: `EXPLAIN ANALYZE <query>`.
