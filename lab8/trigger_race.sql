DROP TRIGGER IF EXISTS trg_workout_capacity ON booking;
DROP FUNCTION IF EXISTS check_workout_capacity();

CREATE OR REPLACE FUNCTION check_workout_capacity()
RETURNS TRIGGER AS $$
DECLARE
    w_type workout_enum;
    w_cap smallint;
    current_cnt int;
BEGIN
    IF NEW.status = 'canceled' THEN
        RETURN NEW;
    END IF;

    SELECT workout_type, capacity
    INTO w_type, w_cap
    FROM workout
    WHERE product_id = NEW.product_id;

    IF FOUND AND w_type = 'group' THEN
        SELECT COUNT(*) INTO current_cnt
        FROM booking
        WHERE product_id = NEW.product_id 
          AND status IN ('recorded', 'visited') 
          AND purchase_id <> COALESCE(NEW.purchase_id, -1);

        IF current_cnt >= w_cap THEN
            RAISE EXCEPTION 'Достигнут лимит участников (%) для тренировки %', w_cap, NEW.product_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_workout_capacity ON booking;
CREATE TRIGGER trg_workout_capacity
BEFORE INSERT OR UPDATE ON booking
FOR EACH ROW
EXECUTE FUNCTION check_workout_capacity();