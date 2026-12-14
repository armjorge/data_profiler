/openspec-explore 
Is quite simple. 
We have users that repeat this hundreds of times

- Business case 1: address a simple checks  
The user have a table and the keys to test, he should be able to get this sql compiled: 

```
SELECT 'Total rows' as metric_name, COUNT(*) as metric_value FROM table
UNION ALL 
SELECT 'Unique rows' as metric_name, COUNT(*) as metric_value  FROM (SELECT DISTINCT * FROM table) 
UNION ALL
SELECT 'a given pks' as metric_name, COUNT(*) as metric_value  FROM (SELECT DISTINCT at1, at2 FROM table);
```

-- Business case 2: Set a model 
The user currently uses excel to store this: 

table: db_modeling.schema_modeling.data_model_details
table --it can either contain the full path as columns like database | schema |  or include it as part of the table. 
, column_name
, column_description 
, column_type
, is_pk -- either True or False
, is_fk -- either True or False
, reference_table -- in case fk true, we expect it to be a valid table
, reference_column -- in case fk true, we expect it to be a valid column of the table
,data_model_id

Instead of excel, we propose a streamlit app to fill this, adding:
,is_active
,load_date --gmt-6
,data_model_id

The first step is create a model and assign a name, 
then allow the user to download a xlsx template to drop the column name and details there. 
We expect at least table and column_name, the rest of the fields can continue to foll inside the app. 
Select the model, then diplay the details and allow to fill existing attributes in bulk or within the app. 

db_modeling.schema_modeling.data_model_name
data_model_id
,model_name
,sql_provider --values: snowflake, duckdb, postgresql, redshift. 


And each time that the user change a field, instead of delete the old one, flag is_active = false 

As part of this, we can generate it in duck_db base 
the user can edit if the database is local or motherduck remote

- Business case 3 : Data profiling
The users constantly need to confirm the entity integrity of the tables. So they use to run this: 
total rows
pk uniqueness 
duplicates 
null's in pk

-- not safe mode
SELECT COUNT(*) FROM table; --total rows
SELECT COUNT(*) FROM (SELECT DISTINCT [concat attributes pk = true] from  table) ; -- pk uniqueness
SELECT COUNT(*) FROM  (SELECT DISTINCT * FROM table) ; -- duplicates 
SELECT 'not nulls [pk1'], count(*) from (SELECT DISTINCT pk1 FROM table) 
UNION ALL
SELECT 'not nulls [pk2'], count(pk2) from (SELECT DISTINCT pk2 FROM table) ;
And so on. 
The user currently does it manually, lets derive this sql code from the previous schema whenever required. 

There's special big tables that don't resist the distinct *
for those cases, add a safe mode that uses similar code to get approximate answer, like optimizing using coalesce and etc. 
Importan to mention, the user already linked a sql provider, the code should adapt to each, like for snowflake, for motherduck, etc. 
./output/[model_nam]/ data_profile_sql / the sql are expected to have a name derived from sha the pk's in order to avoid duplicates and the sql provider. We need to split for a batches of sql's to keep it performing. 


- Business case 4: Query the generated sql 
There'll be many cases where we'll need to offer to query the sql that we generate. This should be through odbc drivers initially. 
we need to save the results to : 
./output/[model_name]/ data_profile_odbc_[mode safe or not_safe] / the csv are expected to have the same name of the sql files


- Business case 5: Data profile Analysis 
With the result of each different queriy in the past step, we'll integrate this two repports: 
db | schema | table | total_rows | unique_rows | duplicates | pk_tested | pk_uniqueness | pct_nulls_pk | is_valid_pk | nulls_pk_con | 

duplicates is true if total_rows = unique_rows
pct_nulls_pk = Round(100 * sum(nulls values in all pks) / (unique_rows * lenght[pks]), 2 ) || '%' as simple as this, the percentage of nulls in the pk's, considering 
 is_valid_pk = TRUE if unique_rows = pk_uniqueness
nulls_pk_con is the concatenation of the percentage of nulls per each pk attribute att1: 4% | att2: 2% 
and so on, orginized from greater to lower. 


- Business case 5: within data analysis profile 
For those is_valid_pk = False, 
we need to address what others columns are being generating variations as: 
att1, att2 are the other columns not flagged as pk, all the table columns, we just group by using pk's

with [table]_group_variations as ( 
    SELECT 
    pk1, 
    pk2, 
    ,COUNT(DISTINCT COALESCE(att1, 'null')) = 1 as att1
    ,COUNT(DISTINCT COALESCE(att2, 'null')) = 1 as att2
    FROM table
    GROUP BY pk1, pk2
) 

, [table]_fitler_variations as ( 
    select 
    boolean_agg(att1) as att1 --idea behind: if any element within that column is false, then the row is false. we expect to reduce to one row, if True all the column contains True, if False at least one value within the column was false. 
    ,boolean_agg(att2) as att2 --the same
    FROM group_variations

)

, [table]_pivoted_variations as ( 
    SELECT 
    'table' as table_name
    ,'att1' as column_name
    , att1 as is_variable
    from fitler_variations
    UNION ALL 
     SELECT 
    'table' as table_name
    ,'att2' as column_name
    , att2 as is_variable
    from fitler_variations
)

Select * from final_union; 

And so on for other tables within the same model. 
Save the compiled file to :

./output/[model_nam]/variations_sql

It shall be according to the query lenguage chosen. 


-Business case 5: Relationships
Leave it pending
- Business case 4:  Relationsips analysis 
Leave it pending
- Business case 5: within 
- 

This app solves specific business cases, so I want a folder with dedicated business cases, this is 