import streamlit as st

from data_profiler.app_support import (
    QUERY_ODBC_CONNECTION_KEY,
    pick_odbc_connection,
    require_catalog,
    select_model,
    setup_page,
)
from data_profiler.catalog.relations import list_links
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.relationships import model_relationships, relationship_result_path
from data_profiler.relationships.analysis import (
    RelationshipAnalysisError,
    create_report,
    load_report,
    read_raw,
    report_path,
    summarize,
)

setup_page("5. Relationships profile analysis")
st.caption(
    "Collapses each relationship's keys by result and kind of join. t1 is the fact table, "
    "t2 the dimension. Kind of join reads from the left table to the right: one to many means "
    "one t1 row meets many t2 rows."
)
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

try:
    get_dialect(model.sql_provider)
except UnsupportedProviderError as error:
    st.error(str(error))
    st.stop()

selected_connection = pick_odbc_connection(
    catalog,
    model.sql_provider,
    key=QUERY_ODBC_CONNECTION_KEY,
    label="ODBC connection",
    help="Build the report from this connection’s query result CSVs.",
)
connection_id = selected_connection.connection_id

relationships = model_relationships(list_links(catalog, model.data_model_id))
if not relationships:
    st.info("This model has no relationships yet. Set them in 3. Data model.")
    st.stop()

COLUMN_HELP = {
    "keys": st.column_config.NumberColumn("keys", help="Distinct keys in the group."),
    "t1_rows": st.column_config.NumberColumn("t1_rows", help="Fact rows holding those keys."),
    "t2_rows": st.column_config.NumberColumn("t2_rows", help="Dimension rows holding those keys."),
    "pct_keys": st.column_config.TextColumn("pct_keys", help="Share of the relationship's keys."),
    "pct_t1_rows": st.column_config.TextColumn("pct_t1_rows", help="Share of the relationship's fact rows."),
}

st.subheader("Report")
if st.button("Build report", type="primary"):
    try:
        report = create_report(
            model.model_name,
            model.sql_provider,
            relationships,
            connection_id=connection_id,
        )
    except RelationshipAnalysisError as error:
        st.error(str(error))
    else:
        saved_path = report_path(model.model_name, connection_id=connection_id)
        st.success(
            f"Built from {len(report.sources)} CSV file(s), saved to `{saved_path}`."
        )
        if report.missing:
            st.warning("No result for: " + ", ".join(report.missing))

saved = load_report(model.model_name, connection_id=connection_id)
if saved is None:
    st.info("No report yet.")
else:
    st.dataframe(saved, hide_index=True, column_config=COLUMN_HELP)

st.subheader("One relationship")
labels = {relationship.label: relationship for relationship in relationships}
relationship = labels[st.selectbox("Relationship", list(labels))]
path = relationship_result_path(
    model.model_name,
    model.sql_provider,
    relationship,
    connection_id=connection_id,
)
if not path.exists():
    st.info("No result for this relationship. Run its SQL in 4. Query generated SQL first.")
    st.stop()

try:
    raw = read_raw(path)
except RelationshipAnalysisError as error:
    st.error(str(error))
    st.stop()

st.markdown("**Summary**")
st.dataframe(summarize(raw), hide_index=True, column_config=COLUMN_HELP)
st.markdown(f"**Raw data**: {len(raw):,} key(s) from `{path.name}`")
st.dataframe(raw, hide_index=True)
