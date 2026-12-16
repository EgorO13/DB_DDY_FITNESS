from config import get_connection


def run_report():
    print("\nДоступные отчеты:")
    print("1. Отчет по продажам абонементов")
    print("2. Поиск тренеров без проведенных тренировок")
    print("3. Динамика посещений клиентов по месяцам")
    print("4. Анализ финансовых потоков с накопительным итогом")
    print("5. Рейтинг активности клиентов")
    print("6. Все сразу")

    try:
        n = int(input("\nВведите номер отчета [1; 6]: "))
        if not (1 <= n <= 6):
            raise ValueError
    except ValueError:
        print("Неверный номер отчета.")
        return

    subsSelect = """
WITH contract_payments AS (
    SELECT 
        purchase_id,
        SUM(price) AS paid_sum,
        COUNT(pay_dock_id) AS payments_count
    FROM pay_dock
    GROUP BY purchase_id
)
SELECT 
    s.sub_name AS "Тип абонемента",
    ROUND((c.date_end - c.date_start) / 30.0) AS "Срок (мес)",
    COUNT(c.purchase_id) AS "Договоров всего",
    SUM(p.all_price) AS "Сумма продаж",
    COALESCE(SUM(cp.paid_sum), 0) AS "Оплачено средств",
    COUNT(CASE WHEN c.payment_type = 'installment' THEN 1 END) AS "Из них в рассрочку",
    ROUND(COALESCE(SUM(cp.paid_sum) / NULLIF(SUM(cp.payments_count), 0), 0), 2) AS "Средний платеж"
FROM contract c
JOIN sub s ON c.sub_id = s.sub_id
JOIN purchase p ON c.purchase_id = p.purchase_id
LEFT JOIN contract_payments cp ON c.purchase_id = cp.purchase_id
WHERE c.status != 'canceled'
GROUP BY s.sub_name, ROUND((c.date_end - c.date_start) / 30.0)
HAVING COUNT(c.purchase_id) >= 1 AND COALESCE(SUM(cp.paid_sum), 0) > 0;
    """

    staffSelect = """
SELECT 
    st.last_name || ' ' || st.first_name AS "ФИО сотрудника",
    sr.role_name AS "Должность",
    sr.grade AS "Грейд",
    COALESCE(STRING_AGG(g.address, '; ' ORDER BY g.address), 'Не привязан к залу') AS "Спортцентры"
FROM staff st
JOIN staff_role sr ON st.staff_role_id = sr.staff_role_id
LEFT JOIN work_in_gym wig ON st.staff_id = wig.staff_id
LEFT JOIN gym g ON wig.gym_id = g.gym_id
LEFT JOIN product prod ON st.staff_id = prod.staff_id 
    AND prod.product_type = 'workout'
    AND EXTRACT(YEAR FROM prod.product_date) = 2026
WHERE sr.grade IS NOT NULL 
  AND prod.product_id IS NULL
GROUP BY st.staff_id, sr.role_name, sr.grade;
    """

    visitSelect = """
WITH monthly_visits AS (
    SELECT 
        DATE_TRUNC('month', visit_date)::date AS visit_month,
        COUNT(visit_id) AS visits_count,
        ROUND(COALESCE(SUM(EXTRACT(EPOCH FROM (exit_time - entry_time)) / 60), 0), 0) AS total_minutes
    FROM visit
    WHERE EXTRACT(YEAR FROM visit_date) = 2026
    GROUP BY DATE_TRUNC('month', visit_date)
)
SELECT 
    TO_CHAR(visit_month, 'YYYY-MM') AS "Месяц",
    visits_count AS "Посещений центра",
    LAG(visits_count) OVER (ORDER BY visit_month) AS "Посещений в прошлом мес",
    visits_count - COALESCE(LAG(visits_count) OVER (ORDER BY visit_month), 0) AS "Динамика посещений",
    total_minutes AS "Всего минут в клубе"
FROM monthly_visits
ORDER BY visit_month;
    """

    moneySelect = """
WITH monthly_income AS (
    SELECT 
        DATE_TRUNC('month', pd.payment_date)::date AS pay_month,
        COALESCE(SUM(CASE WHEN p.purchase_type = 'contract' THEN pd.price ELSE 0 END), 0) AS subs_income,
        COALESCE(SUM(CASE 
            WHEN p.purchase_type = 'package' THEN pd.price
            WHEN p.purchase_type = 'booking' AND w.workout_type IN ('individual', 'split') THEN pd.price 
            ELSE 0 
        END), 0) AS personal_income,
        COALESCE(SUM(CASE WHEN p.purchase_type = 'booking' AND w.workout_type = 'group' THEN pd.price ELSE 0 END), 0) AS group_income,
        COALESCE(SUM(CASE WHEN p.purchase_type = 'booking' AND s.product_id IS NOT NULL THEN pd.price ELSE 0 END), 0) AS service_income,
        COALESCE(SUM(pd.price), 0) AS total_income
    FROM pay_dock pd
    JOIN purchase p ON pd.purchase_id = p.purchase_id
    LEFT JOIN booking b ON p.purchase_id = b.purchase_id
    LEFT JOIN workout w ON b.product_id = w.product_id
    LEFT JOIN service s ON b.product_id = s.product_id
    WHERE EXTRACT(YEAR FROM pd.payment_date) = 2026
    GROUP BY DATE_TRUNC('month', pd.payment_date)
)
SELECT 
    TO_CHAR(pay_month, 'YYYY-MM') AS "Месяц",
    subs_income AS "Абонементы",
    personal_income AS "Перс. тренировки и пакеты",
    group_income AS "Групповые занятия",
    service_income AS "Доп. услуги",
    total_income AS "Выручка за месяц",
    SUM(total_income) OVER (
        ORDER BY pay_month 
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS "Накопительный итог"
FROM monthly_income
ORDER BY pay_month;
    """

    clientSelect = """
WITH period_visits AS (
    SELECT 
        client_id,
        COUNT(visit_id) AS visits_count
    FROM visit
    WHERE visit_date BETWEEN '2026-01-01' AND '2026-12-31'
    GROUP BY client_id
),
period_payments AS (
    SELECT 
        p.client_id,
        SUM(pd.price) AS paid_sum
    FROM pay_dock pd
    JOIN purchase p ON pd.purchase_id = p.purchase_id
    WHERE pd.payment_date BETWEEN '2026-01-01' AND '2026-12-31'
    GROUP BY p.client_id
),
period_bookings AS (
    SELECT 
        p.client_id,
        COUNT(w.product_id) AS workouts_count,
        COUNT(s.product_id) AS services_count
    FROM purchase p
    JOIN booking b ON p.purchase_id = b.purchase_id AND b.status = 'visited'
    JOIN product prod ON b.product_id = prod.product_id
    LEFT JOIN workout w ON prod.product_id = w.product_id
    LEFT JOIN service s ON prod.product_id = s.product_id
    WHERE prod.product_date BETWEEN '2026-01-01' AND '2026-12-31'
    GROUP BY p.client_id
)
SELECT 
    DENSE_RANK() OVER (
        ORDER BY COALESCE(pv.visits_count, 0) DESC, COALESCE(pp.paid_sum, 0) DESC
    ) AS "Место в рейтинге",
    cl.last_name || ' ' || cl.first_name AS "ФИО клиента",
    COALESCE(pv.visits_count, 0) AS "Посещения",
    COALESCE(pp.paid_sum, 0) AS "Оплачено (руб)",
    COALESCE(pb.workouts_count, 0) AS "Посещенные тренировки",
    COALESCE(pb.services_count, 0) AS "Взято доп. услуг"
FROM client cl
LEFT JOIN period_visits pv ON cl.client_id = pv.client_id
LEFT JOIN period_payments pp ON cl.client_id = pp.client_id
LEFT JOIN period_bookings pb ON cl.client_id = pb.client_id
ORDER BY "Место в рейтинге", "ФИО клиента"
LIMIT 50;
    """

    titles = {
        1: "ОТЧЕТ ПО ПРОДАЖАМ АБОНЕМЕНТОВ",
        2: "ПОИСК ТРЕНЕРОВ БЕЗ ПРОВЕДЕННЫХ ТРЕНИРОВОК",
        3: "ДИНАМИКА ПОСЕЩЕНИЙ КЛИЕНТОВ ПО МЕСЯЦАМ",
        4: "АНАЛИЗ ФИНАНСОВЫХ ПОТОКОВ С НАКОПИТЕЛЬНЫМ ИТОГОМ",
        5: "РЕЙТИНГ АКТИВНОСТИ КЛИЕНТОВ (ТОП-50)"
    }
    queries = {
        1: subsSelect,
        2: staffSelect,
        3: visitSelect,
        4: moneySelect,
        5: clientSelect
    }

    if n == 6:
        report_list = [(i, titles[i], queries[i]) for i in range(1, 6)]
    else:
        report_list = [(n, titles[n], queries[n])]

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for num, title, sql in report_list:
                print(f"\n=== {num}. {title} ===")
                cursor.execute(sql)
                columns = [desc[0] for desc in cursor.description]
                print(" | ".join(columns))
                print("-" * 120)
                for row in cursor.fetchall():
                    print(" | ".join(str(val) for val in row))
                print("=" * 120)
    except Exception as error:
        print("Error:", error)
    finally:
        conn.close()


if __name__ == "__main__":
    run_report()