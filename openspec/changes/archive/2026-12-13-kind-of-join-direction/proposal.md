# Proposal

## Why

The relationships report reads the kind of join backwards. For `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)`, 323 campaign keys each sit on one campaign row and on many lead rows (323 fact rows, 48,467 dimension rows). The report calls that `many to one`, but a reader goes from the left table to the right one: one campaign row to many lead rows is `one to many`. The SQL follows the pains definition, which names the kind from the dimension's side. The user wants only the report to change, with that logic left as it is.

## What Changes

- In 5. Relationships profile analysis, `kind_of_join` reads from the left (t1) table to the right (t2) table. A matching key with one t1 row and many t2 rows is `one to many`. Many t1 rows and one t2 row is `many to one`. `one to one` and `many to many` stay the same.
- This applies to the model report, the per-relationship summary, the raw rows shown on that page, and the saved `relationships_report.csv`.
- The summary rows keep their order: one to one, one to many, many to one, many to many, then missing dimension and unused dimension.
- **Not changed:** the generated SQL, its `kind_of_join` CASE, the CSVs in `relationships_odbc/`, and the data profiling. A report saved before this change still has the old labels until it is built again.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `relationship-analysis`: the summary and the raw view relabel `kind_of_join` from the left table to the right one. The pains example scenario changes accordingly.

## Impact

- `src/data_profiler/relationships/analysis.py`: relabel when the raw CSV is read.
- `app/pages/5_Relationships_profile_analysis.py`: a caption saying how the kind is read.
- `tests/test_relationships.py` and `tests/test_end_to_end.py`: the expected summaries swap `one to many` and `many to one`. The SQL tests stay as they are.
- `relationship-sql` keeps its kind-of-join requirement, so the CSV and the report now name the same key differently. The design records this.
- `pains/3` and `pains/5` still describe the old reading. They are the user's files and are left for the user to update.
- The `relationship-analysis` main spec only exists once `relationship-profiling` is archived, so that change must be archived first.
