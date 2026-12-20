CREATE STATISTICS st_route (mcv) ON origin, dest FROM flights;
ANALYZE flights;
