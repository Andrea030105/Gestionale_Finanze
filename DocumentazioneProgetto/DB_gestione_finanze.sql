-- =====================================================================
-- Gestione_Finanze – schema corretto
-- Richiede PostgreSQL 15 o superiore (ON DELETE SET NULL (colonne)).
--
-- Legenda dei commenti, per confrontarlo con il file originale:
--   [ERRORE]  correzione di un errore dello schema originale
--   [CHECK]   vincolo CHECK aggiunto
--   [NUOVO]   colonna, indice o chiave aggiunti
--   [MODIFICA] altro cambiamento
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS Gestione_Finanze;
SET search_path TO Gestione_Finanze, public;

-- ---------------------------------------------------------------------
-- TABELLE
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS categories
(
  id          int         NOT NULL GENERATED ALWAYS AS IDENTITY,
  users_id    int         NOT NULL,
  name        text        NOT NULL,
  archived_at timestamptz,
  badge_color text       ,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN categories.name IS 'unico per utente, senza distinguere maiuscole (vedi UQ_categories_users_id_name)';  -- [MODIFICA] il commento diceva solo "composite unique constraint"

COMMENT ON COLUMN categories.archived_at IS 'Vale NULL se la categoria è attiva e ha la data se è archiviata';

COMMENT ON COLUMN categories.badge_color IS 'nome di un colore della palette (vedi ck_categories_badge_color)';

CREATE TABLE IF NOT EXISTS current_accounts
(
  id              int           NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE: la chiave primaria è già unica
  users_id        int           NOT NULL,                               -- [MODIFICA] UNIQUE spostato in UQ_current_accounts_users_id (nominato, facile da togliere)
  name            text          NOT NULL,
  account_type    text          NOT NULL DEFAULT 'checking',            -- [NUOVO] tipologia del conto
  opening_balance decimal(12,2) NOT NULL DEFAULT 0,
  iban            varchar(27)  ,                                        -- [MODIFICA] varchar invece di char: con char(27) i valori più corti venivano riempiti di spazi
  bic             varchar(11)  ,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN current_accounts.account_type IS 'checking | card | cash | savings';

COMMENT ON COLUMN current_accounts.iban IS 'IBAN italiano, 27 caratteri';

COMMENT ON COLUMN current_accounts.bic IS '8 o 11 caratteri';

CREATE TABLE IF NOT EXISTS goal_contributions
(
  id               int NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE ridondante
  users_id         int NOT NULL,                               -- [NUOVO] serve per le chiavi composte (stesso utente per obiettivo e transazione)
  transactions_id  int NOT NULL UNIQUE,
  savings_goals_id int NOT NULL,
  PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS recurring_transactions
(
  id            int           NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE ridondante
  users_id      int           NOT NULL,                               -- [NUOVO] proprietario (per le chiavi composte)
  accounts_id   int           NOT NULL,
  categories_id int           NOT NULL,
  name          text          NOT NULL,
  amount        decimal(12,2) NOT NULL,
  frequency     text          NOT NULL,
  add_date      date          NOT NULL,
  end_date      date         ,                                        -- [MODIFICA] rinominato da due_date: è la fine dell'abbonamento, non una scadenza
  PRIMARY KEY (id)
);

COMMENT ON COLUMN recurring_transactions.frequency IS 'weekly | monthly | yearly';  -- [MODIFICA] il commento originale era "tupla con mesile settimanle o annuale"

COMMENT ON COLUMN recurring_transactions.add_date IS 'data della prima occorrenza: le successive si deducono da qui e dalla frequenza';

COMMENT ON COLUMN recurring_transactions.end_date IS 'data di fine abbonamento (opzionale)';

CREATE TABLE IF NOT EXISTS savings_goals
(
  id                 int           NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE ridondante
  users_id           int           NOT NULL,
  name               text          NOT NULL,
  description        text         ,
  target_amount      decimal(12,2) NOT NULL,                               -- [ERRORE] tolto DEFAULT 1: un importo obiettivo va sempre indicato
  goal_deadline      date         ,
  created_at         timestamptz   NOT NULL DEFAULT now(),
  goal_achieved      bool          NOT NULL DEFAULT false,
  date_goal_achieved date         ,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN savings_goals.target_amount IS '> 0';

CREATE TABLE IF NOT EXISTS transactions
(
  id                        int           NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE ridondante
  current_accounts_id       int           NOT NULL,
  categories_id             int           NOT NULL,
  recurring_transactions_id int          ,
  occurrence_date           date         ,                                        -- [NUOVO] data dell'occorrenza della ricorrenza da cui nasce (per non generarla due volte)
  users_id                  int           NOT NULL,
  type                      text          NOT NULL,
  name                      text          NOT NULL,
  description               text         ,
  amount                    decimal(12,2) NOT NULL,
  date                      date          NOT NULL,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN transactions.type IS 'inflows o outflows';

COMMENT ON COLUMN transactions.amount IS 'positivo per inflows, negativo per outflows, mai 0';

COMMENT ON COLUMN transactions.date IS 'con possibilità di date vecchie';

COMMENT ON COLUMN transactions.occurrence_date IS 'valorizzata solo per i movimenti generati da una ricorrenza';

CREATE TABLE IF NOT EXISTS users
(
  id            int         NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE ridondante
  name          text        NOT NULL,
  surname       text        NOT NULL,
  date_of_birth date        NOT NULL,
  email         text        NOT NULL UNIQUE,
  password_hash text        NOT NULL,
  role          text        NOT NULL DEFAULT 'subscriber',
  created_at    timestamptz NOT NULL DEFAULT now(),
  suspended_at  timestamptz,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN users.date_of_birth IS 'sotto i 14 anni no';

COMMENT ON COLUMN users.role IS 'admin | subscriber';

-- ---------------------------------------------------------------------
-- INDICI UNICI
-- [MODIFICA] spostati prima delle chiavi esterne: le chiavi composte
-- hanno bisogno che l'indice unico esista già.
-- ---------------------------------------------------------------------

-- [MODIFICA] unico per utente e senza distinguere maiuscole ("Cibo" = "cibo")
CREATE UNIQUE INDEX IF NOT EXISTS UQ_categories_users_id_name
  ON categories (users_id ASC, lower(name) ASC);

-- bersagli delle chiavi composte (id, users_id)
-- [MODIFICA] colonne in ordine (id, users_id) come nelle chiavi che le usano
CREATE UNIQUE INDEX IF NOT EXISTS UQ_categories_id_users_id
  ON categories (id ASC, users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_current_accounts_id_users_id
  ON current_accounts (id ASC, users_id ASC);

-- [NUOVO] un solo conto per utente (MVP). Per più conti: togliere questo indice
-- e usare invece UNIQUE (users_id, name).
CREATE UNIQUE INDEX IF NOT EXISTS UQ_current_accounts_users_id
  ON current_accounts (users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_transactions_id_users_id
  ON transactions (id ASC, users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_recurring_transactions_id_users_id
  ON recurring_transactions (id ASC, users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_savings_goals_id_users_id
  ON savings_goals (id ASC, users_id ASC);

-- [NUOVO] una ricorrenza non può generare due volte la stessa occorrenza
CREATE UNIQUE INDEX IF NOT EXISTS UQ_transactions_recurring_occurrence
  ON transactions (recurring_transactions_id ASC, occurrence_date ASC)
  WHERE recurring_transactions_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- CHIAVI ESTERNE
-- ---------------------------------------------------------------------

ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS FK_users_TO_current_accounts;
ALTER TABLE current_accounts
  ADD CONSTRAINT FK_users_TO_current_accounts
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

-- [MODIFICA] composta (conto + utente): una transazione non può usare il conto di un altro utente
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS FK_current_accounts_TO_transactions;
ALTER TABLE transactions
  ADD CONSTRAINT FK_current_accounts_TO_transactions
    FOREIGN KEY (current_accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE CASCADE;

ALTER TABLE categories DROP CONSTRAINT IF EXISTS FK_users_TO_categories;
ALTER TABLE categories
  ADD CONSTRAINT FK_users_TO_categories
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

-- [ERRORE] l'originale collegava transactions.users_id a categories.id (colonna sbagliata)
-- [MODIFICA] ora composta (categoria + utente)
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS FK_categories_TO_transactions;
ALTER TABLE transactions
  ADD CONSTRAINT FK_categories_TO_transactions
    FOREIGN KEY (categories_id, users_id)
    REFERENCES categories (id, users_id)
    ON DELETE NO ACTION;

-- [MODIFICA] composta (conto + utente)
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS FK_current_accounts_TO_recurring_transactions;
ALTER TABLE recurring_transactions
  ADD CONSTRAINT FK_current_accounts_TO_recurring_transactions
    FOREIGN KEY (accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE CASCADE;

-- [MODIFICA] composta (categoria + utente)
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS FK_categories_TO_recurring_transactions;
ALTER TABLE recurring_transactions
  ADD CONSTRAINT FK_categories_TO_recurring_transactions
    FOREIGN KEY (categories_id, users_id)
    REFERENCES categories (id, users_id)
    ON DELETE NO ACTION;

-- [MODIFICA] composta (ricorrenza + utente); alla cancellazione della ricorrenza
-- si azzera solo recurring_transactions_id, non users_id (serve PostgreSQL 15+)
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS FK_recurring_transactions_TO_transactions;
ALTER TABLE transactions
  ADD CONSTRAINT FK_recurring_transactions_TO_transactions
    FOREIGN KEY (recurring_transactions_id, users_id)
    REFERENCES recurring_transactions (id, users_id)
    ON DELETE SET NULL (recurring_transactions_id);

ALTER TABLE transactions DROP CONSTRAINT IF EXISTS FK_users_TO_transactions;
ALTER TABLE transactions
  ADD CONSTRAINT FK_users_TO_transactions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

-- [NUOVO] proprietario della ricorrenza
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS FK_users_TO_recurring_transactions;
ALTER TABLE recurring_transactions
  ADD CONSTRAINT FK_users_TO_recurring_transactions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS FK_users_TO_savings_goals;
ALTER TABLE savings_goals
  ADD CONSTRAINT FK_users_TO_savings_goals
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

-- [NUOVO] proprietario del contributo
ALTER TABLE goal_contributions DROP CONSTRAINT IF EXISTS FK_users_TO_goal_contributions;
ALTER TABLE goal_contributions
  ADD CONSTRAINT FK_users_TO_goal_contributions
    FOREIGN KEY (users_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

-- [MODIFICA] composta (transazione + utente)
ALTER TABLE goal_contributions DROP CONSTRAINT IF EXISTS FK_transactions_TO_goal_contributions;
ALTER TABLE goal_contributions
  ADD CONSTRAINT FK_transactions_TO_goal_contributions
    FOREIGN KEY (transactions_id, users_id)
    REFERENCES transactions (id, users_id)
    ON DELETE CASCADE;

-- [MODIFICA] composta (obiettivo + utente)
ALTER TABLE goal_contributions DROP CONSTRAINT IF EXISTS FK_savings_goals_TO_goal_contributions;
ALTER TABLE goal_contributions
  ADD CONSTRAINT FK_savings_goals_TO_goal_contributions
    FOREIGN KEY (savings_goals_id, users_id)
    REFERENCES savings_goals (id, users_id)
    ON DELETE CASCADE;

-- ---------------------------------------------------------------------
-- CHECK  [CHECK]
-- ---------------------------------------------------------------------

-- users
ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_name_not_blank;
ALTER TABLE users ADD CONSTRAINT ck_users_name_not_blank
  CHECK (length(trim(name)) > 0 AND length(trim(surname)) > 0);

ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_email_format;
ALTER TABLE users ADD CONSTRAINT ck_users_email_format
  CHECK (email = lower(email) AND email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$');

-- password_hash: gli hash di pwdlib (argon2, bcrypt) iniziano con '$': evita di salvare una password in chiaro per errore
ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_password_hash_format;
ALTER TABLE users ADD CONSTRAINT ck_users_password_hash_format
  CHECK (password_hash LIKE '$%');

ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_role;
ALTER TABLE users ADD CONSTRAINT ck_users_role
  CHECK (role IN ('admin', 'subscriber'));

-- sotto i 14 anni no (la condizione resta vera col passare del tempo; va comunque controllata anche nel backend)
ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_min_age;
ALTER TABLE users ADD CONSTRAINT ck_users_min_age
  CHECK (date_of_birth >= DATE '1900-01-01'
         AND date_of_birth <= current_date - INTERVAL '14 years');

-- current_accounts
ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS ck_current_accounts_name_not_blank;
ALTER TABLE current_accounts ADD CONSTRAINT ck_current_accounts_name_not_blank
  CHECK (length(trim(name)) > 0);

ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS ck_current_accounts_account_type;
ALTER TABLE current_accounts ADD CONSTRAINT ck_current_accounts_account_type
  CHECK (account_type IN ('checking', 'card', 'cash', 'savings'));

ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS ck_current_accounts_iban;
ALTER TABLE current_accounts ADD CONSTRAINT ck_current_accounts_iban
  CHECK (iban IS NULL OR iban ~ '^IT[0-9]{2}[A-Z][0-9]{10}[A-Z0-9]{12}$');

ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS ck_current_accounts_bic;
ALTER TABLE current_accounts ADD CONSTRAINT ck_current_accounts_bic
  CHECK (bic IS NULL OR bic ~ '^[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?$');

-- categories
ALTER TABLE categories DROP CONSTRAINT IF EXISTS ck_categories_name_not_blank;
ALTER TABLE categories ADD CONSTRAINT ck_categories_name_not_blank
  CHECK (length(trim(name)) > 0);

-- palette di 16 colori: ESEMPIO, sostituire con i nomi della palette scelta nel front
ALTER TABLE categories DROP CONSTRAINT IF EXISTS ck_categories_badge_color;
ALTER TABLE categories ADD CONSTRAINT ck_categories_badge_color
  CHECK (badge_color IN ('red', 'orange', 'amber', 'yellow', 'lime', 'green', 'emerald', 'teal',
                         'cyan', 'sky', 'blue', 'indigo', 'violet', 'purple', 'pink', 'rose'));

-- transactions
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS ck_transactions_name_not_blank;
ALTER TABLE transactions ADD CONSTRAINT ck_transactions_name_not_blank
  CHECK (length(trim(name)) > 0);

ALTER TABLE transactions DROP CONSTRAINT IF EXISTS ck_transactions_type;
ALTER TABLE transactions ADD CONSTRAINT ck_transactions_type
  CHECK (type IN ('inflows', 'outflows'));

-- tipo coerente con il segno (dal tuo memo); implica anche amount <> 0
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS ck_transactions_type_amount;
ALTER TABLE transactions ADD CONSTRAINT ck_transactions_type_amount
  CHECK (
    (type = 'inflows'  AND amount > 0)
    OR
    (type = 'outflows' AND amount < 0)
  );

ALTER TABLE transactions DROP CONSTRAINT IF EXISTS ck_transactions_date_range;
ALTER TABLE transactions ADD CONSTRAINT ck_transactions_date_range
  CHECK (date BETWEEN DATE '1900-01-01' AND DATE '2100-12-31');

-- se il movimento nasce da una ricorrenza deve avere la data dell'occorrenza
-- (non il contrario: dopo la cancellazione della ricorrenza il collegamento si azzera)
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS ck_transactions_recurring_occurrence;
ALTER TABLE transactions ADD CONSTRAINT ck_transactions_recurring_occurrence
  CHECK (recurring_transactions_id IS NULL OR occurrence_date IS NOT NULL);

-- recurring_transactions
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS ck_recurring_transactions_name_not_blank;
ALTER TABLE recurring_transactions ADD CONSTRAINT ck_recurring_transactions_name_not_blank
  CHECK (length(trim(name)) > 0);

ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS ck_recurring_transactions_amount;
ALTER TABLE recurring_transactions ADD CONSTRAINT ck_recurring_transactions_amount
  CHECK (amount <> 0);

ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS ck_recurring_transactions_frequency;
ALTER TABLE recurring_transactions ADD CONSTRAINT ck_recurring_transactions_frequency
  CHECK (frequency IN ('weekly', 'monthly', 'yearly'));

ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS ck_recurring_transactions_dates;
ALTER TABLE recurring_transactions ADD CONSTRAINT ck_recurring_transactions_dates
  CHECK (end_date IS NULL OR end_date >= add_date);

-- savings_goals
ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS ck_savings_goals_name_not_blank;
ALTER TABLE savings_goals ADD CONSTRAINT ck_savings_goals_name_not_blank
  CHECK (length(trim(name)) > 0);

ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS ck_savings_goals_target_amount;
ALTER TABLE savings_goals ADD CONSTRAINT ck_savings_goals_target_amount
  CHECK (target_amount > 0);

-- il flag e la data devono dire la stessa cosa
ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS ck_savings_goals_achieved;
ALTER TABLE savings_goals ADD CONSTRAINT ck_savings_goals_achieved
  CHECK (goal_achieved = (date_goal_achieved IS NOT NULL));

-- ---------------------------------------------------------------------
-- INDICI PER LE QUERY E LE CASCATE  [NUOVO]
-- (PostgreSQL non crea da solo un indice sulle colonne che referenziano)
-- ---------------------------------------------------------------------

-- [MODIFICA] corretto il refuso "transiction"
CREATE INDEX IF NOT EXISTS idx_transactions_users_id_date
  ON transactions (users_id ASC, date ASC);

CREATE INDEX IF NOT EXISTS idx_transactions_current_accounts_id_users_id
  ON transactions (current_accounts_id ASC, users_id ASC);

CREATE INDEX IF NOT EXISTS idx_transactions_categories_id_users_id
  ON transactions (categories_id ASC, users_id ASC);

CREATE INDEX IF NOT EXISTS idx_recurring_transactions_accounts_id_users_id
  ON recurring_transactions (accounts_id ASC, users_id ASC);

CREATE INDEX IF NOT EXISTS idx_recurring_transactions_categories_id_users_id
  ON recurring_transactions (categories_id ASC, users_id ASC);

CREATE INDEX IF NOT EXISTS idx_goal_contributions_savings_goals_id_users_id
  ON goal_contributions (savings_goals_id ASC, users_id ASC);
