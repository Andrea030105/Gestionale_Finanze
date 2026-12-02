SET search_path = gestione_finanze;

BEGIN;

INSERT INTO users (name, surname, date_of_birth, email, password_hash)
VALUES ('Mario', 'Rossi', DATE '1990-05-20', 'demo@example.it', '$argon2id$v=19$m=65536,t=3,p=4$wu5ic6MKzOeFZTbHZCMtEA$yzSrW866V8nKefS7OVAt3lKAzdJEFuooNg+SEl6zv44');

INSERT INTO current_accounts (users_id, name, opening_balance, opening_date)
SELECT id, 'Conto principale', 1500.00, DATE '2026-07-01'
FROM users
WHERE email = 'demo@example.it';

INSERT INTO categories (users_id, name, badge_color, is_default)
SELECT u.id, c.name, c.badge_color, c.is_default
FROM users u
CROSS JOIN (VALUES
  ('Stipendio', 'green', false),
  ('Spesa', 'orange', false),
  ('Casa', 'blue', false),
  ('Bollette', 'yellow', false),
  ('Trasporti', 'indigo', false),
  ('Salute', 'red', false),
  ('Tempo libero', 'violet', false),
  ('Altro', 'teal', true)
) AS c (name, badge_color, is_default)
WHERE u.email = 'demo@example.it';

INSERT INTO transactions (users_id, current_accounts_id, categories_id, type, name, amount, date)
SELECT u.id,
       a.id,
       c.id,
       CASE WHEN m.amount > 0 THEN 'inflows' ELSE 'outflows' END,
       m.name,
       m.amount,
       m.day
FROM (VALUES
  (DATE '2026-07-03', 'Casa', 'Affitto', -650.00::numeric),
  (DATE '2026-07-08', 'Spesa', 'Supermercato', -62.40),
  (DATE '2026-07-15', 'Bollette', 'Luce e gas', -118.30),
  (DATE '2026-07-19', 'Spesa', 'Mercato', -35.00),
  (DATE '2026-07-22', 'Trasporti', 'Benzina', -55.00),
  (DATE '2026-07-27', 'Stipendio', 'Stipendio luglio', 1800.00),
  (DATE '2026-08-03', 'Casa', 'Affitto', -650.00),
  (DATE '2026-08-10', 'Tempo libero', 'Vacanza al mare', -420.00),
  (DATE '2026-08-12', 'Spesa', 'Supermercato', -48.90),
  (DATE '2026-08-17', 'Bollette', 'Acqua', -42.10),
  (DATE '2026-08-27', 'Stipendio', 'Stipendio agosto', 1800.00),
  (DATE '2026-09-03', 'Casa', 'Affitto', -650.00),
  (DATE '2026-09-09', 'Spesa', 'Supermercato', -71.25),
  (DATE '2026-09-14', 'Salute', 'Farmacia', -23.50),
  (DATE '2026-09-16', 'Bollette', 'Luce e gas', -96.80),
  (DATE '2026-09-24', 'Trasporti', 'Abbonamento bus', -35.00),
  (DATE '2026-09-26', 'Stipendio', 'Stipendio settembre', 1800.00),
  (DATE '2026-10-03', 'Casa', 'Affitto', -650.00),
  (DATE '2026-10-07', 'Spesa', 'Supermercato', -58.60),
  (DATE '2026-10-18', 'Tempo libero', 'Cinema', -24.00),
  (DATE '2026-10-20', 'Bollette', 'Internet', -29.90),
  (DATE '2026-10-27', 'Stipendio', 'Stipendio ottobre', 1800.00),
  (DATE '2026-10-29', 'Altro', 'Regalo', -50.00),
  (DATE '2026-11-03', 'Casa', 'Affitto', -650.00),
  (DATE '2026-11-11', 'Spesa', 'Supermercato', -83.15),
  (DATE '2026-11-15', 'Bollette', 'Luce e gas', -134.70),
  (DATE '2026-11-21', 'Trasporti', 'Benzina', -60.00),
  (DATE '2026-11-27', 'Stipendio', 'Stipendio novembre', 1800.00),
  (DATE '2026-11-29', 'Tempo libero', 'Black Friday', -129.99),
  (DATE '2026-12-01', 'Spesa', 'Supermercato', -41.30)
) AS m (day, category, name, amount)
JOIN users u ON u.email = 'demo@example.it'
JOIN current_accounts a ON a.users_id = u.id
JOIN categories c ON c.users_id = u.id AND c.name = m.category;

COMMIT;