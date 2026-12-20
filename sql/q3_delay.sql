SELECT origin, count(*) AS flights, round(avg(dep_delay), 2) AS avg_dep_min,
       max(dep_delay) AS max_dep_min
FROM flights
WHERE dep_delay >= 180
GROUP BY origin
ORDER BY origin;
