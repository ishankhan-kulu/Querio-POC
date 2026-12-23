-- name: Fastest-Growing Economies Since 2000
-- description: Countries ranked by how many times their GDP per capita multiplied between 2000 and 2022 (inflation and price adjusted). Canonical query for "who got rich fastest" or "biggest economic growth".
-- context: reference

-- Starts at 2000 on purpose: some oil states have distorted early-1990s values.
-- Known result: Mongolia, Azerbaijan, China and Turkmenistan roughly 4x.

SELECT
    c.country,
    c.continent,
    ROUND(a.gdp_per_capita)                     AS gdp_per_capita_2000,
    ROUND(b.gdp_per_capita)                     AS gdp_per_capita_2022,
    ROUND(b.gdp_per_capita / a.gdp_per_capita, 1) AS growth_multiple
FROM demographics.country_stats a
JOIN demographics.country_stats b ON b.country = a.country AND b.year = 2022
JOIN demographics.countries c     ON c.country = a.country
WHERE a.year = 2000
  AND NOT c.is_aggregate
  AND a.gdp_per_capita > 0
  AND b.gdp_per_capita > 0
ORDER BY growth_multiple DESC
LIMIT 20;
