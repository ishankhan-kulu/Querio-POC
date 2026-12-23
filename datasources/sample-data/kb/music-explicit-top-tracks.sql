-- name: Explicit Lyrics in the Most Popular Tracks
-- description: Share of explicit tracks in the top N by popularity, plus the most popular explicit artists. Canonical query for "what percentage of top songs are explicit".
-- context: reference

-- Known result: 34% of the top 1,000 tracks are explicit vs 5% of all tracks.
-- Change the LIMIT for top 100 / top 10,000.

WITH top_tracks AS (
    SELECT track_id, explicit
    FROM music.tracks
    WHERE explicit IS NOT NULL
    ORDER BY popularity DESC
    LIMIT 1000
)

SELECT
    a.name                                   AS artist,
    COUNT(*)                                 AS top_tracks,
    SUM(tt.explicit::int)                    AS explicit_tracks,
    ROUND(100.0 * AVG(tt.explicit::int), 1)  AS explicit_pct
FROM top_tracks tt
JOIN music.track_artists ta ON ta.track_id = tt.track_id AND ta.artist_order = 1
JOIN music.artists a        ON a.artist_id = ta.artist_id
GROUP BY a.name
HAVING COUNT(*) >= 5
ORDER BY explicit_tracks DESC, top_tracks DESC;
