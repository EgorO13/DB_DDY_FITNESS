-- Второй триггер
-- 1) Подготовка: создание групповой тренировки с лимитом 2 человека
WITH new_prod AS (
    INSERT INTO product (staff_id, area_id, product_date, start_time, duration_min, price, product_type)
    VALUES (1, 1, '2026-12-20', '18:00:00', 60, 800.00, 'workout')
    RETURNING product_id
)
INSERT INTO workout (product_id, workout_type, capacity)
SELECT product_id, 'group', 2 FROM new_prod
RETURNING product_id;

-- 2) Успех, запись 1-го и 2-го клиентов (заполнение лимита)
WITH p1 AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (1, 1, 'booking', NOW(), 800.00)
    RETURNING purchase_id
)
INSERT INTO booking (purchase_id, product_id, date_booking, status)
SELECT purchase_id, (SELECT MAX(product_id) FROM workout), NOW(), 'recorded' FROM p1;

WITH p2 AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (2, 1, 'booking', NOW(), 800.00)
    RETURNING purchase_id
)
INSERT INTO booking (purchase_id, product_id, date_booking, status)
SELECT purchase_id, (SELECT MAX(product_id) FROM workout), NOW(), 'recorded' FROM p2;

-- 3) Ошибка, попытка записать 3-го клиента сверх лимита (INSERT)
WITH p3 AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (3, 1, 'booking', NOW(), 800.00)
    RETURNING purchase_id
)
INSERT INTO booking (purchase_id, product_id, date_booking, status)
SELECT purchase_id, (SELECT MAX(product_id) FROM workout), NOW(), 'recorded' FROM p3;

-- 4) Ошибка, попытка активировать отмененную бронь при заполненной группе (UPDATE)
WITH p4 AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (4, 1, 'booking', NOW(), 800.00)
    RETURNING purchase_id
)
INSERT INTO booking (purchase_id, product_id, date_booking, status)
SELECT purchase_id, (SELECT MAX(product_id) FROM workout), NOW(), 'canceled' FROM p4;

UPDATE booking
SET status = 'recorded'
WHERE purchase_id = (SELECT MAX(purchase_id) FROM booking);