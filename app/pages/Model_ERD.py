import streamlit as st

from data_profiler.app_support import require_catalog, select_model, setup_page
from data_profiler.catalog.details import list_details
from data_profiler.catalog.relations import list_links
from data_profiler.dialects import UnsupportedProviderError
from data_profiler.erd import (
    NO_MATCH,
    NOT_PROFILED,
    cardinality,
    merge_edges,
    mermaid_html,
    render_erd,
    save_erd,
)
from data_profiler.relationships import model_relationships, relationship_result_path
from data_profiler.relationships.analysis import RelationshipAnalysisError, read_raw

setup_page("4. Model ERD")
st.caption(
    "Tables, columns, and keys of a model. Relationship ends come from the relationship "
    "profiling counts; dashed lines are not profiled yet or match no key."
)
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

details = list_details(catalog, model.data_model_id)
if not details:
    st.info("This model has no columns yet. Add them in 3. Data model.")
    st.stop()

relationships = model_relationships(list_links(catalog, model.data_model_id, details))
cardinalities = {}
for relationship in relationships:
    try:
        path = relationship_result_path(model.model_name, model.sql_provider, relationship)
    except UnsupportedProviderError:
        break
    if not path.exists():
        continue
    try:
        cardinalities[relationship.relationship_id] = cardinality(read_raw(path))
    except RelationshipAnalysisError as error:
        st.warning(f"{relationship.label}: {error}")
edges = merge_edges(relationships, cardinalities)

all_tables = sorted({row.ref.full_path for row in details}, key=str.lower)
tables = st.multiselect("Tables", all_tables, default=all_tables)
if not tables:
    st.info("Choose at least one table.")
    st.stop()
left, right = st.columns(2)
keys_only = left.toggle("Keys only", help="Show only PK and FK columns.")
height = right.number_input("Diagram height", min_value=200, value=700, step=100)

text = render_erd(details, edges, tables=set(tables), keys_only=keys_only)
theme = "dark" if st.context.theme.type == "dark" else "default"
st.iframe(
    mermaid_html(text, theme),
    height=int(height),
    alt="Entity relationship diagram of the selected model",
)

no_match = [edge.relationship.label for edge in edges if edge.status == NO_MATCH]
if no_match:
    st.warning("Matches no key: " + "; ".join(no_match))
not_profiled = sum(edge.status == NOT_PROFILED for edge in edges)
if not_profiled:
    st.caption(f"{not_profiled} relationship(s) not profiled yet. Run them in the Relationships pages.")

path = save_erd(text, model.model_name)
st.subheader("Mermaid code")
st.code(text, language="text")
st.download_button("Download .mmd", text, file_name=path.name, mime="text/plain")
st.caption(f"Saved to `{path}`.")
