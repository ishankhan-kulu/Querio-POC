from code_execution_environment import App

app = App()


@app.cell(cell_id='YHC-Vxxd', layout=(0, 33, 24, 3), hide_code=True)
def _():
    import code_execution_environment as cee
    cee.md("""# What is the most popular music in each genre?
    Popularity (0-100) for ~90k tracks with a curated genre label across 114 genres. Genres are ranked by the average popularity of their tracks, and the most popular song in each genre is shown.""")

@app.cell(cell_id='oAQeRNMs', layout=(12, 36, 12, 11), hide_code=True)
def _():
    _by_top_track = genre_popularity_df.sort_values("top_track_popularity", ascending=False).head(20)
    top_track_by_genre_chart = (
        alt.Chart(_by_top_track)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y("genre:N", sort="-x", title=None),
            x=alt.X("top_track_popularity:Q", title="Popularity of the genre's #1 track (0-100)", scale=alt.Scale(domain=[0, 100])),
            color=alt.value("#4c78a8"),
            tooltip=[
                alt.Tooltip("genre:N", title="Genre"),
                alt.Tooltip("top_track:N", title="Top track"),
                alt.Tooltip("top_artist:N", title="Artist"),
                alt.Tooltip("top_track_popularity:Q", title="Popularity"),
            ],
        )
        .properties(title="The biggest single hits: genres whose #1 track scores highest")
    )
    top_track_by_genre_chart

@app.cell(cell_id='EvHLy953', layout=(0, 47, 24, 10), hide_code=True)
def _():
    top_track_per_genre_table = genre_popularity_df[["genre", "top_track", "top_artist", "top_track_popularity", "avg_popularity", "tracks"]].rename(columns={
        "genre": "Genre", "top_track": "Most popular track", "top_artist": "Artist(s)",
        "top_track_popularity": "Track popularity", "avg_popularity": "Genre avg popularity", "tracks": "Tracks",
    })
    top_track_per_genre_table

@app.cell(cell_id='8e-S_GFX', layout=(0, 57, 24, 6), hide_code=True)
def _():
    _g = genre_popularity_df
    _lead = _g.iloc[0]
    _last = _g.iloc[-1]
    _best = _g.sort_values("top_track_popularity", ascending=False).iloc[0]
    _pop = _g[_g["genre"] == "pop"]
    _pop_rank = int(_pop.index[0]) + 1 if len(_pop) else None
    cee.md(f"""## Summary
    - **Most popular genre:** {_lead['genre']} has the highest average track popularity ({_lead['avg_popularity']}), with its top song "{_lead['top_track']}" by {_lead['top_artist']} ({_lead['top_track_popularity']}). The top five are {", ".join(_g['genre'].head(5))}.
    - **Biggest single song:** "{_best['top_track']}" by {_best['top_artist']} ({_best['genre']}) scores {_best['top_track_popularity']}, the highest of any genre's #1 track.
    - **Pop** ranks #{_pop_rank} of {len(_g)} genres by average popularity: it owns the biggest hits but also a long tail of less-streamed tracks.
    - **Least popular genre:** {_last['genre']} (average {_last['avg_popularity']}).
    - The full table above lists the most popular track for every genre.

    *Caveats:* popularity is a 2021-2022 streaming snapshot that favours recent hits. Curated genre labels cover only ~90k tracks (about 1,000 per genre), so this ranks those sampled tracks, not every song in the catalog. A track can carry more than one genre label.""")

