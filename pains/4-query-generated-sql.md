# 4. Query the generated SQL

Offer to run the SQL from case 3. The first path is ODBC drivers.

Save the results to `./output/[model_name]/data_profile_odbc_[safe or not_safe]/`. Each CSV uses the same name as the SQL file that produced it.

## Relationships analysis

Called from the Relationships category in the menu. Offer to run the relationships SQL from case 3 the same way, through ODBC.

Save the results to `./output/[model_name]/relationships_odbc/`. Each CSV uses the same name as the SQL file that produced it, and holds the raw `joined_keys | result | t1_rows | t2_rows | kind_of_join` rows.
