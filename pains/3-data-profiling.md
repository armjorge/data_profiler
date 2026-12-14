# 3. Data profiling

This part is called from the streamlit app view Data profiling. Where it can set mode safe or not safe. 
Users confirm entity integrity of the tables. They run:

- total rows
- pk uniqueness
- duplicates
- $ nulls in the pk

They do this by hand today. Derive the SQL from the model in case 2 whenever required.

Not safe mode:

```sql
SELECT COUNT(*) FROM table; -- total rows
SELECT COUNT(*) FROM (SELECT DISTINCT [concat attributes pk = true] FROM table); -- pk uniqueness
SELECT COUNT(*) FROM (SELECT DISTINCT * FROM table); -- duplicates
SELECT 'not nulls [pk1]', COUNT(*) FROM (SELECT DISTINCT pk1 FROM table)
UNION ALL
SELECT 'not nulls [pk2]', COUNT(pk2) FROM (SELECT DISTINCT pk2 FROM table);
-- and so on
```

Some large tables cannot take `DISTINCT *`. For those, a safe mode returns an approximate answer of the same kind, optimizing with `COALESCE` and similar.

The model already has a SQL provider. The SQL adapts to that provider: Snowflake, MotherDuck, and the others named on the model.

Write the files to `./output/[model_name]/data_profile_sql/`. Name each file from a hash of the primary keys, so the same key does not produce a duplicate name, and include the SQL provider. Split the SQL into batches so it stays performant.

## Relationships

This part is called from the streamlit app view Relationships, its own category in the menu. It uses the relationships set in case 2.

If we have a relationship between two tables, then we have a pile of keys that serve as the join between the two. The fact table `t1` is the one pointing (`fk1, fk2`); the dimension `t2` is the one referenced (`pk1, pk2`).

Joining the keys of each side gives the pile and tells, for each key, whether the join is actually joining it. A null never joins: each null is coalesced as `null_t1` in the fact and `null_t2` in the dimension. Those strings never join each other, and they leave a count of these cases.

Each side also counts its rows per key. For a matching key, those counts give the kind of join.

```sql
WITH t1_keys AS (
    SELECT
        COALESCE(CAST(fk1 AS VARCHAR), 'null_t1') AS k1,
        COALESCE(CAST(fk2 AS VARCHAR), 'null_t1') AS k2,
        COUNT(*) AS t1_rows
    FROM fact_table
    GROUP BY 1, 2
),
t2_keys AS (
    SELECT
        COALESCE(CAST(pk1 AS VARCHAR), 'null_t2') AS k1,
        COALESCE(CAST(pk2 AS VARCHAR), 'null_t2') AS k2,
        COUNT(*) AS t2_rows
    FROM dimension_table
    GROUP BY 1, 2
)
SELECT
    COALESCE(t1.k1, t2.k1) || '-' || COALESCE(t1.k2, t2.k2) AS joined_keys,
    CASE
        WHEN t1.k1 IS NOT NULL AND t2.k1 IS NOT NULL THEN 'match'
        WHEN t1.k1 IS NOT NULL THEN 'missing dimension'
        ELSE 'unused dimension'
    END AS result,
    COALESCE(t1.t1_rows, 0) AS t1_rows,
    COALESCE(t2.t2_rows, 0) AS t2_rows,
    CASE
        WHEN t1.k1 IS NULL OR t2.k1 IS NULL THEN NULL
        WHEN t1.t1_rows = 1 AND t2.t2_rows = 1 THEN 'one to one'
        WHEN t2.t2_rows = 1 THEN 'one to many'
        WHEN t1.t1_rows = 1 THEN 'many to one'
        ELSE 'many to many'
    END AS kind_of_join
FROM t1_keys t1
FULL OUTER JOIN t2_keys t2
    ON t1.k1 = t2.k1 AND t1.k2 = t2.k2;
```

The raw result has one row per key:

```
joined_keys | result            | t1_rows | t2_rows | kind_of_join
1-01        | match             |       1 |       1 | one to one    -- one row meets one row
1-02        | match             |      40 |       1 | one to many   -- many facts point to one dimension row
1-03        | match             |       1 |       3 | many to one   -- the dimension repeats the key; joining duplicates facts
1-04        | match             |      40 |       3 | many to many  -- the join multiplies 40 x 3 = 120 rows
1-05        | missing dimension |       2 |       0 |               -- appears in the fact table but not in the dimension
1-06        | unused dimension  |       0 |       1 |               -- appears only in the dimension; no fact contains it
null_t1-07  | missing dimension |       1 |       0 |               -- a null in the fact key never joins
null_t2-07  | unused dimension  |       0 |       1 |               -- a null in the dimension key never joins
```

The SQL gives that raw. Counting happens in case 5.

The SQL names the kind of join from the dimension's side. The analysis in case 5 reads it from the left table to the right one (t1 to t2): one t1 row meeting many t2 rows is one to many. So in the analysis `1-02` (40, 1) shows as many to one and `1-03` (1, 3) as one to many. The CSV keeps the SQL's label.

Write the files to `./output/[model_name]/relationships_sql/`, one relationship per query, same naming and batching as above. The SQL follows the provider chosen on the model.
