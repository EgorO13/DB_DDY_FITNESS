-- 1
EXPLAIN (ANALYZE, BUFFERS)
WITH staff_gyms AS (
    SELECT wig.staff_id, STRING_AGG(g.address, '; ' ORDER BY g.address) AS gyms_list
    FROM work_in_gym wig
    JOIN gym g ON wig.gym_id = g.gym_id
    GROUP BY wig.staff_id
),
staff_workouts AS (
    SELECT 
        prod.staff_id,
        COUNT(*) FILTER (WHERE w.workout_type = 'individual') AS individual_cnt,
        COUNT(*) FILTER (WHERE w.workout_type = 'group') AS group_cnt,
        COALESCE(SUM(prod.duration_min) FILTER (WHERE prod.product_type = 'workout'), 0) AS total_min,
        ROUND(COUNT(*) FILTER (WHERE prod.product_type = 'workout') / 12.0, 2) AS avg_per_month
    FROM product prod
    LEFT JOIN workout w ON prod.product_id = w.product_id
    WHERE prod.product_date >= '2026-01-01' AND prod.product_date <= '2026-12-31'
    GROUP BY prod.staff_id
)
SELECT 
    st.last_name || ' ' || st.first_name AS "ФИО тренера",
    sr.grade AS "Грейд",
    COALESCE(sg.gyms_list, 'Не привязан к залу') AS "Спортцентры",
    COALESCE(sw.individual_cnt, 0) AS "Перс. тренировки",
    COALESCE(sw.group_cnt, 0) AS "Групп. занятия",
    COALESCE(sw.total_min, 0) AS "Время занятий (мин)",
    COALESCE(sw.avg_per_month, 0.00) AS "Средняя загрузка/мес"
FROM staff st
JOIN staff_role sr ON st.staff_role_id = sr.staff_role_id
LEFT JOIN staff_gyms sg ON st.staff_id = sg.staff_id
LEFT JOIN staff_workouts sw ON st.staff_id = sw.staff_id;


-- 2
EXPLAIN (ANALYZE, BUFFERS)
WITH client_visits AS (
    SELECT client_id, COUNT(*) AS visits_cnt
    FROM visit
    WHERE visit_date BETWEEN '2026-01-01' AND '2026-12-31'
    GROUP BY client_id
),
client_activity AS (
    SELECT 
        p.client_id,
        COALESCE(SUM(pd.price), 0) AS total_paid,
        COUNT(b.purchase_id) AS visited_bookings_cnt,
        COUNT(s.product_id) AS services_cnt
    FROM purchase p
    LEFT JOIN pay_dock pd ON p.purchase_id = pd.purchase_id AND pd.payment_date BETWEEN '2026-01-01' AND '2026-12-31'
    LEFT JOIN booking b ON p.purchase_id = b.purchase_id AND b.status = 'visited'
    LEFT JOIN service s ON b.product_id = s.product_id
    GROUP BY p.client_id
)
SELECT 
    cl.last_name || ' ' || cl.first_name AS "ФИО клиента",
    COALESCE(cv.visits_cnt, 0) AS "Визиты",
    COALESCE(ca.total_paid, 0) AS "Оплачено (руб)",
    COALESCE(ca.visited_bookings_cnt, 0) AS "Посещенные тренировки",
    COALESCE(ca.services_cnt, 0) AS "Взято доп. услуг"
FROM client cl
LEFT JOIN client_visits cv ON cl.client_id = cv.client_id
LEFT JOIN client_activity ca ON cl.client_id = ca.client_id
ORDER BY "Визиты" DESC, "Оплачено (руб)" DESC
LIMIT 50;