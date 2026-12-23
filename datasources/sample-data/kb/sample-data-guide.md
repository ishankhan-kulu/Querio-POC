---
name: Sample Data Guide
description: How to answer questions on the sample datasets fast — what each schema holds, the conventions that keep answers correct, and ready-made queries for the most common questions. Apply to every analysis on this datasource.
context: always
---

# Sample Data Guide

Six schemas of public, anonymised data for exploring Querio. Every question
here can be answered from the catalog alone: it lists every table and column
with value ranges, allowed values and gotchas, and it is accurate.

## Answer fast

- Go straight to the notebook. Do not query `information_schema`, preview
  tables with `SELECT *`, or check distinct values first — the catalog
  already lists them.
- Datasource slug for `cee.sql(...)` is `sample-data`. Always
  schema-qualify tables (`music.tracks`, not `tracks`).
- Notebook shape and chart recipes: follow the Visual Playbook. Chart first,
  raw tables rarely.
- If a question matches a query below, start from it. Otherwise check the
  `kb_indexed` reference files: there is a ready-made query for most popular
  questions.
- Pick sensible defaults (vote floors, years, filters) instead of asking,
  and state them in the summary.

## What's here

| Schema | What it is | Grain |
|---|---|---|
| `dating_app` | 1,209 dating app users, lifetime swipes/matches/messages | 1 row per user |
| `speed_dating` | 551 people at 21 speed dating events, 8,368 four-minute dates | participants, dates |
| `movies` | 65k movies & TV shows (1,000+ votes), 529k episodes, cast & crew | titles, episodes, people |
| `movie_reviews` | 100k star ratings from 610 movie fans | ratings per user per movie |
| `music` | 672k tracks with audio features, 110k artists, weekly top 50 charts in 68 countries 2017-2021 | tracks, artists, weekly_charts |
| `demographics` | Country indicators by year: population, GDP, life expectancy, fertility, happiness, CO2, internet | country x year |

Cross-dataset joins (these make the best stories):
- `music.weekly_charts.country` = `demographics.countries.country`
- `dating_app.users.country` = `demographics.countries.country`
- `movie_reviews.movies.title_id` = `movies.titles.title_id`

## Conventions that keep answers right

- **Dating app is 88% men.** Compare `match_rate_pct` / `right_swipe_pct`
  across groups, never raw match counts. Filter `match_rate_pct IS NOT NULL`.
- **Speed dating has stated vs revealed preferences.** Stated =
  `participants.looks_for_*` (points out of 100). Revealed = how
  `dates.rated_*` correlates with `dates.said_yes`. The gap between the two is
  the story.
- **Movie ratings need a vote floor.** Use `num_votes >= 25000` for
  "best/worst" lists, `>= 100000` for famous titles; filter
  `title_type = 'movie'` unless TV is asked for.
- **Fan stars are 0.5-5.** Multiply `movie_reviews.ratings.rating` by 2 to
  compare with `movies.titles.average_rating` (1-10); require 50+ fan ratings.
- **Music trends:** exclude `is_spoken_word`; use `release_year` decades from
  1950 (earlier decades are sparse). `valence` = happy (1) vs sad (0).
  "Top songs" = highest `popularity`.
- **Countries:** filter `NOT is_aggregate` when ranking or correlating. Use
  2022 as the default recent year (GDP ends 2022). Compare GDP growth from 2000,
  not 1990 (1990 values for Gulf states are distorted).

## Ready-made queries

Each feeds a recipe in the Visual Playbook.

What kind of person gets the most matches (one row per user, for the
pickiness bubble chart; summarise by gender and job_category in pandas):

```sql
SELECT gender, COALESCE(job_category, 'No job listed') AS job_category,
       right_swipe_pct, match_rate_pct, matches
FROM dating_app.users
WHERE match_rate_pct > 0 AND right_swipe_pct IS NOT NULL;
```

What actually gets a "yes" (revealed preference), by gender of the chooser:

