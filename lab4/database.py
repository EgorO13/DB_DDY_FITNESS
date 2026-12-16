import time
from datetime import datetime
from psycopg2.extras import execute_values
from config import *


DDL_SCRIPT = """
DROP TABLE IF EXISTS pay_dock, plan, booking, contract, package, purchase, service, workout, product, visit, area, work_in_gym, staff, staff_role, sub, client, gym CASCADE;
DROP TYPE IF EXISTS grade_enum, workout_enum, service_enum, product_enum, purchase_enum, contract_enum, booking_enum, sex_enum, payment_enum CASCADE;

CREATE TYPE sex_enum AS ENUM ('male', 'female');
CREATE TYPE grade_enum AS ENUM ('master', 'expert', 'top');
CREATE TYPE workout_enum AS ENUM ('individual', 'group', 'split');
CREATE TYPE service_enum AS ENUM ('sport massage', 'SPA massage', 'classic massage', 'consultation');
CREATE TYPE product_enum AS ENUM ('workout', 'service');
CREATE TYPE purchase_enum AS ENUM ('package', 'contract', 'booking');
CREATE TYPE contract_enum AS ENUM ('paid', 'canceled', 'in progress');
CREATE TYPE booking_enum AS ENUM ('recorded', 'canceled', 'visited');
CREATE TYPE payment_enum AS ENUM ('full', 'installment');

CREATE TABLE gym (
    gym_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    address varchar(100) NOT NULL,
    phone char(12) NOT NULL UNIQUE
);

CREATE TABLE client (
    client_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name varchar(15) NOT NULL,
    last_name varchar(15) NOT NULL,
    passport char(10) NOT NULL UNIQUE,
    phone char(12) NOT NULL,
    sex sex_enum NOT NULL,
    birthday date NOT NULL
);

CREATE TABLE sub (
    sub_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sub_name varchar(20) NOT NULL UNIQUE,
    price decimal(8, 2) NOT NULL,
    CONSTRAINT chk_sub_price CHECK (price > 0)
);

CREATE TABLE staff_role (
    staff_role_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_name varchar(20) NOT NULL UNIQUE,
    grade grade_enum,
    workout_price decimal(8, 2),
    CONSTRAINT chk_workout_price CHECK (workout_price IS NULL OR workout_price > 0)
);

CREATE TABLE staff (
    staff_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    staff_role_id int NOT NULL REFERENCES staff_role(staff_role_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    first_name varchar(15) NOT NULL,
    last_name varchar(15) NOT NULL,
    passport char(10) NOT NULL UNIQUE,
    phone char(12) NOT NULL,
    birthday date NOT NULL
);

CREATE TABLE work_in_gym (
    gym_id int NOT NULL REFERENCES gym(gym_id) ON DELETE CASCADE ON UPDATE CASCADE,
    staff_id int NOT NULL REFERENCES staff(staff_id) ON DELETE CASCADE ON UPDATE CASCADE,
    PRIMARY KEY (gym_id, staff_id)
);

CREATE TABLE area (
    area_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    gym_id int NOT NULL REFERENCES gym(gym_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    area_name varchar(20) NOT NULL,
    CONSTRAINT uq_area_gym_name UNIQUE (gym_id, area_name)
);

CREATE TABLE visit (
    visit_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id int NOT NULL REFERENCES client(client_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    gym_id int NOT NULL REFERENCES gym(gym_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    visit_date date NOT NULL,
    entry_time time NOT NULL,
    exit_time time,
    CONSTRAINT chk_visit_time CHECK (exit_time IS NULL OR exit_time >= entry_time)
);

CREATE TABLE product (
    product_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    staff_id int NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    area_id int NOT NULL REFERENCES area(area_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    product_date date NOT NULL,
    start_time time NOT NULL,
    duration_min int NOT NULL,
    price decimal(8, 2) NOT NULL,
    product_type product_enum NOT NULL,
    CONSTRAINT chk_product_duration CHECK (duration_min > 0),
    CONSTRAINT chk_product_price CHECK (price >= 0)
);

CREATE TABLE workout (
    product_id int PRIMARY KEY REFERENCES product(product_id) ON DELETE CASCADE ON UPDATE CASCADE,
    workout_type workout_enum NOT NULL,
    capacity smallint NOT NULL,
    CONSTRAINT chk_workout_capacity CHECK (
        (workout_type = 'individual' AND capacity = 1)
        OR (workout_type = 'split' AND capacity BETWEEN 2 AND 3)
        OR (workout_type = 'group' AND capacity >= 2)
    )
);

CREATE TABLE service (
    product_id int PRIMARY KEY REFERENCES product(product_id) ON DELETE CASCADE ON UPDATE CASCADE,
    service_type service_enum NOT NULL,
    description varchar(50)
);

CREATE TABLE purchase (
    purchase_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id int NOT NULL REFERENCES client(client_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    staff_id int NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    purchase_type purchase_enum NOT NULL,
    purchase_date timestamp NOT NULL,
    all_price decimal(8, 2) NOT NULL,
    CONSTRAINT chk_purchase_price CHECK (all_price >= 0)
);

CREATE TABLE package (
    purchase_id int PRIMARY KEY REFERENCES purchase(purchase_id) ON DELETE CASCADE ON UPDATE CASCADE,
    amount int NOT NULL,
    price decimal(8, 2) NOT NULL,
    discount int NOT NULL DEFAULT 0,
    remainder int NOT NULL,
    CONSTRAINT chk_package_amount CHECK (amount > 0),
    CONSTRAINT chk_package_price CHECK (price > 0),
    CONSTRAINT chk_package_discount CHECK (discount IN (0, 3, 5, 10, 15)),
    CONSTRAINT chk_package_remainder CHECK (remainder BETWEEN 0 AND amount)
);

CREATE TABLE contract (
    purchase_id int PRIMARY KEY REFERENCES purchase(purchase_id) ON DELETE CASCADE ON UPDATE CASCADE,
    sub_id int NOT NULL REFERENCES sub(sub_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    date_start date NOT NULL,
    date_end date NOT NULL,
    payment_type payment_enum NOT NULL,
    installment_months int,
    status contract_enum NOT NULL,
    CONSTRAINT chk_contract_dates CHECK (date_end >= date_start),
    CONSTRAINT chk_contract_installment CHECK (
        (payment_type = 'full' AND installment_months IS NULL)
        OR (payment_type = 'installment' AND installment_months BETWEEN 2 AND 12)
    )
);

CREATE TABLE booking (
    purchase_id int PRIMARY KEY REFERENCES purchase(purchase_id) ON DELETE CASCADE ON UPDATE CASCADE,
    product_id int NOT NULL REFERENCES product(product_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    package_purchase_id int REFERENCES package(purchase_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    date_booking timestamp NOT NULL,
    status booking_enum NOT NULL
);

CREATE TABLE plan (
    plan_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    purchase_id int NOT NULL REFERENCES contract(purchase_id) ON DELETE CASCADE ON UPDATE CASCADE,
    amount decimal(8, 2) NOT NULL,
    pay_date date NOT NULL,
    CONSTRAINT chk_plan_amount CHECK (amount > 0)
);

CREATE TABLE pay_dock (
    pay_dock_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    purchase_id int NOT NULL REFERENCES purchase(purchase_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    staff_id int NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    payment_date date NOT NULL,
    payment_check int NOT NULL UNIQUE,
    price decimal(8, 2) NOT NULL,
    CONSTRAINT chk_payment_price CHECK (price > 0)
);
"""

