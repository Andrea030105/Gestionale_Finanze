# Schema del database
Vedi anche [[Il_Database]], [[1_Requisiti_funzionali]], [[2_Specifiche_tecniche]].

Schema di riferimento: `gestione_finanze.sql` (**PostgreSQL 15 o superiore**, schema `gestione_finanze`: nello script è scritto `Gestione_Finanze` senza virgolette, quindi Postgres lo salva in minuscolo). Le tabelle non sono in `public`: il backend deve impostare `search_path=gestione_finanze`. Qui è riportato tabella per tabella; il perché delle scelte è in [[Il_Database]].

## Indice delle tabelle
- [users](#users)
- [current_accounts](#current_accounts)
- [categories](#categories)
- [transactions](#transactions)
- [recurring_transactions](#recurring_transactions) (dopo l'MVP)
- [savings_goals](#savings_goals) (dopo l'MVP)
- [goal_contributions](#goal_contributions) (dopo l'MVP)
- [account_deletions](#account_deletions)

---

## users
Gli utenti dell'app (subscriber e admin).

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `name` | text | NO | | non vuoto |
| `surname` | text | NO | | non vuoto |
| `date_of_birth` | date | NO | | almeno 14 anni |
| `email` | text | NO | | **UNIQUE**, minuscola, formato valido |
| `password_hash` | text | NO | | inizia con `$` (formato hash) |
| `role` | text | NO | `'subscriber'` | `admin` \| `subscriber` |
| `created_at` | timestamptz | NO | `now()` | |
| `suspended_at` | timestamptz | SÌ | | vuoto = attivo; data = sospeso dall'utente |

**CHECK:** `ck_users_name_not_blank`, `ck_users_email_format`, `ck_users_password_hash_format`, `ck_users_role`, `ck_users_min_age`.

## current_accounts
Il conto dell'utente. Il saldo non è salvato: `opening_balance` + movimenti con data ≥ `opening_date`.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `users_id` | int | NO | | FK → `users.id` |
| `name` | text | NO | | non vuoto |
| `account_type` | text | NO | `'checking'` | `checking` \| `card` \| `cash` \| `savings` |
| `opening_balance` | decimal(12,2) | NO | `0` | saldo all'inizio del giorno `opening_date` |
| `opening_date` | date | NO | `current_date` | data a cui si riferisce il saldo iniziale |
| `iban` | varchar(34) | SÌ | | qualsiasi paese, maiuscolo e senza spazi |
| `bic` | varchar(11) | SÌ | | 8 o 11 caratteri |

**Indici unici:** `UQ_current_accounts_id_users_id (id, users_id)` bersaglio delle chiavi composte; `UQ_current_accounts_users_id (users_id)` = **un solo conto per utente** (MVP).
**CHECK:** `ck_current_accounts_name_not_blank`, `ck_current_accounts_account_type`, `ck_current_accounts_opening_date` (1900–2100), `ck_current_accounts_iban` (`^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$`), `ck_current_accounts_bic` (`^[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?$`).

## categories
Le categorie di ogni utente. Si archiviano, non si cancellano.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `users_id` | int | NO | | FK → `users.id` |
| `name` | text | NO | | unico per utente senza distinguere maiuscole |
| `archived_at` | timestamptz | SÌ | | NULL = attiva; data = archiviata |
| `badge_color` | text | NO | `'blue'` | nome di un colore della palette |
| `is_default` | bool | NO | `false` | true solo per la categoria predefinita ("Altro") |

**Indici unici:** `UQ_categories_users_id_name (users_id, lower(name))`; `UQ_categories_id_users_id (id, users_id)` bersaglio delle chiavi composte; `UQ_categories_users_id_default (users_id) WHERE is_default` = al massimo una predefinita per utente.
**CHECK:** `ck_categories_name_not_blank`, `ck_categories_badge_color` (palette di 16 colori, da adattare), `ck_categories_default_not_archived`.

Palette nel CHECK (esempio): `red`, `orange`, `amber`, `yellow`, `lime`, `green`, `emerald`, `teal`, `cyan`, `sky`, `blue`, `indigo`, `violet`, `purple`, `pink`, `rose`.

## transactions
I movimenti: entrate e uscite.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `current_accounts_id` | int | NO | | conto (FK composta con `users_id`) |
| `categories_id` | int | NO | | categoria (FK composta con `users_id`) |
| `recurring_transactions_id` | int | SÌ | | ricorrenza da cui nasce (FK composta con `users_id`) |
| `occurrence_date` | date | SÌ | | obbligatoria se c'è la ricorrenza |
| `users_id` | int | NO | | FK → `users.id` |
| `type` | text | NO | | `inflows` \| `outflows` |
| `name` | text | NO | | non vuoto |
| `description` | text | SÌ | | |
| `amount` | decimal(12,2) | NO | | positivo per inflows, negativo per outflows, mai 0 |
| `date` | date | NO | | 1900–2100, anche date vecchie |

**Indici:** unico `UQ_transactions_id_users_id (id, users_id)`; unico `UQ_transactions_recurring_occurrence (recurring_transactions_id, occurrence_date) WHERE recurring_transactions_id IS NOT NULL`; `idx_transactions_users_id_date (users_id, date)`; `idx_transactions_current_accounts_id_users_id`; `idx_transactions_categories_id_users_id`.
**CHECK:** `ck_transactions_name_not_blank`, `ck_transactions_type`, `ck_transactions_type_amount`, `ck_transactions_date_range`, `ck_transactions_recurring_occurrence`.

## recurring_transactions
Le regole di spese/entrate ricorrenti dichiarate dall'utente (dopo l'MVP).

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `users_id` | int | NO | | FK → `users.id` |
| `accounts_id` | int | NO | | conto (FK composta con `users_id`) |
| `categories_id` | int | NO | | categoria (FK composta con `users_id`) |
| `name` | text | NO | | non vuoto |
| `amount` | decimal(12,2) | NO | | diverso da 0 |
| `frequency` | text | NO | | `weekly` \| `monthly` \| `yearly` |
| `add_date` | date | NO | | data della prima occorrenza |
| `end_date` | date | SÌ | | fine abbonamento, ≥ `add_date` |
| `generated_until` | date | SÌ | | ultima data già elaborata dal job, ≥ `add_date` |

**Indici:** unico `UQ_recurring_transactions_id_users_id (id, users_id)`; `idx_recurring_transactions_users_id`; `idx_recurring_transactions_accounts_id_users_id`; `idx_recurring_transactions_categories_id_users_id`.
**CHECK:** `ck_recurring_transactions_name_not_blank`, `ck_recurring_transactions_amount`, `ck_recurring_transactions_frequency`, `ck_recurring_transactions_dates`, `ck_recurring_transactions_generated_until`.

## savings_goals
Gli obiettivi di risparmio (dopo l'MVP). L'importo risparmiato non è salvato: è la somma dei movimenti collegati.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `users_id` | int | NO | | FK → `users.id` |
| `name` | text | NO | | non vuoto |
| `description` | text | SÌ | | |
| `target_amount` | decimal(12,2) | NO | | > 0, nessun default |
| `goal_deadline` | date | SÌ | | |
| `created_at` | timestamptz | NO | `now()` | |
| `goal_achieved` | bool | NO | `false` | evento storico: non torna false |
| `date_goal_achieved` | date | SÌ | | valorizzata se e solo se `goal_achieved` |

**Indici:** unico `UQ_savings_goals_id_users_id (id, users_id)`; `idx_savings_goals_users_id`.
**CHECK:** `ck_savings_goals_name_not_blank`, `ck_savings_goals_target_amount`, `ck_savings_goals_achieved`.

## goal_contributions
Collega un movimento a un obiettivo (dopo l'MVP). Non ha un importo proprio: conta l'importo del movimento.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `users_id` | int | NO | | FK → `users.id` |
| `transactions_id` | int | NO | | **UNIQUE**: un movimento conta per un solo obiettivo |
| `savings_goals_id` | int | NO | | obiettivo (FK composta con `users_id`) |

**Indici:** `idx_goal_contributions_users_id`; `idx_goal_contributions_savings_goals_id_users_id`.

## account_deletions
Una riga anonima per ogni account `subscriber` cancellato, scritta dal trigger `trg_users_log_deletion` (`BEFORE DELETE ON users`). **Nessuna chiave esterna**, di proposito.

| Colonna | Tipo | Null | Default | Note |
|---|---|---|---|---|
| `id` | int identity | NO | generato | **PK** |
| `deleted_month` | date | NO | | primo giorno del mese di cancellazione |
| `registered_month` | date | NO | | primo giorno del mese di registrazione, ≤ `deleted_month` |
| `months_active` | int | NO | | ≥ 0 |
| `age_range` | text | NO | | `14-17` \| `18-24` \| `25-34` \| `35-44` \| `45-54` \| `55+` |
| `transactions_count` | int | NO | | ≥ 0 |
| `had_recurring` | bool | NO | | |
| `had_goals` | bool | NO | | |
| `reason` | text | SÌ | | `too_complicated` \| `missing_features` \| `other_app` \| `privacy` \| `not_needed` \| `other` |

**Indici:** `idx_account_deletions_deleted_month`.
**CHECK:** `ck_account_deletions_months`, `ck_account_deletions_age_range`, `ck_account_deletions_transactions_count`, `ck_account_deletions_reason`.
**Funzione e trigger:** `fn_users_log_deletion()`, `trg_users_log_deletion`. Il motivo arriva dal backend con `SELECT set_config('app.deletion_reason', :reason, true)` nella stessa transazione del `DELETE` (`SET LOCAL` non accetta parametri).

---

## Relazioni (chiavi esterne)

| Constraint | Da | A | ON DELETE |
|---|---|---|---|
| `FK_users_TO_current_accounts` | `current_accounts.users_id` | `users.id` | CASCADE |
| `FK_users_TO_categories` | `categories.users_id` | `users.id` | CASCADE |
| `FK_users_TO_transactions` | `transactions.users_id` | `users.id` | CASCADE |
| `FK_users_TO_recurring_transactions` | `recurring_transactions.users_id` | `users.id` | CASCADE |
| `FK_users_TO_savings_goals` | `savings_goals.users_id` | `users.id` | CASCADE |
| `FK_users_TO_goal_contributions` | `goal_contributions.users_id` | `users.id` | CASCADE |
| `FK_current_accounts_TO_transactions` | `transactions (current_accounts_id, users_id)` | `current_accounts (id, users_id)` | NO ACTION |
| `FK_categories_TO_transactions` | `transactions (categories_id, users_id)` | `categories (id, users_id)` | NO ACTION |
| `FK_recurring_transactions_TO_transactions` | `transactions (recurring_transactions_id, users_id)` | `recurring_transactions (id, users_id)` | SET NULL (`recurring_transactions_id`) |
| `FK_current_accounts_TO_recurring_transactions` | `recurring_transactions (accounts_id, users_id)` | `current_accounts (id, users_id)` | NO ACTION |
| `FK_categories_TO_recurring_transactions` | `recurring_transactions (categories_id, users_id)` | `categories (id, users_id)` | NO ACTION |
| `FK_transactions_TO_goal_contributions` | `goal_contributions (transactions_id, users_id)` | `transactions (id, users_id)` | CASCADE |
| `FK_savings_goals_TO_goal_contributions` | `goal_contributions (savings_goals_id, users_id)` | `savings_goals (id, users_id)` | CASCADE |

- Le chiavi **composte** `(…_id, users_id)` impediscono che un movimento usi il conto, la categoria o l'obiettivo di un altro utente.
- **NO ACTION** su conti e categorie: non si cancellano se hanno movimenti (si archiviano). Non blocca la cancellazione dell'utente, perché è controllato a fine istruzione.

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

## Note sul file .erd
- Nell'ERD Editor il dialetto va impostato su **PostgreSQL**: l'export in MySQL produce tipi (`timestamptz`, `text` con UNIQUE) e chiavi (`SET NULL` composto) che MySQL non accetta.
- L'editor non sa rappresentare gli **indici su espressioni** (`lower(name)`), gli **indici parziali** (`WHERE is_default`), `SET NULL (colonna)`, i **CHECK** e i **trigger**: nel file `.erd` compaiono in forma semplificata o in un memo. Lo script di riferimento resta `gestione_finanze.sql`.
