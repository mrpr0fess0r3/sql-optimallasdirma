SELECT origin, count(*) AS flights, count(air_min) AS observed,
       round(avg(air_min), 2) AS avg_air_min
FROM flights
WHERE flight_date >= DATE '2013-01-01'
  AND flight_date <  DATE '2013-01-08'
GROUP BY origin
ORDER BY origin;
