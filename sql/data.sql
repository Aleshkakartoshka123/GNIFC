INSERT INTO users (id)
VALUES
    (1001),
    (1002),
    (1003),
    (1004),
    (1005)
ON CONFLICT (id) DO NOTHING;


INSERT INTO organizations (id, name, legal_form)
VALUES
    (1, 'Кофейня №1', 'OOO'),
    (2, 'Иванов', 'ИП')
ON CONFLICT (id) DO UPDATE
SET name = EXCLUDED.name,
    legal_form = EXCLUDED.legal_form;