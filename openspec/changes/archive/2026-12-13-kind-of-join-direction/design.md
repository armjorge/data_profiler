# Design

## Context

The relationship SQL labels a matching key from the dimension's side: `t2_rows = 1` gives `one to many` and `t1_rows = 1` gives `many to one`. That matches the pains text ("many facts point to one dimension row"). A reader goes from the left table of the relationship to the right one, though. On real data (`mkt_campaigns -> mkt_lead`, one campaign row against many lead rows per key), the report said `many to one`, and the user expects `one to many`. The user asked to fix the report and leave the existing logic alone.

`relationships/analysis.py` reads each CSV with `read_raw`. Both the page's raw table and `summarize` use that output, and `summarize` feeds the model report.

## Goals / Non-Goals

**Goals:**
- The report, the per-relationship summary, and the raw table on page 5 name the kind from the left table to the right one.
- The order of the summary rows stays meaningful.

**Non-Goals:**
- No change to the SQL, the `relationship-sql` spec, the ODBC CSVs, the file names, or the data profiling.
- No migration of a previously saved `relationships_report.csv`. Building the report again rewrites it.
- No edits to `pains/`.

## Decisions

### Relabel in `read_raw`
`read_raw` maps `kind_of_join` with `{"one to many": "many to one", "many to one": "one to many"}`. Other values pass through unchanged. Every analysis output starts from `read_raw`, so the summary, the report, and the raw table always agree.

Relabeling only in `summarize` was rejected, because the raw table on the same page would then contradict the summary. Deriving the label again from `t1_rows` and `t2_rows` was also rejected: it would duplicate the SQL's rule in Python, while the swap keeps the SQL as the single source of the classification.

### Order follows the new labels
`ORDER` stays `one to one, one to many, many to one, many to many, missing dimension, unused dimension`. With the new labels, the pains example now lists `1-03` (1, 3) before `1-02` (40, 1).

### Say it on the page
Page 5's caption adds: "Kind of join reads from the left table to the right: one to many means one t1 row meets many t2 rows."

## Risks / Trade-offs

- **The CSV and the report disagree for the same key.** `relationships_odbc/*.csv` keeps the SQL's label while page 5 shows the swapped one. → The page caption states the reading. The CSV is an intermediate file and page 5 is where results are read. Aligning the SQL would be a separate change.
- **Old saved report.** A report built before this change keeps the old labels until "Build report" is pressed again. → Noted in the proposal; it is one click.
- **Pains text.** `pains/3` and `pains/5` still describe the old reading. → The user updates them if they want.
