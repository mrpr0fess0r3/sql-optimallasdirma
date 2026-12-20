-- run.py yeni sxemi yaradır və search_path parametrini qurur.
-- İlkin ölçmədə PRIMARY KEY və UNIQUE də indeks yaradacağı üçün istifadə edilmir.
CREATE TABLE flights (
    source_row integer NOT NULL CHECK (source_row > 0),
    flight_date date NOT NULL CHECK (flight_date >= DATE '2013-01-01'
                                AND flight_date < DATE '2014-01-01'),
    origin varchar(3) NOT NULL CHECK (origin IN ('EWR','JFK','LGA')),
    dest varchar(3) NOT NULL CHECK (dest ~ '^[A-Z]{3}$'),
    carrier varchar(2) NOT NULL CHECK (carrier ~ '^[A-Z0-9]{2}$'),
    flight_no integer NOT NULL CHECK (flight_no > 0),
    dep_delay integer,
    arr_delay integer,
    air_min integer CHECK (air_min > 0),
    distance_mi integer NOT NULL CHECK (distance_mi > 0)
);