@app.cell(cell_id='8qlJBmya', hide=True, hide_code=True)
def _():
    genre_popularity_df = cee.sql(
        """
        WITH genre_tracks AS (
            SELECT tg.genre, t.track_name, t.artist_names, t.popularity,
                   ROW_NUMBER() OVER (PARTITION BY tg.genre ORDER BY t.popularity DESC, t.track_id) AS rn,
                   AVG(t.popularity) OVER (PARTITION BY tg.genre) AS avg_popularity,
                   COUNT(*) OVER (PARTITION BY tg.genre) AS tracks,
                   SUM(CASE WHEN t.popularity >= 70 THEN 1 ELSE 0 END) OVER (PARTITION BY tg.genre) AS hits
            FROM music.track_genres tg
            JOIN music.tracks t ON t.track_id = tg.track_id
            WHERE NOT t.is_spoken_word AND t.popularity IS NOT NULL
        )
        SELECT genre,
               ROUND(avg_popularity, 1) AS avg_popularity,
               tracks,
               ROUND(100.0 * hits / tracks, 1) AS hit_share_pct,
               track_name AS top_track,
               artist_names AS top_artist,
               popularity AS top_track_popularity
        FROM genre_tracks
        WHERE rn = 1
        ORDER BY avg_popularity ASC
        """,
        datasource="sample-data",
        output=False,
    )
    genre_popularity_df = genre_popularity_df.sort_values(["avg_popularity", "genre"], ascending=[False, True]).reset_index(drop=True)

@app.cell(cell_id='ei4JgR4A', layout=(0, 36, 12, 11), hide_code=True)
def _():
    import altair as alt

    _top20 = genre_popularity_df.head(20)
    genre_popularity_chart = (
        alt.Chart(_top20)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y("genre:N", sort="-x", title=None),
            x=alt.X("avg_popularity:Q", title="Average track popularity (0-100)"),
            color=alt.Color("hit_share_pct:Q", title="% tracks scoring 70+", scale=alt.Scale(scheme="blues")),
            tooltip=[
                alt.Tooltip("genre:N", title="Genre"),
                alt.Tooltip("avg_popularity:Q", title="Avg popularity"),
                alt.Tooltip("hit_share_pct:Q", title="% tracks 70+"),
                alt.Tooltip("top_track:N", title="Top track"),
                alt.Tooltip("top_artist:N", title="Artist"),
                alt.Tooltip("top_track_popularity:Q", title="Top track popularity"),
                alt.Tooltip("tracks:Q", title="Tracks"),
            ],
        )
        .properties(title=f"{_top20.iloc[0]['genre'].title()} leads: the 20 most popular genres by average track popularity")
    )
    genre_popularity_chart

@app.cell(cell_id='t74cERSN', layout=(0, 0, 24, 3), hide_code=True)
def _():
    import html
    from code_execution_environment._runtime._output.hypertext import Html

    Html("""
    <style>
    .mgd-header {padding: 28px 32px; border-radius: 16px; color: #f5f7ff;
      background: linear-gradient(120deg, #1a1446 0%, #3b1c6e 45%, #b3306b 100%);
      box-shadow: 0 10px 30px rgba(40, 20, 90, 0.25); font-family: inherit;}
    .mgd-header .eyebrow {font-size: 12px; letter-spacing: 3px; text-transform: uppercase; opacity: 0.75;}
    .mgd-header h1 {margin: 6px 0 6px 0; font-size: 30px; font-weight: 700; color: #ffffff;}
    .mgd-header p {margin: 0; font-size: 14px; opacity: 0.85;}
    </style>
    <div class="mgd-header">
      <div class="eyebrow">Executive dashboard</div>
      <h1>Music Genre Performance</h1>
      <p>Streaming popularity, top hits and sound profile for 114 curated genres. Choose a genre to update every panel.</p>
    </div>
    """)

@app.cell(cell_id='7hMSKg-O', layout=(17, 3, 7, 4), hide_code=True)
def _():
    genre_selector = cee.ui.dropdown(
        genre_popularity_df["genre"].tolist(),
        value=genre_popularity_df["genre"].iloc[0],
        label="Genre",
    )
    genre_selector

@app.cell(cell_id='S40k4cTm', hide=True, hide_code=True)
def _():
    _genre = str(genre_selector.value).replace("'", "''")
    selected_genre_tracks_df = cee.sql(
        f"""
        SELECT t.track_id, t.track_name, t.artist_names, t.popularity, t.release_year,
               t.explicit, t.duration_ms / 60000.0 AS duration_min,
               t.danceability, t.energy, t.valence, t.acousticness, t.speechiness,
               t.instrumentalness, t.liveness
        FROM music.track_genres tg
        JOIN music.tracks t ON t.track_id = tg.track_id
        WHERE tg.genre = '{_genre}'
          AND NOT t.is_spoken_word AND t.popularity IS NOT NULL
        """,
        datasource="sample-data",
        output=False,
    )

