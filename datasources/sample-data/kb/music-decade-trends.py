# name: How Music Changed by Decade
# description: Notebook-ready analysis of how songs changed from the 1950s to 2020s — length, explicit lyrics, happiness (valence), danceability and loudness — with one chart per trend and a summary. Use for "are songs getting shorter", "is music getting sadder", "the loudness war" or "when did explicit lyrics take off".
# context: reference

# Excludes spoken-word tracks (audiobooks, poetry, comedy) which dominate early
# decades. The 2020s only cover 2020-2021, so call that out.
# Known results: average length peaked ~4.1 min in the 1990s and fell to ~3.4 in
# the 2020s; explicit share rose from 3% (1990s) to ~23% (2020s); tracks got
# ~5 dB louder since the 1960s.

import altair as alt
import code_execution_environment as cee

music_by_decade_df = cee.sql(
    """
    SELECT (release_year / 10) * 10                      AS decade,
           COUNT(*)                                       AS tracks,
           ROUND(AVG(duration_ms) / 60000.0, 2)           AS avg_minutes,
           ROUND(100.0 * AVG(explicit::int), 1)           AS explicit_pct,
           ROUND(AVG(valence), 3)                         AS happiness,
           ROUND(AVG(danceability), 3)                    AS danceability,
           ROUND(AVG(loudness), 1)                        AS loudness_db
    FROM music.tracks
    WHERE NOT is_spoken_word
      AND release_year >= 1950
    GROUP BY 1
    ORDER BY 1
    """,
    datasource="sample-data",
)

song_length_chart = (
    alt.Chart(music_by_decade_df)
    .mark_line(point=True)
    .encode(
        x=alt.X("decade:O", title="Decade"),
        y=alt.Y("avg_minutes:Q", title="Average length (minutes)", scale=alt.Scale(zero=False)),
        tooltip=["decade", "avg_minutes", "tracks"],
    )
    .properties(title="Songs are getting shorter")
)
song_length_chart
