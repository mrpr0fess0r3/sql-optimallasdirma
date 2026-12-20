SELECT extract(month FROM flight_date)::int AS month_no,
       count(*) AS flights, count(arr_delay) AS observed,
       round(avg(arr_delay), 2) AS avg_arr_min,
       round(avg(distance_mi), 2) AS avg_distance_mi
FROM flights
GROUP BY 1
ORDER BY 1;
