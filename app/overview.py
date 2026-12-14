import streamlit as st

from data_profiler.app_support import current_catalog, setup_page

setup_page("Data profiler")

st.markdown(
    """
Each page solves one business case from `pains/`.

- **1. Simple checks**: compile total rows, unique rows, and distinct keys for one table.
- **2. Catalog connection**: choose a local DuckDB file or MotherDuck for the model catalog.
- **3. Data model**: create models, fill column details from the xlsx template or in the app, and set relationships.
- **4. Model ERD**: the Mermaid entity-relationship diagram of a model, with relationship ends taken from the relationship profiling counts.

**Data profiling**

- **3. Data profiling**: generate safe or not safe entity-integrity SQL from a model.
- **4. Query generated SQL**: run that SQL through ODBC and save one CSV per file.
- **5. Data profile analysis**: build the report and the column-variation SQL.

**Relationships**

- **3. Relationships**: generate one SQL file per relationship of a model, one row per key: match, missing dimension, or unused dimension, and the kind of join.
- **4. Query generated SQL**: run that SQL through ODBC and save one CSV per file.
- **5. Relationships profile analysis**: summarize each relationship by result and kind of join, for example 99% of fact rows join one to many.

Snowflake and DuckDB can generate SQL. PostgreSQL and Redshift can be recorded on a model but cannot generate SQL yet.
"""
)

catalog = current_catalog()
if catalog is None:
    st.info("No catalog connected. Open 2. Catalog connection to choose one.")
else:
    st.success(f"Catalog: {catalog.target.url}")
