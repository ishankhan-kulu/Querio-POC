-- name: TV Shows That Fell Off
-- description: Biggest season-over-season rating drops among popular TV series (100k+ votes), from per-episode audience ratings. Canonical query for "which shows fell off", "worst final seasons" or "when did a show jump the shark".
-- context: reference

-- Season rating = average of its episodes' ratings, counting only episodes
-- with 100+ votes and seasons with 3+ such episodes.
-- Known results: Top Gear S23, One Punch Man S3, House of Cards S6,
-- Game of Thrones S8 and The Witcher S3 lead the list.

WITH seasons AS (
    SELECT
        series_id,
        season_number,
        AVG(average_rating) AS season_rating,
        COUNT(*)            AS rated_episodes
    FROM movies.episodes
    WHERE season_number IS NOT NULL
      AND num_votes >= 100
    GROUP BY 1, 2
    HAVING COUNT(*) >= 3
),
deltas AS (
    SELECT
        *,
        season_rating - LAG(season_rating) OVER (
            PARTITION BY series_id ORDER BY season_number
        ) AS change
    FROM seasons
)

SELECT
    t.title,
    t.start_year,
    d.season_number,
    ROUND(d.season_rating, 2) AS season_rating,
    ROUND(d.change, 2)        AS change_vs_prior_season
FROM deltas d
JOIN movies.titles t ON t.title_id = d.series_id
WHERE t.num_votes >= 100000
  AND d.change IS NOT NULL
ORDER BY d.change
LIMIT 20;
