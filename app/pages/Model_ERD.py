import pandas as pd
import streamlit as st

from data_profiler.analysis import preferred_profile_report
from data_profiler.app_support import (
    ERD_ODBC_CONNECTION_KEY,
    pick_odbc_connection,
    require_catalog,
    select_model,
    setup_page,
)
from data_profiler.catalog.details import list_details
from data_profiler.catalog.filters import FIELDS, OPERATORS, apply_filters, parse_filter_rows
from data_profiler.catalog.relations import list_links
from data_profiler.dialects import UnsupportedProviderError
from data_profiler.erd import (
    ERD_DIRECTION_KEY,
    ERD_DIRECTION_LR,
    ERD_DIRECTION_OPTIONS,
    ERD_SHOW_TYPES_KEY,
    ERD_THEME_BRIGHT,
    ERD_THEME_DARK,
    ERD_THEME_KEY,
    ERD_THEME_OPTIONS,
    NO_MATCH,
    NOT_PROFILED,
    cardinality,
    merge_edges,
    mermaid_direction,
    mermaid_html,
    mermaid_theme_name,
    metrics_from_report,
    render_erd,
    save_erd,
)
from data_profiler.relationships import model_relationships, relationship_result_path
from data_profiler.relationships.analysis import RelationshipAnalysisError, read_raw

ERD_FILTER_KEY = "model_erd_filter_rows"
ERD_FIELDS = [field for field in FIELDS if field != "column"]
OPERATOR_LABELS = {
    "starts_with": "starts with",
    "ends_with": "ends with",
    "contains": "contains",
    "equals": "equals",
}

setup_page("4. Model ERD")
st.caption(
    "Filter by database, schema, or table. Layout, theme, and Show types apply to the "
    "preview and SVG/PNG exports; PK quality marks sit on PK columns."
)
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

details = list_details(catalog, model.data_model_id)
if not details:
    st.info("This model has no columns yet. Add them in 3. Data model.")
    st.stop()

diagram_connection = pick_odbc_connection(
    catalog,
    model.sql_provider,
    key=ERD_ODBC_CONNECTION_KEY,
    label="Diagram ODBC connection",
    help="Profile metrics and relationship cardinalities come from this connection’s results.",
)

relationships = model_relationships(list_links(catalog, model.data_model_id, details))
cardinalities = {}
for relationship in relationships:
    try:
        path = relationship_result_path(
            model.model_name,
            model.sql_provider,
            relationship,
            connection_id=diagram_connection.connection_id,
        )
    except UnsupportedProviderError:
        break
    if not path.exists():
        continue
    try:
        cardinalities[relationship.relationship_id] = cardinality(read_raw(path))
    except RelationshipAnalysisError as error:
        st.warning(f"{relationship.label}: {error}")
edges = merge_edges(relationships, cardinalities)

report = preferred_profile_report(
    model.model_name, connection_id=diagram_connection.connection_id
)
profiles = metrics_from_report(report) if report is not None else {}
all_tables = sorted({row.ref.full_path for row in details}, key=str.lower)
not_profiled_tables = [path for path in all_tables if path not in profiles]
if not profiles:
    st.caption(f"No profile results yet for connection '{diagram_connection.label}'.")

st.subheader("Filter")
st.caption("Rules in the same group are AND; different groups are OR. Leave empty to show all tables.")
st.session_state.setdefault(
    ERD_FILTER_KEY,
    pd.DataFrame([{"group": 1, "field": "table", "operator": "starts_with", "value": ""}]),
)
filter_frame = st.data_editor(
    st.session_state[ERD_FILTER_KEY],
    num_rows="dynamic",
    hide_index=True,
    column_config={
        "group": st.column_config.NumberColumn("group", min_value=1, step=1, help="Same group = AND"),
        "field": st.column_config.SelectboxColumn("field", options=ERD_FIELDS),
        "operator": st.column_config.SelectboxColumn(
            "operator",
            options=list(OPERATORS),
            format_func=lambda value: OPERATOR_LABELS.get(value, value),
        ),
        "value": st.column_config.TextColumn("value"),
    },
    key=f"erd_filter_editor_{model.data_model_id}",
)
st.session_state[ERD_FILTER_KEY] = filter_frame
filter_groups, filter_errors = parse_filter_rows(filter_frame.to_dict("records"))
for message in filter_errors:
    st.warning(f"Ignored filter row: {message}")
visible = apply_filters(details, filter_groups)
tables = {row.ref.full_path for row in visible}
st.caption(f"Showing {len(tables)} of {len(all_tables)} tables.")
if not tables:
    st.info("Nothing to draw. Adjust the filter to show tables.")
    st.stop()

row1 = st.columns(4)
keys_only = row1[0].toggle("Keys only", help="Show only PK and FK columns.")
st.session_state.setdefault(ERD_SHOW_TYPES_KEY, False)
show_types = row1[1].toggle(
    "Show types",
    key=ERD_SHOW_TYPES_KEY,
    persist_state="session",
    help="Include warehouse column types on attributes.",
)
st.session_state.setdefault(ERD_DIRECTION_KEY, ERD_DIRECTION_LR)
erd_direction = row1[2].segmented_control(
    "Layout",
    options=list(ERD_DIRECTION_OPTIONS),
    key=ERD_DIRECTION_KEY,
    persist_state="session",
    help="Top–Bottom or Left–Right Mermaid layout.",
)
height = row1[3].number_input("Diagram height", min_value=200, value=700, step=100)

streamlit_dark = getattr(getattr(st.context, "theme", None), "type", None) == "dark"
st.session_state.setdefault(
    ERD_THEME_KEY,
    ERD_THEME_DARK if streamlit_dark else ERD_THEME_BRIGHT,
)
erd_theme = st.segmented_control(
    "Theme",
    options=list(ERD_THEME_OPTIONS),
    key=ERD_THEME_KEY,
    persist_state="session",
    help="Bright or Dark for the preview and SVG/PNG downloads.",
)

direction = mermaid_direction(erd_direction or st.session_state[ERD_DIRECTION_KEY])
text = render_erd(
    details,
    edges,
    tables=tables,
    keys_only=keys_only,
    profiles=profiles,
    direction=direction,
    show_types=bool(show_types),
)
theme = mermaid_theme_name(erd_theme or st.session_state[ERD_THEME_KEY])
st.iframe(
    mermaid_html(text, theme, downloads=True, file_stem=f"{model.model_name}_erd"),
    height=int(height) + 48,
    alt="Entity relationship diagram of the selected model",
)

no_match = [
    edge.relationship.label
    for edge in edges
    if edge.status == NO_MATCH
    and edge.relationship.fact.full_path in tables
    and edge.relationship.dimension.full_path in tables
]
if no_match:
    st.warning("Matches no key: " + "; ".join(no_match))
not_profiled = sum(
    edge.status == NOT_PROFILED
    and edge.relationship.fact.full_path in tables
    and edge.relationship.dimension.full_path in tables
    for edge in edges
)
if not_profiled:
    st.caption(f"{not_profiled} relationship(s) not profiled yet. Run them in the Relationships pages.")
shown_unprofiled = [path for path in sorted(tables) if path not in profiles]
if shown_unprofiled:
    st.caption("Tables without profile metrics: " + "; ".join(shown_unprofiled))

path = save_erd(text, model.model_name)
st.subheader("Mermaid code")
st.code(text, language="text")
st.download_button("Download .mmd", text, file_name=path.name, mime="text/plain")
st.caption(f"Saved to `{path}`. Use Download SVG / Download PNG in the diagram toolbar for images.")
