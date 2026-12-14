import streamlit as st

from data_profiler.app_support import require_catalog, select_model, setup_page
from data_profiler.catalog.details import list_details, model_tables
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.profiling import DEFAULT_BATCH_SIZE, write_profile_sql

setup_page("3. Data profiling")
st.caption("Total rows, unique rows, key uniqueness, and nulls in the key, for every table of a model.")
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

try:
    dialect = get_dialect(model.sql_provider)
except UnsupportedProviderError as error:
    st.error(str(error))
    st.stop()

tables = model_tables(list_details(catalog, model.data_model_id))
if not tables:
    st.info("This model has no active columns.")
    st.stop()

mode = st.radio(
    "Mode",
    ["not_safe", "safe"],
    format_func=lambda value: {
        "not_safe": "Not safe: exact, uses SELECT DISTINCT *",
        "safe": "Safe: hashes rows and keys, for large tables",
    }[value],
)
batch_size = st.number_input("Tables per file", min_value=1, value=DEFAULT_BATCH_SIZE, step=1)
st.write(f"{len(tables)} tables, language {dialect.label}.")

if st.button("Generate SQL", type="primary"):
    result = write_profile_sql(model.model_name, model.sql_provider, mode, tables, int(batch_size))
    st.success(f"Wrote {len(result.files)} file(s) to `{result.folder}`.")
    if result.removed:
        st.write("Removed outdated files: " + ", ".join(path.name for path in result.removed))
    if result.tables_without_keys:
        st.warning(
            "Without key (only total and unique rows): " + ", ".join(result.tables_without_keys)
        )
    for path in result.files:
        with st.expander(path.name):
            st.code(path.read_text(encoding="utf-8"), language="sql")
