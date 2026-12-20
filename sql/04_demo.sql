-- run.py tamamlandıqdan sonra psql və ya pgAdmin-də işlədin.
-- Başqa sxem seçmisinizsə, ilk sətirdə həmin adı yazın.
SET search_path TO flight_lab, pg_catalog;
BEGIN;
SET LOCAL max_parallel_workers_per_gather = 0;
SET LOCAL jit = off;
SET LOCAL work_mem = '16MB';
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY ON)
SELECT carrier, count(*) AS flights, count(arr_delay) AS observed,
       round(avg(arr_delay), 2) AS avg_arr_min
FROM flights
WHERE origin = 'JFK' AND dest = 'LAX'
  AND flight_date >= DATE '2013-07-01' AND flight_date < DATE '2013-08-01'
GROUP BY carrier ORDER BY carrier;
-- Yalnız ayrıca tədris bazasında istifadə edin. Dəyişiklik sonda geri qaytarılır.
DROP INDEX ix_route_date, ix_day, ix_long_delay;
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY ON)
SELECT carrier, count(*) AS flights, count(arr_delay) AS observed,
       round(avg(arr_delay), 2) AS avg_arr_min
FROM flights
WHERE origin = 'JFK' AND dest = 'LAX'
  AND flight_date >= DATE '2013-07-01' AND flight_date < DATE '2013-08-01'
GROUP BY carrier ORDER BY carrier;
ROLLBACK;
SELECT indexname, pg_size_pretty(pg_relation_size(indexname::regclass)) AS size
FROM pg_indexes WHERE schemaname = current_schema() AND tablename = 'flights'
ORDER BY 1;