def reset_and_fill_db():
    start_ts = time.time()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(DDL_SCRIPT)

            execute_values(cursor, "INSERT INTO gym (address, phone) VALUES %s", make_gyms_data(UNIMPORTANT_TABLES_COUNT))
            cursor.execute("SELECT gym_id FROM gym;")
            gym_ids = [r[0] for r in cursor.fetchall()]

            execute_values(cursor, "INSERT INTO sub (sub_name, price) VALUES %s", make_subs_data())
            cursor.execute("SELECT sub_id, price FROM sub;")
            subs_info = cursor.fetchall()

            execute_values(cursor, "INSERT INTO staff_role (role_name, grade, workout_price) VALUES %s", make_roles_data(UNIMPORTANT_TABLES_COUNT))
            cursor.execute("SELECT staff_role_id, workout_price FROM staff_role;")
            role_info = {r[0]: float(r[1]) for r in cursor.fetchall()}

            staff_rows = make_staff_data(UNIMPORTANT_TABLES_COUNT * 4, list(role_info.keys()))
            execute_values(cursor, "INSERT INTO staff (first_name, last_name, passport, phone, birthday, staff_role_id) VALUES %s", staff_rows)
            cursor.execute("SELECT staff_id, staff_role_id FROM staff;")
            staff_info = {r[0]: role_info[r[1]] for r in cursor.fetchall()}
            staff_ids = list(staff_info.keys())
            active_staff_ids = staff_ids[2:]

            execute_values(cursor, "INSERT INTO work_in_gym (gym_id, staff_id) VALUES %s ON CONFLICT DO NOTHING", make_work_in_gym_data(gym_ids, staff_ids))

            execute_values(cursor, "INSERT INTO area (gym_id, area_name) VALUES %s", make_areas_data(UNIMPORTANT_TABLES_COUNT * 2, gym_ids))
            cursor.execute("SELECT area_id FROM area;")
            area_ids = [r[0] for r in cursor.fetchall()]

            clients_cnt = max(1000, IMPORTANT_TABLES_COUNT // 5)
            execute_values(cursor, "INSERT INTO client (first_name, last_name, passport, phone, sex, birthday) VALUES %s", make_clients_data(clients_cnt), page_size=5000)
            cursor.execute("SELECT client_id FROM client;")
            client_ids = [r[0] for r in cursor.fetchall()]

            products_batch = []
            for i in range(IMPORTANT_TABLES_COUNT):
                st_id = random.choice(active_staff_ids)
                base_price = staff_info[st_id]
                p_date = date(random.choice([2025, 2026]), random.randint(1, 12), random.randint(1, 28))
                start = f"{random.randint(8, 20):02d}:00:00"
                duration = random.choice([45, 60, 90])
                p_type = "workout" if i % 4 != 0 else "service"
                calc_price = base_price if p_type == "workout" else round(random.uniform(1000.00, 5000.00), 2)
                products_batch.append((st_id, random.choice(area_ids), p_date, start, duration, calc_price, p_type))

            execute_values(cursor, "INSERT INTO product (staff_id, area_id, product_date, start_time, duration_min, price, product_type) VALUES %s", products_batch, page_size=10000)
            cursor.execute("SELECT product_id, product_type FROM product;")
            all_products = cursor.fetchall()

            workouts_batch, services_batch = [], []
            for pid, ptype in all_products:
                if ptype == "workout":
                    w_type = random.choice(WORKOUT_ENUMS)
                    cap = 1 if w_type == "individual" else (random.randint(2, 3) if w_type == "split" else random.randint(4, 20))
                    workouts_batch.append((pid, w_type, cap))
                else:
                    services_batch.append((pid, random.choice(SERVICE_ENUMS), "Service description"))

            execute_values(cursor, "INSERT INTO workout (product_id, workout_type, capacity) VALUES %s", workouts_batch, page_size=10000)
            execute_values(cursor, "INSERT INTO service (product_id, service_type, description) VALUES %s", services_batch, page_size=10000)

            purchases_batch, purchase_meta = [], []
            p_types = ["contract", "package", "booking"]

            for _ in range(IMPORTANT_TABLES_COUNT):
                c_id = random.choice(client_ids)
                st_id = random.choice(active_staff_ids)
                p_type = random.choices(p_types, weights=[0.2, 0.2, 0.6])[0]
                p_date_dt = datetime(random.choice([2025, 2026]), random.randint(1, 12), random.randint(1, 28), random.randint(9, 18), 0, 0)

                if p_type == "contract":
                    sub_id, sub_price = random.choice(subs_info)
                    months = random.choice([1, 3, 6, 12])
                    price = round(float(sub_price) * months, 2)
                    purchase_meta.append(("contract", sub_id, months, price))
                elif p_type == "package":
                    amount = random.choice([5, 10, 15, 20])
                    discount = {5: 3, 10: 5, 15: 10, 20: 15}[amount]
                    price = round(amount * 2000.0 * (1 - discount / 100.0), 2)
                    purchase_meta.append(("package", amount, discount, price))
                else:
                    price = round(random.uniform(1000.00, 5000.00), 2)
                    purchase_meta.append(("booking", None, None, price))

                purchases_batch.append((c_id, st_id, p_type, p_date_dt, price))

            execute_values(cursor, "INSERT INTO purchase (client_id, staff_id, purchase_type, purchase_date, all_price) VALUES %s", purchases_batch, page_size=10000)
            cursor.execute("SELECT purchase_id, purchase_date FROM purchase;")
            all_purchases = cursor.fetchall()

            contracts_batch, packages_batch, bookings_batch, plans_batch, pay_docks_batch = [], [], [], [], []
            prod_ids_only = [p[0] for p in all_products]
            statuses = ["recorded", "canceled", "visited"]

            for idx, (pur_id, pur_dt) in enumerate(all_purchases):
                meta = purchase_meta[idx]
                p_type, pur_price, start_d = meta[0], meta[3], pur_dt.date()

                if p_type == "contract":
                    sub_id, months = meta[1], meta[2]
                    end_d = date.fromordinal(start_d.toordinal() + months * 30)
                    pay_type = "installment" if (months == 12 and random.random() < 0.4) else "full"
                    inst_months = random.choice([2, 3, 6, 12]) if pay_type == "installment" else None
                    c_status = random.choice(["paid", "in progress", "canceled"])
                    contracts_batch.append((pur_id, sub_id, start_d, end_d, pay_type, inst_months, c_status))

                    if pay_type == "installment":
                        m_rate = 0.10 if inst_months <= 6 else 0.15
                        part_amount = round((pur_price / inst_months) * m_rate, 2)
                        for m in range(inst_months):
                            plans_batch.append((pur_id, part_amount, date.fromordinal(start_d.toordinal() + m * 30)))
                        pay_docks_batch.append((pur_id, random.choice(active_staff_ids), start_d, 100000 + idx, part_amount))
                    else:
                        pay_docks_batch.append((pur_id, random.choice(active_staff_ids), start_d, 100000 + idx, pur_price))

                elif p_type == "package":
                    amount, discount = meta[1], meta[2]
                    packages_batch.append((pur_id, amount, pur_price, discount, random.randint(0, amount)))
                    pay_docks_batch.append((pur_id, random.choice(active_staff_ids), start_d, 100000 + idx, pur_price))
                else:
                    bookings_batch.append((pur_id, random.choice(prod_ids_only), None, pur_dt, random.choice(statuses)))
                    pay_docks_batch.append((pur_id, random.choice(active_staff_ids), start_d, 100000 + idx, pur_price))

            execute_values(cursor, "INSERT INTO contract (purchase_id, sub_id, date_start, date_end, payment_type, installment_months, status) VALUES %s", contracts_batch, page_size=10000)
            execute_values(cursor, "INSERT INTO plan (purchase_id, amount, pay_date) VALUES %s", plans_batch, page_size=10000)
            execute_values(cursor, "INSERT INTO package (purchase_id, amount, price, discount, remainder) VALUES %s", packages_batch, page_size=10000)
            execute_values(cursor, "INSERT INTO booking (purchase_id, product_id, package_purchase_id, date_booking, status) VALUES %s", bookings_batch, page_size=10000)
            execute_values(cursor, "INSERT INTO pay_dock (purchase_id, staff_id, payment_date, payment_check, price) VALUES %s", pay_docks_batch, page_size=10000)

            visits_cnt = int(IMPORTANT_TABLES_COUNT * 1.5)
            visits_batch = [
                (
                    random.choice(client_ids),
                    random.choice(gym_ids),
                    date(random.choice([2025, 2026]), random.randint(1, 12), random.randint(1, 28)),
                    "09:00:00",
                    "11:00:00"
                )
                for _ in range(visits_cnt)
            ]
            execute_values(cursor, "INSERT INTO visit (client_id, gym_id, visit_date, entry_time, exit_time) VALUES %s", visits_batch, page_size=10000)

            conn.commit()

        conn.autocommit = True
        with conn.cursor() as cursor:
            cursor.execute("ANALYZE;")

    finally:
        conn.close()

if __name__ == "__main__":
    reset_and_fill_db()
