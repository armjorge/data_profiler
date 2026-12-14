import streamlit as st

from data_profiler.app_support import require_catalog, select_model, setup_page
from data_profiler.catalog.relations import list_links
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.relationships import model_relationships, write_relationship_sql

setup_page("3. Relationships")
st.caption(
    "For each relationship of a model, one row per key: whether it matches, is missing in the "
    "dimension, or is unused, and the kind of join."
)
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

try:
    dialect = get_dialect(model.sql_provider)
except UnsupportedProviderError as error:
    st.error(str(error))
    st.stop()

relationships = model_relationships(list_links(catalog, model.data_model_id))
if not relationships:
    st.info("This model has no relationships yet. Set them in 3. Data model.")
    st.stop()

st.write(f"{len(relationships)} relationship(s), language {dialect.label}. The fact table is on the left.")
for relationship in relationships:
    st.markdown(f"- `{relationship.label}`")
st.caption(
    "Keys are compared as text, so columns of different types (1 and 1.0, or dates printed "
    "differently) do not match. A high missing dimension count can mean that."
)

if st.button("Generate SQL", type="primary"):
    result = write_relationship_sql(model.model_name, model.sql_provider, relationships)
    st.success(f"Wrote {len(result.files)} file(s) to `{result.folder}`.")
    if result.removed:
        st.write("Removed outdated files: " + ", ".join(path.name for path in result.removed))
    for path in result.files:
        with st.expander(path.name):
            st.code(path.read_text(encoding="utf-8"), language="sql")
