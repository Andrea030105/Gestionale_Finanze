-- =====================================================================
-- Gestione_Finanze – schema corretto
-- Richiede PostgreSQL 15 o superiore (ON DELETE SET NULL (colonne)).
--
-- Legenda dei commenti, per confrontarlo con il file originale:
--   [ERRORE]  correzione di un errore dello schema originale
--   [CHECK]   vincolo CHECK aggiunto
--   [NUOVO]   colonna, indice o chiave aggiunti
--   [MODIFICA] altro cambiamento
--   [REVISIONE] modifica fatta dopo la revisione del 28/11
--
-- Per l'MVP il database si crea SEMPRE da zero con questo script:
--   DROP SCHEMA IF EXISTS gestione_finanze CASCADE;   -- solo per ripartire da zero
--   ALTER DATABASE nome_db SET timezone = 'Europe/Rome';  -- current_date in ora italiana
--   psql -d nome_db -f gestione_finanze.sql
-- Le tabelle sono nello schema gestione_finanze (minuscolo), non in public:
-- il backend deve impostare search_path=gestione_finanze nella connessione.
-- (La sezione "AGGIORNAMENTO" serve solo a chi ha un database della versione
-- precedente; su un database vuoto non cambia nulla.)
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
  badge_color text        NOT NULL DEFAULT 'blue',   -- [REVISIONE] ogni categoria ha sempre un colore
  is_default  bool        NOT NULL DEFAULT false,    -- [REVISIONE] true solo per la categoria predefinita ("Altro")
  PRIMARY KEY (id)
);

COMMENT ON COLUMN categories.name IS 'unico per utente, senza distinguere maiuscole (vedi UQ_categories_users_id_name)';  -- [MODIFICA] il commento diceva solo "composite unique constraint"

COMMENT ON COLUMN categories.archived_at IS 'Vale NULL se la categoria è attiva e ha la data se è archiviata';

COMMENT ON COLUMN categories.badge_color IS 'nome di un colore della palette (vedi ck_categories_badge_color), default blue';

CREATE TABLE IF NOT EXISTS current_accounts
(
  id              int           NOT NULL GENERATED ALWAYS AS IDENTITY,  -- [ERRORE] tolto UNIQUE: la chiave primaria è già unica
  users_id        int           NOT NULL,                               -- [MODIFICA] UNIQUE spostato in UQ_current_accounts_users_id (nominato, facile da togliere)
  name            text          NOT NULL,
  account_type    text          NOT NULL DEFAULT 'checking',            -- [NUOVO] tipologia del conto
  opening_balance decimal(12,2) NOT NULL DEFAULT 0,
  opening_date    date          NOT NULL DEFAULT current_date,          -- [REVISIONE] giorno a cui si riferisce il saldo iniziale
  iban            varchar(34)  ,                                        -- [REVISIONE] 34 = lunghezza massima di un IBAN (prima 27, solo italiani)
  bic             varchar(11)  ,
  PRIMARY KEY (id)
);

COMMENT ON COLUMN current_accounts.account_type IS 'checking | card | cash | savings';

COMMENT ON COLUMN current_accounts.opening_balance IS 'saldo all''inizio del giorno opening_date';

COMMENT ON COLUMN current_accounts.iban IS 'IBAN di qualsiasi paese, salvato senza spazi e in maiuscolo; la cifra di controllo (mod 97) la verifica il backend';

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
  generated_until date       ,                                        -- [REVISIONE] ultima data già elaborata dal job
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

COMMENT ON COLUMN savings_goals.date_goal_achieved IS 'evento storico: resta anche se in seguito il risparmiato scende sotto il target';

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
-- AGGIORNAMENTO da una versione precedente dello schema  [REVISIONE]
-- (su un database nuovo queste istruzioni non cambiano nulla)
-- ---------------------------------------------------------------------

ALTER TABLE categories ADD COLUMN IF NOT EXISTS is_default bool NOT NULL DEFAULT false;
UPDATE categories SET badge_color = 'blue' WHERE badge_color IS NULL;
ALTER TABLE categories ALTER COLUMN badge_color SET DEFAULT 'blue';
ALTER TABLE categories ALTER COLUMN badge_color SET NOT NULL;

ALTER TABLE current_accounts ALTER COLUMN iban TYPE varchar(34);
ALTER TABLE current_accounts ADD COLUMN IF NOT EXISTS opening_date date NOT NULL DEFAULT current_date;

ALTER TABLE recurring_transactions ADD COLUMN IF NOT EXISTS generated_until date;

-- commenti delle colonne nuove (qui perché le colonne esistono sicuramente)
COMMENT ON COLUMN categories.is_default IS 'categoria predefinita dell''utente (al massimo una, non archiviabile): riceve i movimenti senza categoria valida';

COMMENT ON COLUMN current_accounts.opening_date IS 'i movimenti da questa data in poi si sommano al saldo iniziale; quelli precedenti servono solo a ricostruire il grafico all''indietro';

