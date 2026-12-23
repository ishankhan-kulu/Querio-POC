-- name: Directors Who Never Made a Bad Movie
-- description: Directors with 5+ well-known movies (25k+ votes each) whose worst movie still rates 7 or higher. Canonical query for "most consistent directors" or "directors who never missed".
-- context: reference

-- Known results: Christopher Nolan (13 movies, worst 7.2), Akira Kurosawa,
-- Hayao Miyazaki, Billy Wilder, Ingmar Bergman.

SELECT
    p.name,
    COUNT(*)                         AS movies,
    MIN(t.average_rating)            AS worst_rating,
    ROUND(AVG(t.average_rating), 2)  AS avg_rating,
    MIN(t.start_year)                AS first_movie,
    MAX(t.start_year)                AS latest_movie
FROM movies.directors d
JOIN movies.titles t ON t.title_id = d.title_id
JOIN movies.people p ON p.person_id = d.person_id
WHERE t.title_type = 'movie'
  AND t.num_votes >= 25000
GROUP BY p.name
HAVING COUNT(*) >= 5
   AND MIN(t.average_rating) >= 7
ORDER BY movies DESC, avg_rating DESC;
