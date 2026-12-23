-- name: Overrated and Underrated Movies
-- description: Movies where the mass audience rating and a small community of movie fans disagree most. Positive gap = audience loves it more than fans (overrated); flip the sort for underrated. Canonical query for "which movies are overrated / underrated".
-- context: reference

-- movies.titles.average_rating is 1-10 from mass audience votes.
-- movie_reviews.ratings.rating is 0.5-5 stars from 610 fans -> multiply by 2.
-- Require 50+ fan ratings so the fan average is stable.

SELECT
    m.title,
    m.release_year,
    t.average_rating                              AS audience_rating,
    ROUND(AVG(r.rating) * 2, 1)                   AS fan_rating_out_of_10,
    COUNT(*)                                      AS fan_ratings,
    t.num_votes                                   AS audience_votes,
    ROUND(t.average_rating - AVG(r.rating) * 2, 1) AS gap
FROM movie_reviews.movies m
JOIN movies.titles t        ON t.title_id = m.title_id
JOIN movie_reviews.ratings r ON r.movie_id = m.movie_id
GROUP BY m.title, m.release_year, t.average_rating, t.num_votes
HAVING COUNT(*) >= 50
ORDER BY gap DESC   -- ASC for underrated
LIMIT 20;