@app.cell(cell_id='FRUDrqzw', hide=True, hide_code=True)
def _():
    all_genres_audio_df = cee.sql(
        """
        SELECT AVG(t.danceability) AS danceability, AVG(t.energy) AS energy,
               AVG(t.valence) AS valence, AVG(t.acousticness) AS acousticness,
               AVG(t.speechiness) AS speechiness, AVG(t.instrumentalness) AS instrumentalness,
               AVG(t.liveness) AS liveness,
               100.0 * AVG(t.explicit::int) AS explicit_pct,
               AVG(t.duration_ms / 60000.0) AS duration_min
        FROM music.track_genres tg
        JOIN music.tracks t ON t.track_id = tg.track_id
        WHERE NOT t.is_spoken_word AND t.popularity IS NOT NULL
        """,
        datasource="sample-data",
        output=False,
    )

@app.cell(cell_id='Y-VCW--u', layout=(0, 3, 17, 4), hide_code=True)
def _():
    _sel = genre_popularity_df[genre_popularity_df["genre"] == genre_selector.value].iloc[0]
    _rank = int(genre_popularity_df.index[genre_popularity_df["genre"] == genre_selector.value][0]) + 1
    _n_genres = len(genre_popularity_df)
    _df = selected_genre_tracks_df
    _explicit = 100 * _df["explicit"].fillna(False).astype(bool).mean()
    _bench_explicit = all_genres_audio_df["explicit_pct"].iloc[0]
    _median_avg = genre_popularity_df["avg_popularity"].median()
    _delta = _sel["avg_popularity"] - _median_avg
    _delta_cls = "up" if _delta >= 0 else "down"
    _g = html.escape(str(genre_selector.value).title())

    def _card(label, value, sub, cls=""):
        return f'<div class="mgd-card"><div class="lbl">{label}</div><div class="val">{value}</div><div class="sub {cls}">{sub}</div></div>'

    Html(f"""
    <style>
    .mgd-kpis {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; font-family: inherit;}}
    .mgd-kpis .mgd-card {{padding: 18px 20px; border-radius: 14px; background: #ffffff;
      border: 1px solid #ece8f6; box-shadow: 0 4px 14px rgba(60, 30, 120, 0.08);
      border-top: 4px solid #6b3fd4; transition: transform .15s ease;}}
    .mgd-kpis .mgd-card:hover {{transform: translateY(-2px);}}
    .mgd-kpis .mgd-card:nth-child(2) {{border-top-color: #b3306b;}}
    .mgd-kpis .mgd-card:nth-child(3) {{border-top-color: #e08a1e;}}
    .mgd-kpis .mgd-card:nth-child(4) {{border-top-color: #1f9e89;}}
    .mgd-kpis .lbl {{font-size: 12px; letter-spacing: 1px; text-transform: uppercase; color: #7a7590;}}
    .mgd-kpis .val {{font-size: 30px; font-weight: 700; color: #1a1446; margin: 6px 0 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
    .mgd-kpis .sub {{font-size: 13px; color: #7a7590; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
    .mgd-kpis .sub.up {{color: #1f9e89;}}
    .mgd-kpis .sub.down {{color: #c0392b;}}
    </style>
    <div class="mgd-kpis">
      {_card(f"{_g} avg popularity", f"{_sel['avg_popularity']:.1f}", f"{_delta:+.1f} vs median genre ({_median_avg:.1f})", _delta_cls)}
      {_card("Genre rank", f"#{_rank}<span style='font-size:16px;color:#7a7590'> / {_n_genres}</span>", "")}
      {_card("Hit rate", f"{_sel['hit_share_pct']:.1f}%", f"of {int(_sel['tracks']):,} tracks score 70+")}
      {_card("Explicit lyrics", f"{_explicit:.1f}%", f"vs {_bench_explicit:.1f}% across all genres")}
    </div>
    """)

