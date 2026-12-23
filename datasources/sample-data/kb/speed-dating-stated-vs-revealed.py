# name: Speed Dating — What People Say vs What They Choose
# description: Notebook-ready analysis comparing what speed daters say they want in a partner (points out of 100) with what actually predicts them saying yes on a date. Produces a side-by-side table, a chart of the gap by gender, and a summary. Use for "do people go for what they say they want" or "what makes someone say yes".
# context: reference

# Stated preference: participants.looks_for_* — each person splits 100 points
# across six traits before the event.
# Revealed preference: how strongly each trait rating (dates.rated_*) correlates
# with said_yes on the actual dates.
# The headline: men and women both say attractiveness matters less than it does;
# women in particular under-state it.

import altair as alt
import code_execution_environment as cee
import pandas as pd

stated_preferences_df = cee.sql(
    """
    SELECT gender,
           AVG(looks_for_attractive)       AS attractive,
           AVG(looks_for_fun)              AS fun,
           AVG(looks_for_shared_interests) AS shared_interests,
           AVG(looks_for_intelligent)      AS intelligent,
           AVG(looks_for_sincere)          AS sincere,
           AVG(looks_for_ambitious)        AS ambitious
    FROM speed_dating.participants
    GROUP BY gender
    """,
    datasource="sample-data",
    output=False,
)

revealed_preferences_df = cee.sql(
    """
    SELECT p.gender,
           CORR(d.rated_attractive, d.said_yes::int)       AS attractive,
           CORR(d.rated_fun, d.said_yes::int)              AS fun,
           CORR(d.rated_shared_interests, d.said_yes::int) AS shared_interests,
           CORR(d.rated_intelligent, d.said_yes::int)      AS intelligent,
           CORR(d.rated_sincere, d.said_yes::int)          AS sincere,
           CORR(d.rated_ambitious, d.said_yes::int)        AS ambitious
    FROM speed_dating.dates d
    JOIN speed_dating.participants p ON p.participant_id = d.participant_id
    GROUP BY p.gender
    """,
    datasource="sample-data",
    output=False,
)

# Put both on the same footing: share of total "importance" per trait (sums to 100%)
_stated = stated_preferences_df.melt("gender", var_name="trait", value_name="weight")
_stated["kind"] = "Says they want"
_revealed = revealed_preferences_df.melt("gender", var_name="trait", value_name="weight")
_revealed["kind"] = "Actually chooses"
preference_gap_df = pd.concat([_stated, _revealed])
preference_gap_df["share_pct"] = (
    100 * preference_gap_df.weight
    / preference_gap_df.groupby(["gender", "kind"]).weight.transform("sum")
).round(1)

# Positive gap = the trait matters more in practice than people admit
preference_gap_by_trait_df = (
    preference_gap_df.pivot_table(index=["gender", "trait"], columns="kind", values="share_pct")
    .assign(gap_pct_points=lambda d: (d["Actually chooses"] - d["Says they want"]).round(1))
    .reset_index()
)

preference_gap_chart = (
    alt.Chart(preference_gap_by_trait_df)
    .mark_bar()
    .encode(
        x=alt.X("trait:N", sort="-y", title=None),
        y=alt.Y("gap_pct_points:Q", title="Actually chooses minus says (pct points)"),
        color=alt.Color("gender:N", title=None),
        xOffset="gender:N",
        tooltip=["gender", "trait", "Says they want", "Actually chooses", "gap_pct_points"],
    )
    .properties(title="What speed daters underrate when they say what they want")
)
preference_gap_chart
