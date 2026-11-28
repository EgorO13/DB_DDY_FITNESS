EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*) FROM visit WHERE EXTRACT(MONTH FROM visit_date) = 5;
-- На поле visit.visit_date создан обычный индекс CREATE INDEX idx_visit_date_only ON visit (visit_date); и выполнена команда ANALYZE visit;
-- планировщик проигнорировал индекс и выбрал Seq Scan on visit (Execution Time: 32.107 ms, Buffers: shared hit=1103), 
-- хотя отбиралось всего 8.3% строк (12 461 из 150 000). Причина: B-Tree индекс упорядочивает даты целиком (YYYY-MM-DD), 
-- а не по номеру месяца, поэтому из-за функции EXTRACT(MONTH ...) СУБД не может выполнить поиск по дереву индекса и 
-- вынуждена читать всю таблицу

EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*) FROM visit WHERE visit_date >= '2025-01-01';
-- Под условие попадают 100% строк таблицы. База понимает, что прыгать по индексу 150 000 
-- раз дольше, чем один раз прочитать таблицу и отключает индекс