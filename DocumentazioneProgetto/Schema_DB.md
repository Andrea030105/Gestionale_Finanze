# Schema del database

Vedi anche [[Il Database]], [[1_Requisiti_funzionali]].

Questo file riporta lo schema incollato (dialetto **MySQL**, formato tipico dell'export SQL dell'ERD Editor), organizzato tabella per tabella. In fondo c'è l'SQL originale, invariato.

## Indice delle tabelle

- [users](#users)
- [current_accounts](#current_accounts)
- [categories](#categories)
- [transactions](#transactions)
- [recurring_transactions](#recurring_transactions)
- [savings_goals](#savings_goals)
- [goal_contributions](#goal_contributions)

---

## users

Gli utenti dell'app (subscriber e admin).

| Colonna         | Tipo        | Null | Default        | Note                                       |
| --------------- | ----------- | ---- | -------------- | ------------------------------------------ |
| `id`            | int         | NO   | auto increment | **PK**                                     |
| `name`          | text        | NO   |                |                                            |
| `surname`       | text        | NO   |                |                                            |
| `date_of_birth` | date        | NO   |                | sotto i 14 anni no                         |
| `email`         | text        | NO   |                | **UNIQUE** (`UQ_users_email`)              |
| `password_hash` | text        | NO   |                |                                            |
| `role`          | text        | NO   | `'subscriber'` | admin \| subscriber                        |
| `created_at`    | timestamptz | NO   | `now()`        |                                            |
| `suspended_at`  | timestamptz | SÌ   |                | vuoto = attivo; data = sospeso dall'utente |

## current_accounts

Il conto dell'utente. Il saldo non è salvato: si calcola come `opening_balance` + somma dei movimenti.

| Colonna           | Tipo          | Null | Default        | Note                                |
| ----------------- | ------------- | ---- | -------------- | ----------------------------------- |
| `id`              | int           | NO   | auto increment | **PK**                              |
| `users_id`        | int           | NO   |                | FK → `users.id`                     |
| `name`            | text          | NO   |                |                                     |
| `account_type`    | text          | NO   | `'checking'`   | checking \| card \| cash \| savings |
| `opening_balance` | decimal(12,2) | NO   | `0`            |                                     |
| `iban`            | varchar(27)   | SÌ   |                | IBAN italiano, 27 caratteri         |
| `bic`             | varchar(11)   | SÌ   |                | 8 o 11 caratteri                    |

Indici unici: `(id, users_id)` come bersaglio delle chiavi composte; `(users_id)` = **un solo conto per utente** (MVP).

## categories

Le categorie di ogni utente. Si archiviano, non si cancellano.

| Colonna       | Tipo        | Null | Default        | Note                                                                      |
| ------------- | ----------- | ---- | -------------- | ------------------------------------------------------------------------- |
| `id`          | int         | NO   | auto increment | **PK**                                                                    |
| `users_id`    | int         | NO   |                | FK → `users.id`                                                           |
| `name`        | text        | NO   |                | unico per utente senza distinguere maiuscole (vedi nota sulle differenze) |
| `archived_at` | timestamptz | SÌ   |                | NULL = attiva; data = archiviata                                          |
| `badge_color` | text        | SÌ   |                | nome di un colore della palette                                           |

Indice unico: `(id, users_id)` come bersaglio delle chiavi composte.

## transactions

I movimenti: entrate e uscite.

| Colonna                     | Tipo          | Null | Default        | Note                                                 |
| --------------------------- | ------------- | ---- | -------------- | ---------------------------------------------------- |
| `id`                        | int           | NO   | auto increment | **PK**                                               |
| `current_accounts_id`       | int           | NO   |                | conto (FK composta con `users_id`)                   |
| `categories_id`             | int           | NO   |                | categoria (FK composta con `users_id`)               |
| `recurring_transactions_id` | int           | SÌ   |                | ricorrenza da cui nasce (FK composta con `users_id`) |
| `occurrence_date`           | date          | SÌ   |                | solo per i movimenti generati da una ricorrenza      |
| `users_id`                  | int           | NO   |                | FK → `users.id`                                      |
| `type`                      | text          | NO   |                | `inflows` o `outflows`                               |
| `name`                      | text          | NO   |                |                                                      |
| `description`               | text          | SÌ   |                |                                                      |
| `amount`                    | decimal(12,2) | NO   |                | positivo per inflows, negativo per outflows, mai 0   |
| `date`                      | date          | NO   |                | con possibilità di date vecchie                      |

Indici: unico `(id, users_id)`; unico `(recurring_transactions_id, occurrence_date)` (una ricorrenza non genera due volte la stessa occorrenza); `(users_id, date)`; `(current_accounts_id, users_id)`; `(categories_id, users_id)`.

## recurring_transactions

Le regole di spese/entrate ricorrenti dichiarate dall'utente.

| Colonna         | Tipo          | Null | Default        | Note                                   |
| --------------- | ------------- | ---- | -------------- | -------------------------------------- |
| `id`            | int           | NO   | auto increment | **PK**                                 |
| `users_id`      | int           | NO   |                | FK → `users.id`                        |
| `accounts_id`   | int           | NO   |                | conto (FK composta con `users_id`)     |
| `categories_id` | int           | NO   |                | categoria (FK composta con `users_id`) |
| `name`          | text          | NO   |                |                                        |
| `amount`        | decimal(12,2) | NO   |                |                                        |
| `frequency`     | text          | NO   |                | weekly \| monthly \| yearly            |
| `add_date`      | date          | NO   |                | data della prima occorrenza            |
| `end_date`      | date          | SÌ   |                | fine abbonamento (opzionale)           |

Indici: unico `(id, users_id)`; `(accounts_id, users_id)`; `(categories_id, users_id)`.

## savings_goals

Gli obiettivi di risparmio. L'importo risparmiato non è salvato: è la somma dei movimenti collegati.

| Colonna              | Tipo          | Null | Default        | Note            |
| -------------------- | ------------- | ---- | -------------- | --------------- |
| `id`                 | int           | NO   | auto increment | **PK**          |
| `users_id`           | int           | NO   |                | FK → `users.id` |
| `name`               | text          | NO   |                |                 |
| `description`        | text          | SÌ   |                |                 |
| `target_amount`      | decimal(12,2) | NO   |                | deve essere > 0 |
| `goal_deadline`      | date          | SÌ   |                |                 |
| `created_at`         | timestamptz   | NO   | `now()`        |                 |
| `goal_achieved`      | bool          | NO   | `false`        |                 |
| `date_goal_achieved` | date          | SÌ   |                |                 |

Indice unico: `(id, users_id)`.

## goal_contributions

Collega un movimento a un obiettivo. Non ha un importo proprio: conta l'importo del movimento.

| Colonna            | Tipo | Null | Default        | Note                                                 |
| ------------------ | ---- | ---- | -------------- | ---------------------------------------------------- |
| `id`               | int  | NO   | auto increment | **PK**                                               |
| `users_id`         | int  | NO   |                | FK → `users.id`                                      |
| `transactions_id`  | int  | NO   |                | **UNIQUE**: un movimento conta per un solo obiettivo |
| `savings_goals_id` | int  | NO   |                | obiettivo (FK composta con `users_id`)               |

Indice: `(savings_goals_id, users_id)`.

---

## Relazioni (chiavi esterne)

| Constraint                                      | Da                                                   | A                                       | ON DELETE |
| ----------------------------------------------- | ---------------------------------------------------- | --------------------------------------- | --------- |
| `FK_users_TO_current_accounts`                  | `current_accounts.users_id`                          | `users.id`                              | CASCADE   |
| `FK_users_TO_categories`                        | `categories.users_id`                                | `users.id`                              | CASCADE   |
| `FK_users_TO_transactions`                      | `transactions.users_id`                              | `users.id`                              | CASCADE   |
| `FK_users_TO_recurring_transactions`            | `recurring_transactions.users_id`                    | `users.id`                              | CASCADE   |
| `FK_users_TO_savings_goals`                     | `savings_goals.users_id`                             | `users.id`                              | CASCADE   |
| `FK_users_TO_goal_contributions`                | `goal_contributions.users_id`                        | `users.id`                              | CASCADE   |
| `FK_current_accounts_TO_transactions`           | `transactions (current_accounts_id, users_id)`       | `current_accounts (id, users_id)`       | CASCADE   |
| `FK_categories_TO_transactions`                 | `transactions (categories_id, users_id)`             | `categories (id, users_id)`             | NO ACTION |
| `FK_recurring_transactions_TO_transactions`     | `transactions (recurring_transactions_id, users_id)` | `recurring_transactions (id, users_id)` | SET NULL  |
| `FK_current_accounts_TO_recurring_transactions` | `recurring_transactions (accounts_id, users_id)`     | `current_accounts (id, users_id)`       | CASCADE   |
| `FK_categories_TO_recurring_transactions`       | `recurring_transactions (categories_id, users_id)`   | `categories (id, users_id)`             | NO ACTION |
| `FK_transactions_TO_goal_contributions`         | `goal_contributions (transactions_id, users_id)`     | `transactions (id, users_id)`           | CASCADE   |
| `FK_savings_goals_TO_goal_contributions`        | `goal_contributions (savings_goals_id, users_id)`    | `savings_goals (id, users_id)`          | CASCADE   |

Le chiavi **composte** `(…_id, users_id)` impediscono che un movimento usi il conto, la categoria o l'obiettivo di un altro utente.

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
    current_accounts ||--o{ recurring_transactions : su
    categories ||--o{ recurring_transactions : classifica
    savings_goals ||--o{ goal_contributions : riceve
    transactions ||--o| goal_contributions : collegata
```

---

## Differenze da conoscere rispetto allo schema PostgreSQL

Lo schema incollato è in dialetto MySQL ed è **meno completo** di `gestione_finanze_corretto.sql`:

- **Mancano tutti i CHECK** (tipo/segno dell'importo, formato IBAN e BIC, età minima, palette colori, ecc.). I commenti ne nominano alcuni (`ck_categories_badge_color`) che qui non esistono.
- **Manca l'unicità del nome categoria per utente** (`UQ_categories_users_id_name`), anche se il commento della colonna la cita. Senza di essa lo stesso utente può creare due volte "Cibo".
- **Il tipo `timestamptz` non esiste in MySQL** (lì si usa `timestamp` o `datetime`). In PostgreSQL va bene.
- **`email` è `text` con un indice UNIQUE:** MySQL lo rifiuta senza una lunghezza (serve ad esempio `varchar(255)`). PostgreSQL lo accetta.
- **`ON DELETE SET NULL` sulla chiave composta delle ricorrenze** proverebbe ad azzerare anche `users_id` (che è NOT NULL). In PostgreSQL 15+ si scrive `ON DELETE SET NULL (recurring_transactions_id)`, come nel file `.sql`.

Se il database è PostgreSQL (come da specifiche), il file di riferimento resta `gestione_finanze_corretto.sql`.

---

## SQL originale

```sql
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;

CREATE TABLE IF NOT EXISTS categories
(
  id          int         NOT NULL AUTO_INCREMENT,
  users_id    int         NOT NULL,
  name        text        NOT NULL COMMENT 'unico per utente, senza distinguere maiuscole (vedi UQ_categories_users_id_name)',
  archived_at timestamptz NULL     COMMENT 'Vale NULL se la categoria è attiva e ha la data se è archiviata',
  badge_color text        NULL     COMMENT 'nome di un colore della palette (vedi ck_categories_badge_color)',
  PRIMARY KEY (id),
  UNIQUE INDEX UQ_categories_id_users_id (id ASC, users_id ASC),
  CONSTRAINT FK_users_TO_categories
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS current_accounts
(
  id              int           NOT NULL AUTO_INCREMENT,
  users_id        int           NOT NULL,
  name            text          NOT NULL,
  account_type    text          NOT NULL DEFAULT ('checking') COMMENT 'checking | card | cash | savings',
  opening_balance decimal(12,2) NOT NULL DEFAULT 0,
  iban            varchar(27)   NULL     COMMENT 'IBAN italiano, 27 caratteri',
  bic             varchar(11)   NULL     COMMENT '8 o 11 caratteri',
  PRIMARY KEY (id),
  UNIQUE INDEX UQ_current_accounts_id_users_id (id ASC, users_id ASC),
  UNIQUE INDEX UQ_current_accounts_users_id (users_id ASC),
  CONSTRAINT FK_users_TO_current_accounts
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS goal_contributions
(
  id               int NOT NULL AUTO_INCREMENT,
  users_id         int NOT NULL,
  transactions_id  int NOT NULL,
  savings_goals_id int NOT NULL,
  PRIMARY KEY (id),
  CONSTRAINT UQ_goal_contributions_transactions_id UNIQUE (transactions_id),
  INDEX idx_goal_contributions_savings_goals_id_users_id (savings_goals_id ASC, users_id ASC),
  CONSTRAINT FK_users_TO_goal_contributions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE,
  CONSTRAINT FK_transactions_TO_goal_contributions
    FOREIGN KEY (transactions_id, users_id)
    REFERENCES transactions (id, users_id)
    ON DELETE CASCADE,
  CONSTRAINT FK_savings_goals_TO_goal_contributions
    FOREIGN KEY (savings_goals_id, users_id)
    REFERENCES savings_goals (id, users_id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recurring_transactions
(
  id            int           NOT NULL AUTO_INCREMENT,
  users_id      int           NOT NULL,
  accounts_id   int           NOT NULL,
  categories_id int           NOT NULL,
  name          text          NOT NULL,
  amount        decimal(12,2) NOT NULL,
  frequency     text          NOT NULL COMMENT 'weekly | monthly | yearly',
  add_date      date          NOT NULL COMMENT 'data della prima occorrenza: le successive si deducono da qui e dalla frequenza',
  end_date      date          NULL     COMMENT 'data di fine abbonamento (opzionale)',
  PRIMARY KEY (id),
  UNIQUE INDEX UQ_recurring_transactions_id_users_id (id ASC, users_id ASC),
  INDEX idx_recurring_transactions_accounts_id_users_id (accounts_id ASC, users_id ASC),
  INDEX idx_recurring_transactions_categories_id_users_id (categories_id ASC, users_id ASC),
  CONSTRAINT FK_current_accounts_TO_recurring_transactions
    FOREIGN KEY (accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE CASCADE,
  CONSTRAINT FK_categories_TO_recurring_transactions
    FOREIGN KEY (categories_id, users_id)
    REFERENCES categories (id, users_id)
    ON DELETE NO ACTION,
  CONSTRAINT FK_users_TO_recurring_transactions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS savings_goals
(
  id                 int           NOT NULL AUTO_INCREMENT,
  users_id           int           NOT NULL,
  name               text          NOT NULL,
  description        text          NULL    ,
  target_amount      decimal(12,2) NOT NULL COMMENT '> 0',
  goal_deadline      date          NULL    ,
  created_at         timestamptz   NOT NULL DEFAULT (now()),
  goal_achieved      bool          NOT NULL DEFAULT false,
  date_goal_achieved date          NULL    ,
  PRIMARY KEY (id),
  UNIQUE INDEX UQ_savings_goals_id_users_id (id ASC, users_id ASC),
  CONSTRAINT FK_users_TO_savings_goals
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS transactions
(
  id                        int           NOT NULL AUTO_INCREMENT,
  current_accounts_id       int           NOT NULL,
  categories_id             int           NOT NULL,
  recurring_transactions_id int           NULL    ,
  occurrence_date           date          NULL     COMMENT 'valorizzata solo per i movimenti generati da una ricorrenza',
  users_id                  int           NOT NULL,
  type                      text          NOT NULL COMMENT 'inflows o outflows',
  name                      text          NOT NULL,
  description               text          NULL    ,
  amount                    decimal(12,2) NOT NULL COMMENT 'positivo per inflows, negativo per outflows, mai 0',
  date                      date          NOT NULL COMMENT 'con possibilità di date vecchie',
  PRIMARY KEY (id),
  UNIQUE INDEX UQ_transactions_id_users_id (id ASC, users_id ASC),
  UNIQUE INDEX UQ_transactions_recurring_occurrence (recurring_transactions_id ASC, occurrence_date ASC),
  INDEX idx_transactions_users_id_date (users_id ASC, date ASC),
  INDEX idx_transactions_current_accounts_id_users_id (current_accounts_id ASC, users_id ASC),
  INDEX idx_transactions_categories_id_users_id (categories_id ASC, users_id ASC),
  CONSTRAINT FK_current_accounts_TO_transactions
    FOREIGN KEY (current_accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE CASCADE,
  CONSTRAINT FK_categories_TO_transactions
    FOREIGN KEY (categories_id, users_id)
    REFERENCES categories (id, users_id)
    ON DELETE NO ACTION,
  CONSTRAINT FK_recurring_transactions_TO_transactions
    FOREIGN KEY (recurring_transactions_id, users_id)
    REFERENCES recurring_transactions (id, users_id)
    ON DELETE SET NULL,
  CONSTRAINT FK_users_TO_transactions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users
(
  id            int         NOT NULL AUTO_INCREMENT,
  name          text        NOT NULL,
  surname       text        NOT NULL,
  date_of_birth date        NOT NULL COMMENT 'sotto i 14 anni no',
  email         text        NOT NULL,
  password_hash text        NOT NULL,
  role          text        NOT NULL DEFAULT ('subscriber') COMMENT 'admin | subscriber',
  created_at    timestamptz NOT NULL DEFAULT (now()),
  suspended_at  timestamptz NULL    ,
  PRIMARY KEY (id),
  CONSTRAINT UQ_users_email UNIQUE (email)
);

SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
```
