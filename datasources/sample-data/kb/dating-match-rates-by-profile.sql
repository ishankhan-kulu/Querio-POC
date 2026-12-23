-- name: Dating App Match Rates by Profile
-- description: Which dating app profiles get the most matches. Match rate (matches per right swipe) by gender crossed with job category, age band and linked accounts. Canonical query for "what kind of person gets the most matches".
-- context: reference

-- The app's users are 88% men, so compare rates, not raw match counts.
-- match_rate_pct = matches / right_swipes * 100 (NULL for users who never
-- swiped right). Groups under 5 users are dropped as noise.

WITH profiles AS (
    SELECT
        gender,
        COALESCE(job_category, 'No job listed') AS job_category,
        CASE
            WHEN age < 22 THEN '18-21'
            WHEN age < 26 THEN '22-25'
            WHEN age < 30 THEN '26-29'
            WHEN age IS NOT NULL THEN '30+'
        END AS age_band,
        linked_music_account,
        match_rate_pct,
        right_swipe_pct
    FROM dating_app.users
    WHERE match_rate_pct IS NOT NULL
)

SELECT
    gender,
    job_category,
    COUNT(*)                          AS users,
    ROUND(AVG(match_rate_pct), 1)     AS avg_match_rate_pct,
    ROUND(AVG(right_swipe_pct), 1)    AS avg_right_swipe_pct
FROM profiles
GROUP BY gender, job_category
HAVING COUNT(*) >= 5
ORDER BY gender, avg_match_rate_pct DESC;
