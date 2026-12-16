-- Примеры запросов для процедуры sp_reschedule_personal_workout:
-- 1) Подготовка: создание персональной тренировки для клиента ID 4 у тренера ID 3 на 2026-12-27 в 10:00
WITH new_prod AS (
    INSERT INTO product (staff_id, area_id, product_date, start_time, duration_min, price, product_type)
    VALUES (3, 1, '2026-12-27', '10:00:00', 60, 2500.00, 'workout')
    RETURNING product_id
),
new_work AS (
    INSERT INTO workout (product_id, workout_type, capacity)
    SELECT product_id, 'individual', 1 FROM new_prod
    RETURNING product_id
),
new_purch AS (
    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
    VALUES (4, 1, 'booking', NOW(), 2500.00)
    RETURNING purchase_id
)
INSERT INTO booking (purchase_id, product_id, date_booking, status)
SELECT new_purch.purchase_id, new_work.product_id, NOW(), 'recorded'
FROM new_purch, new_work;

-- 2) Успех, перенос персональной тренировки на 2026-12-28 в 16:00
CALL sp_reschedule_personal_workout(
    p_trainer_id => 3,
    p_client_id => 4,
    p_old_date => '2026-12-27',
    p_old_start_time => '10:00:00',
    p_new_date => '2026-12-28',
    p_new_start_time => '16:00:00'
);

-- 3) Ошибка, тренировка по старому времени больше не существует (уже перенесена)
CALL sp_reschedule_personal_workout(
    p_trainer_id => 3,
    p_client_id => 4,
    p_old_date => '2026-12-27',
    p_old_start_time => '10:00:00',
    p_new_date => '2026-12-29',
    p_new_start_time => '16:00:00'
);

-- 4) Ошибка, у клиента ID 4 уже есть другое занятие в это время (в другой зоне ID 2, поэтому зона ID 1 и тренер ID 3 свободны)
--    Сначала создаем для клиента ID 4 занятие в зоне ID 2 на 2026-12-29 в 11:00
CALL sp_create_group_workout(
    p_instructor_id => 2,
    p_area_id => 2,
    p_date => '2026-12-29',
    p_start_time => '11:00:00',
    p_duration_min => 60,
    p_capacity => 5::smallint,
    p_client_ids => ARRAY[4],
    p_admin_id => 2
);

--    Теперь пытаемся перенести персональную тренировку клиента ID 4 (зона ID 1, тренер ID 3) на 2026-12-29 в 11:00
CALL sp_reschedule_personal_workout(
    p_trainer_id => 3,
    p_client_id => 4,
    p_old_date => '2026-12-28',
    p_old_start_time => '16:00:00',
    p_new_date => '2026-12-29',
    p_new_start_time => '11:00:00'
);