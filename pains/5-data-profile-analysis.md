# 5. Data profile analysis

Integrate the query results from case 4 into this report:

`db | schema | table | total_rows | unique_rows | duplicates | pk_tested | pk_uniqueness | pct_nulls_pk | is_valid_pk | nulls_pk_con`

- `duplicates` is true if `total_rows = unique_rows`.
- `pct_nulls_pk = Round(100 * sum(nulls in all pks) / (unique_rows * length[pks]), 2)` and a `%` sign. This is the percentage of nulls in the primary keys.
- `is_valid_pk` is true if `unique_rows = pk_uniqueness`. Keep this comparison. When `unique_rows` differs from `total_rows`, that is the duplicates finding above, handled on its own, and it does not change `is_valid_pk`.
- `nulls_pk_con` concatenates the null percentage of each primary-key attribute, for example `att1: 4% | att2: 2%`, ordered from greater to lower.

## Within: column variations

For tables where `is_valid_pk` is false, find which other columns generate variations. `att1`, `att2`, and the rest are every column not flagged as a primary key. Group by the primary keys.

```sql
WITH [table]_group_variations AS (
    SELECT
        pk1,
        pk2,
        COUNT(DISTINCT COALESCE(att1, 'null')) = 1 AS att1,
        COUNT(DISTINCT COALESCE(att2, 'null')) = 1 AS att2
    FROM table
    GROUP BY pk1, pk2
),
[table]_filter_variations AS (
    SELECT
        boolean_agg(att1) AS att1, -- one row: true only if every grouped value is true
        boolean_agg(att2) AS att2
    FROM [table]_group_variations
),
[table]_pivoted_variations AS (
    SELECT 'table' AS table_name, 'att1' AS column_name, att1 AS is_variable
    FROM [table]_filter_variations
    UNION ALL
    SELECT 'table' AS table_name, 'att2' AS column_name, att2 AS is_variable
    FROM [table]_filter_variations
)
SELECT * FROM [table]_pivoted_variations;
```

Repeat for the other tables in the same model. Save the compiled file to `./output/[model_name]/variations_sql/`. The SQL follows the provider chosen on the model.

## Relationships

Called from the Relationships category in the menu as Relationships profile analysis. It gives two outputs per relationship:

1. The raw data from case 4: `joined_keys | result | t1_rows | t2_rows | kind_of_join`, one row per key.
2. The measurement: collapse that high-granular table into its categories.

```sql
SELECT
    result,
    kind_of_join,
    COUNT(*) AS keys,
    SUM(t1_rows) AS t1_rows,
    SUM(t2_rows) AS t2_rows
FROM raw
GROUP BY result, kind_of_join;
```

This gives at most six rows per relationship: the four kinds of join for `match`, plus `missing dimension` and `unused dimension`. The kind of join reads from the left table to the right one (t1 to t2): one t1 row meeting many t2 rows is one to many, and many t1 rows meeting one t2 row is many to one. With the example from case 3:

```
result            | kind_of_join | keys | t1_rows | t2_rows
match             | one to one   |    1 |       1 |       1
match             | one to many  |    1 |       1 |       3
match             | many to one  |    1 |      40 |       1
match             | many to many |    1 |      40 |       3
missing dimension |              |    2 |       3 |       0
unused dimension  |              |    2 |       0 |       2
```

The goal is to set a numeric value to a relation from those counts, for example 99% of the fact rows join one to many.
