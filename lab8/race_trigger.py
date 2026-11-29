import threading
import time
from config import get_connection

def prepare_workout() -> int:
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO product (staff_id, area_id, product_date, start_time, duration_min, price, product_type)
            VALUES (1, 1, '2026-12-01', '18:00:00', 60, 1000.00, 'workout')
            RETURNING product_id;
        """)
        workout_id = cur.fetchone()[0]
        cur.execute("""
            INSERT INTO workout (product_id, workout_type, capacity)
            VALUES (%s, 'group', 2);
        """, (workout_id,))
        cur.execute("""
            INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
            VALUES (1, 1, 'booking', CURRENT_TIMESTAMP, 1000.00)
            RETURNING purchase_id;
        """)
        purchase_id = cur.fetchone()[0]
        cur.execute("""
            INSERT INTO booking (purchase_id, product_id, package_purchase_id, date_booking, status)
            VALUES (%s, %s, NULL, CURRENT_TIMESTAMP, 'recorded');
        """, (purchase_id, workout_id))
        conn.commit()
    conn.close()
    return workout_id

def book_client(client_id: int, workout_id: int, barrier: threading.Barrier):
    conn = get_connection()
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED;")
            cur.execute("""
                INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
                VALUES (%s, 1, 'booking', CURRENT_TIMESTAMP, 1000.00)
                RETURNING purchase_id;
            """, (client_id,))
            purchase_id = cur.fetchone()[0]
            barrier.wait()
            cur.execute("""
                INSERT INTO booking (purchase_id, product_id, package_purchase_id, date_booking, status)
                VALUES (%s, %s, NULL, CURRENT_TIMESTAMP, 'recorded');
            """, (purchase_id, workout_id))
            time.sleep(0.2)
            conn.commit()
            print(f"УСПЕХ: Клиент {client_id} записан")
    except Exception as e:
        conn.rollback()
        print(f"ОТКАЗ: Клиент {client_id}: {e}")
    finally:
        conn.close()

def run_race():
    workout_id = prepare_workout()
    print(f"Тренировка {workout_id}: лимит 2, занято 1")
    barrier = threading.Barrier(2)
    t1 = threading.Thread(target=book_client, args=(2, workout_id, barrier))
    t2 = threading.Thread(target=book_client, args=(3, workout_id, barrier))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM booking WHERE product_id = %s AND status = 'recorded';", (workout_id,))
        count = cur.fetchone()[0]
        print(f"Итог в БД: записано {count} из 2")
    conn.close()

if __name__ == "__main__":
    run_race()