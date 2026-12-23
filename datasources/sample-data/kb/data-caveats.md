---
name: Sample Data Caveats
description: Known quirks and coverage gaps in each sample dataset — skews, NULL meanings, partial coverage and time ranges. Check before making strong claims or when a result looks surprising.
context: reference
---

# Sample Data Caveats

## dating_app
- 1,059 men vs 150 women; women's match rates are far higher (median around
  40% vs 2%). Always split or normalise by gender.
- Job groups are mostly men (e.g. Software & Data), so a group can look bad
  just because of its gender mix. Compare within gender.
- Totals are lifetime per user; there is no time series of swipes.
- `country` and `city` are 40% NULL; `job_title` 65% NULL.
- 19% of users have NULL rates because they never swiped right.

## speed_dating
- Graduate students in New York, 2002-2004: not representative of everyone.
- Each date appears twice (once from each side). Count matches with
  `WHERE participant_id < partner_id` to avoid double counting pairs.
- Follow-up columns are 52% NULL (no response).

## movies
- Only titles with 1,000+ votes, so it is skewed to well-known titles.
- `directors` for TV series includes every episode director.
- `cast_crew` holds top-billed people only (about 19 per title).

## movie_reviews
- 610 enthusiasts, mostly rating films from 1990-2015; 599 movies have no
  match in `movies.titles`.

## music
- `popularity` is a snapshot from 2021-2022 and favours recent hits.
- ~13.5k chart-only tracks have no audio features or release year.
- `album_name` is mostly NULL; `track_genres` covers only ~90k tracks.
- Charts are top 50 per week by streams, 2017-2021, 68 countries + Global.

## demographics
- Coverage differs by indicator: GDP to 2022, life expectancy and fertility to
  2023, happiness 2011-2025 for 176 countries, internet use to 2025.
- GDP per capita is in 2011 international dollars (PPP); early-1990s values
  for some Gulf states are distorted.
- Population before 1800 is a rough historical estimate.
