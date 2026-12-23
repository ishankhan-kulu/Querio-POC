# name: Chart Mood vs Country Wealth
# description: Notebook-ready cross-dataset analysis joining weekly music charts to country demographics — do richer (or happier) countries stream sadder music? Computes average chart valence per country, joins GDP per capita and happiness, charts it and reports the correlation. Use for any "music by country" or "music vs wealth/happiness" question.
# context: reference

# valence = musical positiveness (1 = happy, 0 = sad), averaged over every
# top-50 chart entry for the country 2017-2021.
# Known result: correlation with GDP per capita is about -0.44. Latin American
# charts are the happiest (Brazil, Uruguay, Peru); Taiwan, Indonesia and
# Hong Kong the saddest.

import altair as alt
import code_execution_environment as cee

chart_mood_by_country_df = cee.sql(
    """
    WITH mood AS (
        SELECT w.country, AVG(t.valence) AS chart_happiness
        FROM music.weekly_charts w
        JOIN music.tracks t ON t.track_id = w.track_id
        WHERE w.country IS NOT NULL
          AND t.valence IS NOT NULL
        GROUP BY 1
    )
    SELECT m.country,
           c.continent,
           ROUND(m.chart_happiness, 3) AS chart_happiness,
           ROUND(s.gdp_per_capita)     AS gdp_per_capita,
           s.population,
           s.happiness_score
    FROM mood m
    JOIN demographics.countries c ON c.country = m.country
    JOIN demographics.country_stats s
           ON s.country = m.country AND s.year = 2018
    ORDER BY chart_happiness DESC
    """,
    datasource="sample-data",
    output=False,
)

mood_vs_wealth_chart = (
    alt.Chart(chart_mood_by_country_df)
    .mark_circle(opacity=0.75, stroke="white", strokeWidth=1)
    .encode(
        x=alt.X("gdp_per_capita:Q", title="GDP per person (2018, PPP $)",
                scale=alt.Scale(type="log", nice=False), axis=alt.Axis(format="$~s")),
        y=alt.Y("chart_happiness:Q", title="How happy the charts sound (valence)", scale=alt.Scale(zero=False)),
        size=alt.Size("population:Q", scale=alt.Scale(type="sqrt", range=[60, 900]), legend=None),
        color=alt.Color("continent:N", title=None),
        tooltip=["country", "chart_happiness", "gdp_per_capita", "happiness_score"],
    )
    .properties(title="Richer countries stream sadder music")
)
mood_vs_wealth_chart

# Summary cell: compute the headline numbers from the dataframe
wealth_mood_corr = chart_mood_by_country_df.gdp_per_capita.corr(chart_mood_by_country_df.chart_happiness)
_happiest = chart_mood_by_country_df.nlargest(3, "chart_happiness").country.tolist()
_saddest = chart_mood_by_country_df.nsmallest(3, "chart_happiness").country.tolist()
cee.md(
    f"## Takeaways\n\n"
    f"- Correlation between wealth and chart happiness: **{wealth_mood_corr:.2f}**.\n"
    f"- Happiest charts: **{', '.join(_happiest)}**. Saddest: **{', '.join(_saddest)}**.\n"
    f"- Valence is an audio-model score for musical positivity, averaged over top-50 chart entries 2017-2021."
)
