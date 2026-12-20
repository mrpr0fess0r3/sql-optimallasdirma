CREATE INDEX ix_route_date ON flights (origin, dest, flight_date)
    INCLUDE (carrier, arr_delay);
CREATE INDEX ix_day ON flights (flight_date);
CREATE INDEX ix_long_delay ON flights (origin)
    INCLUDE (dep_delay) WHERE dep_delay >= 180;