@app.cell(cell_id='kmSyAEvh', hide=True, hide_code=True)
def _():
    import pandas as pd

    _top = selected_genre_tracks_df.sort_values(["popularity", "track_id"], ascending=[False, True]).iloc[0]
    _g = html.escape(str(genre_selector.value).title())
    _name = html.escape(str(_top["track_name"]))
    _artist = html.escape(str(_top["artist_names"]))
    _year = "" if pd.isna(_top["release_year"]) else f" &middot; {int(_top['release_year'])}"
    Html(f"""
    <style>
    .mgd-spot {{height: 100%; box-sizing: border-box; padding: 20px 24px; border-radius: 14px; color: #fff;
      background: linear-gradient(135deg, #3b1c6e, #6b3fd4); box-shadow: 0 6px 18px rgba(60,30,120,.2); font-family: inherit;}}
    .mgd-spot .lbl {{font-size: 12px; letter-spacing: 2px; text-transform: uppercase; opacity: .75;}}
    .mgd-spot .name {{font-size: 22px; font-weight: 700; margin: 8px 0 2px; line-height: 1.2;}}
    .mgd-spot .artist {{font-size: 14px; opacity: .85;}}
    .mgd-spot .score {{margin-top: 14px; display: inline-block; padding: 4px 12px; border-radius: 999px;
      background: rgba(255,255,255,.18); font-size: 13px; font-weight: 600;}}
    </style>
    <div class="mgd-spot">
      <div class="lbl">#1 track in {_g}</div>
      <div class="name">{_name}</div>
      <div class="artist">{_artist}{_year}</div>
      <div class="score">Popularity {int(_top['popularity'])} / 100</div>
    </div>
    """)

@app.cell(cell_id='v7KWM0V4', layout=(0, 7, 14, 9), hide_code=True)
def _():
    _top10 = (selected_genre_tracks_df.sort_values(["popularity", "track_id"], ascending=[False, True])
              .drop_duplicates(["track_name", "artist_names"]).head(10).copy())
    _top10["label"] = _top10["track_name"].str.slice(0, 40) + " — " + _top10["artist_names"].str.split(",").str[0]
    genre_top_tracks_chart = (
        alt.Chart(_top10)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            y=alt.Y("label:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
            x=alt.X("popularity:Q", title="Popularity (0-100)", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("popularity:Q", scale=alt.Scale(scheme="purplered"), legend=None),
            tooltip=[alt.Tooltip("track_name:N", title="Track"), alt.Tooltip("artist_names:N", title="Artists"),
                     alt.Tooltip("popularity:Q", title="Popularity"), alt.Tooltip("release_year:Q", title="Released")],
        )
        .properties(title=f"Top 10 {genre_selector.value} tracks")
    )
    genre_top_tracks_chart

@app.cell(cell_id='1M4tsNQm', layout=(14, 7, 10, 9), hide_code=True)
def _():
    _features = ["danceability", "energy", "valence", "acousticness", "speechiness", "instrumentalness", "liveness"]
    _genre_means = selected_genre_tracks_df[_features].astype(float).mean()
    _bench = all_genres_audio_df[_features].astype(float).iloc[0]
    _label = str(genre_selector.value).title()
    _audio = pd.DataFrame({
        "feature": [f.title() for f in _features] * 2,
        "group": [_label] * len(_features) + ["All genres"] * len(_features),
        "score": list(_genre_means.values) + list(_bench.values),
    })
    genre_sound_profile_chart = (
        alt.Chart(_audio)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("feature:N", title=None, sort=[f.title() for f in _features], axis=alt.Axis(labelAngle=-30)),
            y=alt.Y("score:Q", title="Average score (0-1)", scale=alt.Scale(domain=[0, 1])),
            xOffset=alt.XOffset("group:N", sort=[_label, "All genres"]),
            color=alt.Color("group:N", title=None, sort=[_label, "All genres"],
                            scale=alt.Scale(domain=[_label, "All genres"], range=["#6b3fd4", "#d3cde6"])),
            tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("feature:N", title="Feature"),
                     alt.Tooltip("score:Q", title="Score", format=".2f")],
        )
        .properties(title=f"Sound profile: {genre_selector.value} vs all genres")
    )
    genre_sound_profile_chart

