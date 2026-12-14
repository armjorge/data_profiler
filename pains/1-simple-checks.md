# 1. Simple checks

The user has a table and the keys to test. The result is this SQL, compiled:

```sql
SELECT 'Total rows' as metric_name, COUNT(*) as metric_value FROM table
UNION ALL
SELECT 'Unique rows' as metric_name, COUNT(*) as metric_value FROM (SELECT DISTINCT * FROM table)
UNION ALL
SELECT 'a given pks' as metric_name, COUNT(*) as metric_value FROM (SELECT DISTINCT at1, at2 FROM table);
```
