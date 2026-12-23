---
name: Visual Playbook
description: How notebooks on the sample datasets should look — chart-first layout, one striking hero chart per question, and tested Altair recipes for the common question shapes. Apply to every notebook on this datasource.
context: always
---

# Visual Playbook

People open these notebooks to be impressed in seconds. Lead with one
striking chart that answers the question at a glance, then a short summary.

## Layout

1. Title cell: the question as a headline, plus one line of setup.
2. Query cell(s) with `output=False`. Do not display raw dataframes unless
   the list itself is the answer; then show at most one table, top 10 rows.
3. Hero chart: the single most telling view, with a title that states the
   finding ("Richer countries stream sadder music"), not the metric.
4. Optional second chart only if it adds a different angle (not the same
   chart split by gender — use color for that).
5. Summary cell: 2-4 bullets with the headline numbers, computed from the
   dataframes (never typed in by hand), plus one caveat.

Even a single-number answer gets a chart that gives it context (a trend,
a comparison, or the distribution it sits in).

## Chart rules

- Aggregate in SQL first. Altair refuses more than 5,000 rows, so bin or
  group before charting (e.g. a heatmap of pre-binned counts, not raw rows).
- Pick the shape that tells the story: trajectory → `mark_line(point=True)`;
  ranking → horizontal `mark_bar` sorted by value; relationship →
  `mark_circle` bubbles with size and color; two-way pattern → `mark_rect`
  heatmap; dose-response → `mark_area(line=True, point=True)`.
- Use color for the second dimension (gender, continent, show) instead of
  making several near-identical charts.
- Rich tooltips on every chart; label axes in plain language with units.
- Log scales for skewed values (match rates, GDP); `zero=False` when the
  interesting range is narrow.

## Recipes for the headline questions

Who gets matches — every user as a bubble, pickiness vs match rate:

```python
match_odds_chart = (
    alt.Chart(dating_users_df)  # gender, job_category, right_swipe_pct, match_rate_pct, matches; WHERE match_rate_pct > 0
    .mark_circle(opacity=0.6)
    .encode(
        x=alt.X("right_swipe_pct:Q", title="Right swipes (% of all swipes) → less picky"),
        y=alt.Y("match_rate_pct:Q", title="Match rate (%, log scale)", scale=alt.Scale(type="log")),
        color=alt.Color("gender:N", title=None),
        size=alt.Size("matches:Q", title="Matches", scale=alt.Scale(range=[10, 400])),
        tooltip=["gender", "job_category", "right_swipe_pct", "match_rate_pct", "matches"],
    )
    .properties(title="The pickier you are, the better your odds")
)
```

TV shows that fell off — the season-by-season cliff of the worst six
(select the 6 series with the most negative season change, then chart all
their seasons):

```python
season_cliff_chart = (
    alt.Chart(season_ratings_df)  # title, season_number, season_rating
    .mark_line(point=True, strokeWidth=3)
    .encode(
        x=alt.X("season_number:O", title="Season"),
        y=alt.Y("season_rating:Q", title="Avg episode rating", scale=alt.Scale(zero=False)),
        color=alt.Color("title:N", title=None),
        tooltip=["title", "season_number", "season_rating"],
    )
    .properties(title="The cliff: season ratings of the shows that fell off hardest")
)
```

Country relationships — bubbles sized by population:

```python
mood_vs_wealth_chart = (
    alt.Chart(chart_mood_df)  # country, continent, chart_happiness, gdp_per_capita, population
    .mark_circle(opacity=0.75, stroke="white", strokeWidth=1)
    .encode(
        x=alt.X("gdp_per_capita:Q", title="GDP per person (PPP $)",
                scale=alt.Scale(type="log", nice=False), axis=alt.Axis(format="$~s")),
        y=alt.Y("chart_happiness:Q", title="How happy the charts sound (valence)", scale=alt.Scale(zero=False)),
        size=alt.Size("population:Q", scale=alt.Scale(type="sqrt", range=[60, 900]), legend=None),
        color=alt.Color("continent:N", title=None),
        tooltip=["country", "chart_happiness", "gdp_per_capita"],
    )
    .properties(title="Richer countries stream sadder music")
)
```

Dose-response — explicit share rising with popularity (group popularity
into bands of 10 in SQL):

```python
explicit_curve_chart = (
    alt.Chart(explicit_by_popularity_df)  # popularity_band, tracks, explicit_pct
    .mark_area(line=True, point=True, opacity=0.35)
    .encode(
        x=alt.X("popularity_band:Q", title="Popularity score (0-100)"),
        y=alt.Y("explicit_pct:Q", title="Explicit tracks (%)"),
        tooltip=["popularity_band", "tracks", "explicit_pct"],
    )
    .properties(title="The more popular the song, the more likely it's explicit")
)
```

Two-way pattern — heatmap of pre-binned shares (each column sums to 100%):

```python
runtime_rating_heatmap = (
    alt.Chart(runtime_rating_df)  # runtime_band, rating_band, pct_of_band, movies
    .mark_rect(cornerRadius=3)
    .encode(
        x=alt.X("runtime_band:O", title="Runtime (minutes)"),
        y=alt.Y("rating_band:O", title="Audience rating", sort="descending"),
        color=alt.Color("pct_of_band:Q", title="% of movies", scale=alt.Scale(scheme="magma", reverse=True)),
        tooltip=["runtime_band", "rating_band", "pct_of_band", "movies"],
    )
    .properties(title="Longer movies drift up the ratings")
)
```

Gaps and differences — diverging bars around zero, one bar per group:

```python
gap_chart = (
    alt.Chart(gap_df)  # trait, gender, gap_pct_points
    .mark_bar(cornerRadiusEnd=4)
    .encode(
        y=alt.Y("trait:N", sort="-x", title=None),
        x=alt.X("gap_pct_points:Q", title="Matters more (+) or less (−) than people admit"),
        color=alt.Color("gender:N", title=None),
        yOffset="gender:N",
        tooltip=["gender", "trait", "gap_pct_points"],
    )
    .properties(title="What people underrate when they say what they want")
)
```
