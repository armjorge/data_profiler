import streamlit as st

from data_profiler.analysis import (
    AnalysisError,
    create_report,
    invalid_key_tables,
    load_report,
    report_path,
)
from data_profiler.app_support import (
    QUERY_ODBC_CONNECTION_KEY,
    pick_odbc_connection,
    require_catalog,
    select_model,
    setup_page,
)
from data_profiler.catalog.details import list_details, model_tables
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.profiling import write_variation_sql

setup_page("5. Data profile analysis")
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

selected_connection = pick_odbc_connection(
    catalog,
    model.sql_provider,
    key=QUERY_ODBC_CONNECTION_KEY,
    label="ODBC connection",
    help="Build the report from this connection’s query result CSVs.",
)
mode = st.radio("Mode", ["not_safe", "safe"], horizontal=True)
tables = model_tables(list_details(catalog, model.data_model_id))
connection_id = selected_connection.connection_id

COLUMN_HELP = {
    "duplicates": st.column_config.CheckboxColumn(
        "duplicates", help="True when total_rows equals unique_rows, so no row repeats."
    ),
    "is_valid_pk": st.column_config.CheckboxColumn(
        "is_valid_pk", help="True when unique_rows equals pk_uniqueness."
    ),
    "pct_nulls_pk": st.column_config.TextColumn(
        "pct_nulls_pk", help="Nulls in all key columns / (unique_rows x number of keys)."
    ),
    "nulls_pk_con": st.column_config.TextColumn(
        "nulls_pk_con", help="Share of nulls per key column, highest first."
    ),
}

st.subheader("Report")
if st.button("Build report", type="primary"):
    try:
        report = create_report(
            model.model_name, mode, tables, connection_id=connection_id
        )
    except AnalysisError as error:
        st.error(str(error))
    else:
        saved_path = report_path(model.model_name, mode, connection_id=connection_id)
        st.success(f"Built from {len(report.sources)} CSV file(s), saved to `{saved_path}`.")
        if report.missing:
            st.warning("No result for: " + ", ".join(report.missing))

saved = load_report(model.model_name, mode, connection_id=connection_id)
if saved is None:
    st.info("No report for this mode yet.")
else:
    st.dataframe(saved, hide_index=True, column_config=COLUMN_HELP)

st.subheader("Column variations")
st.caption(
    "For tables whose key is not valid: which non-key columns change within the same key. "
    "In the result, is_variable is true when the column has the same value in every key."
)
if st.button("Generate variation SQL"):
    try:
        get_dialect(model.sql_provider)
    except UnsupportedProviderError as error:
        st.error(str(error))
        st.stop()
    if saved is None:
        st.error("Build the report for this mode first.")
        st.stop()
    invalid = invalid_key_tables(saved, tables)
    if not invalid:
        st.success("Every key is valid. No variation SQL needed.")
        st.stop()
    result = write_variation_sql(model.model_name, model.sql_provider, mode, invalid)
    if not result.files:
        st.warning("The tables with an invalid key have no non-key columns to test.")
        st.stop()
    st.success(
        f"Wrote {len(result.files)} file(s) for {len(invalid)} table(s) to `{result.folder}`."
    )
    for path in result.files:
        with st.expander(path.name):
            st.code(path.read_text(encoding="utf-8"), language="sql")
