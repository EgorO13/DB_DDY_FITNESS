-- Первый триггер
-- 1) Успех, рассрочка на 6 месяцев
WITH new_pur AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (1, 1, 'contract', NOW(), 30000.00)
    RETURNING purchase_id
)
INSERT INTO contract (purchase_id, sub_id, date_start, date_end, payment_type, installment_months, status)
SELECT purchase_id, 1, '2026-12-01', '2027-12-01', 'installment', 6, 'in progress'
FROM new_pur;
SELECT * FROM plan WHERE purchase_id = (SELECT MAX(purchase_id) FROM contract);

-- 2) Успех, рассрочка на 12 месяцев
WITH new_pur AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (2, 1, 'contract', NOW(), 36000.00)
    RETURNING purchase_id
)
INSERT INTO contract (purchase_id, sub_id, date_start, date_end, payment_type, installment_months, status)
SELECT purchase_id, 1, '2026-12-01', '2027-12-01', 'installment', 12, 'in progress'
FROM new_pur;
SELECT * FROM plan WHERE purchase_id = (SELECT MAX(purchase_id) FROM contract);

-- 3) Ошибка, рассрочка на 6 месяцев
WITH bad_pur AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (1, 1, 'contract', NOW(), 15000.00)
    RETURNING purchase_id
)
INSERT INTO contract (purchase_id, sub_id, date_start, date_end, payment_type, installment_months, status)
SELECT purchase_id, 1, '2026-12-01', '2027-06-01', 'installment', 6, 'in progress'
FROM bad_pur;