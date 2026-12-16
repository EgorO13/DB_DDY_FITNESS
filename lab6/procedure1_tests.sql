
-- Примеры запросов для процедуры sp_create_group_workout:
-- 1) Успех, создание групповой тренировки на 5 мест и запись клиентов ID 1, 2, 3
CALL sp_create_group_workout(
    p_instructor_id => 1,
    p_area_id => 1,
    p_date => '2026-12-25',
    p_start_time => '14:00:00',
    p_duration_min => 60,
    p_capacity => 5::smallint,
    p_client_ids => ARRAY[1, 2, 3],
    p_admin_id => 2
);

-- 2) Ошибка, инструктор занят в пересекающийся временной интервал (14:30 - 15:30)
CALL sp_create_group_workout(
    p_instructor_id => 1,
    p_area_id => 2,
    p_date => '2026-12-25',
    p_start_time => '14:30:00',
    p_duration_min => 60,
    p_capacity => 5::smallint,
    p_client_ids => ARRAY[4, 5],
    p_admin_id => 2
);

-- 3) Ошибка, зона проведения занята другим инструктором в это же время
CALL sp_create_group_workout(
    p_instructor_id => 3,
    p_area_id => 1,
    p_date => '2026-12-25',
    p_start_time => '14:00:00',
    p_duration_min => 60,
    p_capacity => 5::smallint,
    p_client_ids => ARRAY[4, 5],
    p_admin_id => 2
);

-- 4) Ошибка, количество переданных клиентов превышает лимит группы (3 клиента при лимите 2)
CALL sp_create_group_workout(
    p_instructor_id => 3,
    p_area_id => 2,
    p_date => '2026-12-26',
    p_start_time => '12:00:00',
    p_duration_min => 60,
    p_capacity => 2::smallint,
    p_client_ids => ARRAY[1, 2, 3],
    p_admin_id => 2
);