```sql
SELECT p.gender AS chooser_gender,
       ROUND(CORR(d.rated_attractive, d.said_yes::int)::numeric, 2) AS attractive,
       ROUND(CORR(d.rated_fun, d.said_yes::int)::numeric, 2) AS fun,
       ROUND(CORR(d.rated_shared_interests, d.said_yes::int)::numeric, 2) AS shared_interests,
       ROUND(CORR(d.rated_intelligent, d.said_yes::int)::numeric, 2) AS intelligent,
       ROUND(CORR(d.rated_sincere, d.said_yes::int)::numeric, 2) AS sincere,
       ROUND(CORR(d.rated_ambitious, d.said_yes::int)::numeric, 2) AS ambitious
FROM speed_dating.dates d
JOIN speed_dating.participants p ON p.participant_id = d.participant_id
GROUP BY p.gender;
```

TV shows that fell off hardest (every season of the six shows with the
steepest single-season drop, for the cliff chart):

```sql
WITH seasons AS (
    SELECT series_id, season_number, AVG(average_rating) AS season_rating
    FROM movies.episodes
    WHERE season_number IS NOT NULL AND num_votes >= 100
    GROUP BY 1, 2
    HAVING COUNT(*) >= 3
), deltas AS (
    SELECT *, season_rating - LAG(season_rating) OVER (
        PARTITION BY series_id ORDER BY season_number) AS change
    FROM seasons
), worst AS (
    SELECT d.series_id, MIN(d.change) AS biggest_drop
    FROM deltas d JOIN movies.titles t ON t.title_id = d.series_id
    WHERE t.num_votes >= 100000 AND d.change IS NOT NULL
    GROUP BY d.series_id
    ORDER BY biggest_drop
    LIMIT 6
)
SELECT t.title, s.season_number, ROUND(s.season_rating, 2) AS season_rating,
       ROUND(w.biggest_drop, 2) AS biggest_drop
FROM seasons s
JOIN worst w ON w.series_id = s.series_id
JOIN movies.titles t ON t.title_id = s.series_id
ORDER BY w.biggest_drop, s.season_number;
```

Explicit lyrics: the top-1,000 share plus the curve by popularity band:

```sql
SELECT ROUND(100.0 * AVG(explicit::int), 1) AS explicit_pct
FROM (SELECT explicit FROM music.tracks
      WHERE explicit IS NOT NULL
      ORDER BY popularity DESC LIMIT 1000) top;

SELECT (popularity / 10) * 10 AS popularity_band, COUNT(*) AS tracks,
       ROUND(100.0 * AVG(explicit::int), 1) AS explicit_pct
FROM music.tracks
WHERE explicit IS NOT NULL AND popularity < 100
GROUP BY 1 ORDER BY 1;
```

Do richer countries stream sadder music (chart mood vs GDP, with population
for bubble size):

```sql
WITH mood AS (
    SELECT w.country, AVG(t.valence) AS chart_happiness
    FROM music.weekly_charts w
    JOIN music.tracks t ON t.track_id = w.track_id
    WHERE w.country IS NOT NULL AND t.valence IS NOT NULL
    GROUP BY 1
)
SELECT m.country, c.continent, ROUND(m.chart_happiness, 3) AS chart_happiness,
       ROUND(s.gdp_per_capita) AS gdp_per_capita, s.population, s.happiness_score
FROM mood m
JOIN demographics.countries c ON c.country = m.country
JOIN demographics.country_stats s ON s.country = m.country AND s.year = 2018
ORDER BY chart_happiness DESC;
```

Happiness vs fertility across countries:

```sql
SELECT c.country, c.continent, s.happiness_score,
       ROUND(s.fertility_rate, 2) AS fertility_rate,
       ROUND(s.gdp_per_capita) AS gdp_per_capita, s.population
FROM demographics.country_stats s
JOIN demographics.countries c ON c.country = s.country
WHERE s.year = 2022 AND NOT c.is_aggregate
  AND s.happiness_score IS NOT NULL AND s.fertility_rate IS NOT NULL;
```
