-- 1
-- запрос предназначен для анализа загруженности тренеров.
-- Отчёт должен содержать ФИО тренера, его грейд, спортцентры, в которых он работает, 
-- количество проведённых персональных тренировок, количество групповых занятий, 
-- общее тренировочное время и среднюю загрузку по месяцам выбранного года.
EXPLAIN (ANALYZE, BUFFERS)
SELECT 
    st.last_name || ' ' || st.first_name AS "ФИО тренера",
    sr.grade AS "Грейд",
    COALESCE(STRING_AGG(DISTINCT g.address, '; '), 'Не привязан к залу') AS "Спортцентры",
    COUNT(DISTINCT CASE WHEN w.workout_type = 'individual' THEN prod.product_id END) AS "Перс. тренировки",
    COUNT(DISTINCT CASE WHEN w.workout_type = 'group' THEN prod.product_id END) AS "Групп. занятия",
    COALESCE(SUM(CASE WHEN prod.product_type = 'workout' THEN prod.duration_min ELSE 0 END) / GREATEST(COUNT(DISTINCT wig.gym_id), 1), 0) AS "Время занятий (мин)",
    ROUND(COUNT(DISTINCT CASE WHEN prod.product_type = 'workout' THEN prod.product_id END) / 12.0, 2) AS "Средняя загрузка/мес"
FROM staff st
JOIN staff_role sr ON st.staff_role_id = sr.staff_role_id
LEFT JOIN work_in_gym wig ON st.staff_id = wig.staff_id
LEFT JOIN gym g ON wig.gym_id = g.gym_id
LEFT JOIN product prod ON st.staff_id = prod.staff_id AND EXTRACT(YEAR FROM prod.product_date) = 2026
LEFT JOIN workout w ON prod.product_id = w.product_id
GROUP BY st.staff_id, sr.grade;


-- 2
-- запрос формирует рейтинг клиентов по активности.
-- В отчёте отображаются клиенты с наибольшим числом посещений, 
-- суммой оплаченных услуг, количеством тренировок и 
-- использованием дополнительных сервисов за выбранный период.
EXPLAIN (ANALYZE, BUFFERS)
SELECT 
    cl.last_name || ' ' || cl.first_name AS "ФИО клиента",
    COUNT(DISTINCT v.visit_id) AS "Визиты",
    COALESCE(SUM(DISTINCT pd.price + pd.pay_dock_id * 0.0000001)::numeric(12,2) - COALESCE(SUM(DISTINCT pd.pay_dock_id * 0.0000001)::numeric(12,2), 0), 0) AS "Оплачено (руб)",
    COUNT(DISTINCT b.purchase_id) AS "Посещенные тренировки",
    COUNT(DISTINCT s.product_id) AS "Взято доп. услуг"
FROM client cl
LEFT JOIN visit v ON cl.client_id = v.client_id AND v.visit_date BETWEEN '2026-01-01' AND '2026-12-31'
LEFT JOIN purchase p ON cl.client_id = p.client_id
LEFT JOIN pay_dock pd ON p.purchase_id = pd.purchase_id AND pd.payment_date BETWEEN '2026-01-01' AND '2026-12-31'
LEFT JOIN booking b ON p.purchase_id = b.purchase_id AND b.status = 'visited'
LEFT JOIN service s ON b.product_id = s.product_id
GROUP BY cl.client_id, cl.last_name, cl.first_name
ORDER BY "Визиты" DESC, "Оплачено (руб)" DESC
LIMIT 50;