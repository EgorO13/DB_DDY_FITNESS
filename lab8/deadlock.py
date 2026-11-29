import threading
import time
import psycopg2
from config import get_connection


def lock_unsorted(name: str, first_id: int, second_id: int, barrier: threading.Barrier):
    conn = get_connection()
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM workout WHERE product_id = %s FOR UPDATE;", (first_id,))
            print(f"[{name}] Заблокировал {first_id}")
            barrier.wait()
            time.sleep(0.1)
            cur.execute("SELECT * FROM workout WHERE product_id = %s FOR UPDATE;", (second_id,))
            conn.commit()
            print(f"[{name}] Завершил транзакцию")
    except psycopg2.errors.DeadlockDetected as e:
        conn.rollback()
        print(f"[{name}] Deadlock ({e.pgcode}): {e.pgerror.splitlines()[0]}")
    finally:
        conn.close()

def lock_sorted(name: str, ids: list, barrier: threading.Barrier):
    conn = get_connection()
    conn.autocommit = False
    sorted_ids = sorted(ids)
    try:
        with conn.cursor() as cur:
            barrier.wait()
            cur.execute("SELECT * FROM workout WHERE product_id = ANY(%s) ORDER BY product_id ASC FOR UPDATE;", (sorted_ids,))
            time.sleep(0.1)
            conn.commit()
            print(f"[{name}] Завершил без Deadlock (порядок: {sorted_ids})")
    finally:
        conn.close()

def run_deadlock():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT product_id FROM workout LIMIT 2;")
        w1, w2 = [r[0] for r in cur.fetchall()]
    conn.close()
    print("--- Воспроизведение Deadlock ---")
    b1 = threading.Barrier(2)
    t1 = threading.Thread(target=lock_unsorted, args=("Поток 1", w1, w2, b1))
    t2 = threading.Thread(target=lock_unsorted, args=("Поток 2", w2, w1, b1))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    print("\n--- Устранение Deadlock ---")
    b2 = threading.Barrier(2)
    t3 = threading.Thread(target=lock_sorted, args=("Поток 1", [w1, w2], b2))
    t4 = threading.Thread(target=lock_sorted, args=("Поток 2", [w2, w1], b2))
    t3.start()
    t4.start()
    t3.join()
    t4.join()

if __name__ == "__main__":
    run_deadlock()