COMMENT ON COLUMN recurring_transactions.generated_until IS 'il job genera solo le occorrenze dopo questa data, così un''occorrenza cancellata dall''utente non viene ricreata; NULL = nessuna generata';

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

-- [NUOVO] un solo conto per utente (MVP).
-- [REVISIONE] Per passare a più conti non basta togliere questo indice: servono anche
-- i trasferimenti (nuovo valore di type e CHECK da cambiare) e conti archiviabili
-- invece che cancellabili (vedi FK_current_accounts_TO_transactions).
CREATE UNIQUE INDEX IF NOT EXISTS UQ_current_accounts_users_id
  ON current_accounts (users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_transactions_id_users_id
  ON transactions (id ASC, users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_recurring_transactions_id_users_id
  ON recurring_transactions (id ASC, users_id ASC);

CREATE UNIQUE INDEX IF NOT EXISTS UQ_savings_goals_id_users_id
  ON savings_goals (id ASC, users_id ASC);

-- [REVISIONE] al massimo una categoria predefinita per utente
CREATE UNIQUE INDEX IF NOT EXISTS UQ_categories_users_id_default
  ON categories (users_id ASC)
  WHERE is_default;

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
-- [REVISIONE] NO ACTION invece di CASCADE: un conto con movimenti non si cancella
-- (con più conti si perderebbero dati con un clic). La cancellazione dell'utente
-- funziona lo stesso, perché NO ACTION si controlla a fine istruzione.
ALTER TABLE transactions DROP CONSTRAINT IF EXISTS FK_current_accounts_TO_transactions;
ALTER TABLE transactions
  ADD CONSTRAINT FK_current_accounts_TO_transactions
    FOREIGN KEY (current_accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE NO ACTION;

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
-- [REVISIONE] NO ACTION, come per i movimenti
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS FK_current_accounts_TO_recurring_transactions;
ALTER TABLE recurring_transactions
  ADD CONSTRAINT FK_current_accounts_TO_recurring_transactions
    FOREIGN KEY (accounts_id, users_id)
    REFERENCES current_accounts (id, users_id)
    ON DELETE NO ACTION;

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
  CHECK (iban IS NULL OR iban ~ '^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$');  -- [REVISIONE] qualsiasi paese (prima solo IT)

ALTER TABLE current_accounts DROP CONSTRAINT IF EXISTS ck_current_accounts_opening_date;
ALTER TABLE current_accounts ADD CONSTRAINT ck_current_accounts_opening_date  -- [REVISIONE]
  CHECK (opening_date BETWEEN DATE '1900-01-01' AND DATE '2100-12-31');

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

-- [REVISIONE] la categoria predefinita non si archivia
ALTER TABLE categories DROP CONSTRAINT IF EXISTS ck_categories_default_not_archived;
ALTER TABLE categories ADD CONSTRAINT ck_categories_default_not_archived
  CHECK (NOT (is_default AND archived_at IS NOT NULL));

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

-- [REVISIONE]
ALTER TABLE recurring_transactions DROP CONSTRAINT IF EXISTS ck_recurring_transactions_generated_until;
ALTER TABLE recurring_transactions ADD CONSTRAINT ck_recurring_transactions_generated_until
  CHECK (generated_until IS NULL OR generated_until >= add_date);

-- savings_goals
ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS ck_savings_goals_name_not_blank;
ALTER TABLE savings_goals ADD CONSTRAINT ck_savings_goals_name_not_blank
  CHECK (length(trim(name)) > 0);

ALTER TABLE savings_goals DROP CONSTRAINT IF EXISTS ck_savings_goals_target_amount;
ALTER TABLE savings_goals ADD CONSTRAINT ck_savings_goals_target_amount
  CHECK (target_amount > 0);

-- il flag e la data devono dire la stessa cosa
-- (goal_achieved è un evento storico: non torna false se poi si scollega un movimento)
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

-- [REVISIONE] indici che iniziano con users_id: servono alla cancellazione
-- a cascata dell'utente e alle liste "i miei obiettivi / le mie ricorrenze"
CREATE INDEX IF NOT EXISTS idx_recurring_transactions_users_id
  ON recurring_transactions (users_id ASC);

CREATE INDEX IF NOT EXISTS idx_savings_goals_users_id
  ON savings_goals (users_id ASC);

CREATE INDEX IF NOT EXISTS idx_goal_contributions_users_id
  ON goal_contributions (users_id ASC);

-- ---------------------------------------------------------------------
-- STATISTICHE ANONIME SULLE CANCELLAZIONI  [NUOVO]
-- Quando un utente cancella l'account resta una riga anonima, senza
-- id, email, nome, date esatte o movimenti: serve solo a capire
-- perché e dopo quanto tempo le persone lasciano l'app.
-- La riga la scrive il database stesso (trigger), quindi non si
-- può dimenticare e i conteggi sono letti prima della cascata.
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS account_deletions
(
  id                 int  NOT NULL GENERATED ALWAYS AS IDENTITY,
  deleted_month      date NOT NULL,
  registered_month   date NOT NULL,
  months_active      int  NOT NULL,
  age_range          text NOT NULL,
  transactions_count int  NOT NULL,
  had_recurring      bool NOT NULL,
  had_goals          bool NOT NULL,
  reason             text,
  PRIMARY KEY (id)
);

COMMENT ON TABLE account_deletions IS 'una riga anonima per ogni account cancellato (solo subscriber); nessun collegamento a users';

COMMENT ON COLUMN account_deletions.deleted_month IS 'primo giorno del mese di cancellazione (niente data esatta)';

COMMENT ON COLUMN account_deletions.registered_month IS 'primo giorno del mese di registrazione';

COMMENT ON COLUMN account_deletions.age_range IS 'fascia d''età al momento della cancellazione, non la data di nascita';

COMMENT ON COLUMN account_deletions.reason IS 'motivo scelto da un elenco fisso (facoltativo); niente testo libero, che potrebbe contenere dati personali';

ALTER TABLE account_deletions DROP CONSTRAINT IF EXISTS ck_account_deletions_months;
ALTER TABLE account_deletions ADD CONSTRAINT ck_account_deletions_months
  CHECK (deleted_month = date_trunc('month', deleted_month)::date
         AND registered_month = date_trunc('month', registered_month)::date
         AND registered_month <= deleted_month
         AND months_active >= 0);

ALTER TABLE account_deletions DROP CONSTRAINT IF EXISTS ck_account_deletions_age_range;
ALTER TABLE account_deletions ADD CONSTRAINT ck_account_deletions_age_range
  CHECK (age_range IN ('14-17', '18-24', '25-34', '35-44', '45-54', '55+'));

ALTER TABLE account_deletions DROP CONSTRAINT IF EXISTS ck_account_deletions_transactions_count;
ALTER TABLE account_deletions ADD CONSTRAINT ck_account_deletions_transactions_count
  CHECK (transactions_count >= 0);

ALTER TABLE account_deletions DROP CONSTRAINT IF EXISTS ck_account_deletions_reason;
ALTER TABLE account_deletions ADD CONSTRAINT ck_account_deletions_reason
  CHECK (reason IS NULL OR reason IN ('too_complicated', 'missing_features', 'other_app',
                                      'privacy', 'not_needed', 'other'));

CREATE INDEX IF NOT EXISTS idx_account_deletions_deleted_month
  ON account_deletions (deleted_month ASC);

-- Il motivo lo passa il backend, nella stessa transazione della cancellazione.
-- SET LOCAL non accetta parametri, quindi si usa set_config (true = vale solo
-- fino alla fine della transazione, come SET LOCAL):
--   SELECT set_config('app.deletion_reason', :reason, true);
--   DELETE FROM users WHERE id = :user_id;
-- Se non lo imposta (o passa ''), reason resta NULL.
CREATE OR REPLACE FUNCTION fn_users_log_deletion()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = gestione_finanze, pg_temp
AS $$
DECLARE
  v_age          int;
  v_registered   date;
  v_deleted      date;
BEGIN
  IF OLD.role <> 'subscriber' THEN
    RETURN OLD;                       -- gli admin non vengono contati
  END IF;

  v_age        := date_part('year', age(current_date, OLD.date_of_birth));
  v_registered := date_trunc('month', OLD.created_at AT TIME ZONE 'Europe/Rome')::date;
  v_deleted    := date_trunc('month', now() AT TIME ZONE 'Europe/Rome')::date;

  INSERT INTO account_deletions
    (deleted_month, registered_month, months_active, age_range,
     transactions_count, had_recurring, had_goals, reason)
  VALUES (
    v_deleted,
    v_registered,
    (date_part('year', v_deleted) - date_part('year', v_registered)) * 12
      + (date_part('month', v_deleted) - date_part('month', v_registered)),
    CASE
      WHEN v_age < 18 THEN '14-17'
      WHEN v_age < 25 THEN '18-24'
      WHEN v_age < 35 THEN '25-34'
      WHEN v_age < 45 THEN '35-44'
      WHEN v_age < 55 THEN '45-54'
      ELSE '55+'
    END,
    (SELECT count(*) FROM transactions WHERE users_id = OLD.id),
    EXISTS (SELECT 1 FROM recurring_transactions WHERE users_id = OLD.id),
    EXISTS (SELECT 1 FROM savings_goals WHERE users_id = OLD.id),
    NULLIF(current_setting('app.deletion_reason', true), '')
  );

  RETURN OLD;
END;
$$;

-- BEFORE DELETE: parte prima della cascata, quando i movimenti ci sono ancora
CREATE OR REPLACE TRIGGER trg_users_log_deletion
  BEFORE DELETE ON users
  FOR EACH ROW
  EXECUTE FUNCTION fn_users_log_deletion();
