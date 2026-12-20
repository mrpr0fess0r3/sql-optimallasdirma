SELECT carrier, count(*) AS flights, count(arr_delay) AS observed,
       round(avg(arr_delay), 2) AS avg_arr_min
FROM flights
WHERE origin = 'JFK' AND dest = 'LAX'
  AND flight_date >= DATE '2013-07-01'
  AND flight_date <  DATE '2013-08-01'
GROUP BY carrier
ORDER BY carrier;