@app.cell(cell_id='zozyD5vw', layout=(0, 16, 12, 8), hide_code=True)
def _():
    _bins = selected_genre_tracks_df.assign(band=(selected_genre_tracks_df["popularity"].clip(upper=99) // 10 * 10).astype(int))
    _dist = _bins.groupby("band").size().reset_index(name="tracks")
    _dist["band_label"] = _dist["band"].astype(str) + "-" + (_dist["band"] + 9).astype(str)
    genre_popularity_distribution_chart = (
        alt.Chart(_dist)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("band_label:O", title="Popularity band", sort=_dist["band_label"].tolist(), axis=alt.Axis(labelAngle=0)),
            y=alt.Y("tracks:Q", title="Tracks"),
            color=alt.Color("band:Q", scale=alt.Scale(scheme="purplered"), legend=None),
            tooltip=[alt.Tooltip("band_label:N", title="Band"), alt.Tooltip("tracks:Q", title="Tracks")],
        )
        .properties(title=f"How {genre_selector.value} tracks are spread across popularity")
    )
    genre_popularity_distribution_chart

@app.cell(cell_id='QMAnizO-', layout=(12, 16, 12, 8), hide_code=True)
def _():
    _era = selected_genre_tracks_df.dropna(subset=["release_year"]).copy()
    _era["decade"] = (_era["release_year"].astype(int) // 10 * 10)
    _era = _era[_era["decade"] >= 1950].groupby("decade").agg(tracks=("track_id", "count"), avg_popularity=("popularity", "mean")).reset_index()
    _era["decade_label"] = _era["decade"].astype(str) + "s"
    genre_era_chart = (
        alt.Chart(_era)
        .mark_area(line=True, point=True, opacity=0.3, color="#b3306b")
        .encode(
            x=alt.X("decade:Q", title="Release decade", axis=alt.Axis(format="d", tickMinStep=10)),
            y=alt.Y("avg_popularity:Q", title="Average popularity"),
            tooltip=[alt.Tooltip("decade_label:N", title="Decade"), alt.Tooltip("tracks:Q", title="Tracks"),
                     alt.Tooltip("avg_popularity:Q", title="Avg popularity", format=".1f")],
        )
        .properties(title=f"Which eras of {genre_selector.value} people still stream")
    )
    genre_era_chart

@app.cell(cell_id='EzRUgNX0', layout=(0, 24, 24, 9), hide_code=True)
def _():
    _land = genre_popularity_df.head(25).copy()
    _sel_row = genre_popularity_df[genre_popularity_df["genre"] == genre_selector.value]
    if genre_selector.value not in set(_land["genre"]):
        _land = pd.concat([_land, _sel_row])
    _land["selected"] = _land["genre"].eq(genre_selector.value).map({True: "Selected", False: "Other"})
    genre_landscape_chart = (
        alt.Chart(_land)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("genre:N", sort="-y", title=None, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("avg_popularity:Q", title="Avg track popularity"),
            color=alt.Color("selected:N", legend=None, scale=alt.Scale(domain=["Selected", "Other"], range=["#b3306b", "#cfc8e8"])),
            tooltip=[alt.Tooltip("genre:N", title="Genre"), alt.Tooltip("avg_popularity:Q", title="Avg popularity"),
                     alt.Tooltip("top_track:N", title="Top track"), alt.Tooltip("hit_share_pct:Q", title="% tracks 70+")],
        )
        .properties(title="Genre leaderboard: top 25 genres, selected genre highlighted")
    )
    genre_landscape_chart


app.run()

