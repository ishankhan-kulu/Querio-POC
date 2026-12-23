-- name: Happier Countries Have Fewer Kids
-- description: Happiness score vs fertility rate (children per woman) across countries in 2022, with GDP and continent for colour. Canonical query for "do happier countries have fewer kids" or any happiness/fertility/wealth relationship.
-- context: reference

-- Known result: correlation between happiness and fertility is about -0.67.
-- The happiest countries (Finland, Denmark, Iceland) sit well below the
-- replacement rate of 2.1 children per woman; Israel is the notable outlier.

SELECT
    c.country,
    c.continent,
    c.income_group,
    s.happiness_score,
    ROUND(s.fertility_rate, 2)  AS fertility_rate,
    ROUND(s.gdp_per_capita)     AS gdp_per_capita,
    ROUND(s.life_expectancy, 1) AS life_expectancy
FROM demographics.country_stats s
JOIN demographics.countries c ON c.country = s.country
WHERE s.year = 2022
  AND NOT c.is_aggregate
  AND s.happiness_score IS NOT NULL
  AND s.fertility_rate IS NOT NULL
ORDER BY s.happiness_score DESC;
