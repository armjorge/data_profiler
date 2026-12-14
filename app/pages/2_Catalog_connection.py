import streamlit as st

from data_profiler.app_support import current_catalog, open_catalog, setup_page
from data_profiler.catalog.connection import (
    DEFAULT_LOCAL_PATH,
    DEFAULT_MOTHERDUCK_DATABASE,
    CatalogConnectionError,
    CatalogTarget,
    configured_target,
    motherduck_token,
    persist_hint,
)

setup_page("2. Catalog connection")
st.caption("Where `db_modeling.schema_modeling` lives: a local DuckDB file or MotherDuck.")

configured = configured_target()
catalog = current_catalog()

if catalog is not None:
    target = catalog.target
    token_present = bool(st.session_state.get("catalog_token")) or bool(motherduck_token())
    st.success(f"Connected to {'MotherDuck' if target.kind == 'motherduck' else 'local file'}: `{target.url}`")
    if target.kind == "motherduck":
        st.write(f"Database: `{target.database}`. Token present: {'yes' if token_present else 'no'}.")
else:
    error = st.session_state.get("catalog_error")
    if error:
        st.error(f"Connection failed: {error}")
    st.warning("Not connected. The model pages stay disabled until a connection succeeds.")

if configured:
    st.info(f"`duckdburl` is set to `{configured.url}`. The app connects to it on start.")

st.subheader("Choose a connection")
kind = st.radio("Catalog location", ["Local DuckDB file", "MotherDuck"], horizontal=True)

if kind == "Local DuckDB file":
    path = st.text_input("File path", value=DEFAULT_LOCAL_PATH)
    new_target = CatalogTarget("local", path.strip())
    token = None
else:
    database = st.text_input("MotherDuck database", value=DEFAULT_MOTHERDUCK_DATABASE)
    new_target = CatalogTarget("motherduck", database.strip() or DEFAULT_MOTHERDUCK_DATABASE)
    env_token = motherduck_token()
    if env_token:
        st.write("Using `motherduck_token` from the environment.")
        token = env_token
    else:
        token = st.text_input("MotherDuck token", type="password") or None

if st.button("Connect", type="primary"):
    try:
        open_catalog(new_target, token)
    except CatalogConnectionError as error:
        st.session_state["catalog_error"] = str(error)
        st.session_state.pop("catalog_target", None)
        st.error(f"Connection failed: {error}")
    else:
        st.success(f"Connected to `{new_target.url}`.")
        if configured is None or configured.url != new_target.url:
            st.write("This connection lasts for this session. To keep it, add to `.env`:")
            st.code(persist_hint(new_target), language="bash")
            st.write("Or set it in the terminal before starting the app:")
            st.code(
                "\n".join(f"export {line}" for line in persist_hint(new_target).splitlines()),
                language="bash",
            )
