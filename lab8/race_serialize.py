import threading
import time
import psycopg2
from config import get_connection
from race_trigger import prepare_workout

def book_serializable(client_id: int, workout_id: int, barrier: threading.Barrier):
    for attempt in range(1, 4):
        conn = get_connection()
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;")
                cur.execute("""
                    INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price)
                    VALUES (%s, 1, 'booking', CURRENT_TIMESTAMP, 1000.00)
                    RETURNING purchase_id;
                """, (client_id,))
                purchase_id = cur.fetchone()[0]
                if attempt == 1:
                    barrier.wait()
                cur.execute("""
                    INSERT INTO booking (purchase_id, product_id, package_purchase_id, date_booking, status)
                    VALUES (%s, %s, NULL, CURRENT_TIMESTAMP, 'recorded');
                """, (purchase_id, workout_id))
                time.sleep(0.1)
                conn.commit()
                print(f"УСПЕХ: Клиент {client_id} записан (попытка {attempt})")
                return
        except psycopg2.errors.SerializationFailure:
            conn.rollback()
            print(f"ПОВТОР: Конфликт сериализации для клиента {client_id}, попытка {attempt}")
        except Exception as e:
            conn.rollback()
            print(f"ОТКАЗ: Клиент {client_id}: {e}")
            return
        finally:
            conn.close()

def run_serializable():
    workout_id = prepare_workout()
    print(f"Тренировка {workout_id}: лимит 2, занято 1")
    barrier = threading.Barrier(2)
    t1 = threading.Thread(target=book_serializable, args=(2, workout_id, barrier))
    t2 = threading.Thread(target=book_serializable, args=(3, workout_id, barrier))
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
    run_serializable()