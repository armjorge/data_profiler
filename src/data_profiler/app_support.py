"""State shared by the Streamlit pages: the catalog connection and the selected model."""

from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitAPIException

from data_profiler.catalog.connection import (
    Catalog,
    CatalogConnectionError,
    CatalogTarget,
    configured_target,
    connect,
    motherduck_token,
)
from data_profiler.catalog.models import DataModel, list_models
from data_profiler.dialects import PROVIDER_LABELS

CONNECTION_PAGE = "pages/2_Catalog_connection.py"
MODEL_PAGE = "pages/2_Data_model.py"


def link_to(page: str, label: str) -> None:
    """Page links resolve only when the app starts from Home.py."""
    try:
        st.page_link(page, label=label)
    except StreamlitAPIException:
        st.caption(f"{label}: see the sidebar.")


def setup_page(title: str) -> None:
    load_dotenv(override=False)
    st.set_page_config(page_title=f"{title} | Data profiler", layout="wide")
    st.title(title)


@st.cache_resource(show_spinner=False)
def _open_catalog(kind: str, location: str, token: str | None) -> Catalog:
    return connect(CatalogTarget(kind, location), token)  # type: ignore[arg-type]


def open_catalog(target: CatalogTarget, token: str | None) -> Catalog:
    catalog = _open_catalog(target.kind, target.location, token)
    st.session_state["catalog_target"] = target
    st.session_state["catalog_token"] = token
    st.session_state.pop("catalog_error", None)
    return catalog


def current_catalog() -> Catalog | None:
    """The session's catalog, or the one named by duckdburl on first use."""
    target = st.session_state.get("catalog_target")
    token = st.session_state.get("catalog_token")
    if target is None:
        target = configured_target()
        token = motherduck_token()
        if target is None:
            return None
    try:
        return open_catalog(target, token)
    except CatalogConnectionError as error:
        st.session_state["catalog_error"] = str(error)
        st.session_state.pop("catalog_target", None)
        return None


def require_catalog() -> Catalog:
    catalog = current_catalog()
    if catalog is None:
        error = st.session_state.get("catalog_error")
        if error:
            st.error(f"Catalog connection failed: {error}")
        st.warning("Connect to a catalog first.")
        link_to(CONNECTION_PAGE, "Open Catalog connection")
        st.stop()
    return catalog


def model_label(model: DataModel) -> str:
    return f"{model.model_name} ({PROVIDER_LABELS.get(model.sql_provider, model.sql_provider)})"


def select_model(catalog: Catalog, key: str = "model_id") -> DataModel | None:
    models = list_models(catalog)
    if not models:
        st.info("No models yet.")
        link_to(MODEL_PAGE, "Create a model")
        return None
    ids = [model.data_model_id for model in models]
    by_id = {model.data_model_id: model for model in models}
    stored = st.session_state.get("selected_model_id")
    index = ids.index(stored) if stored in ids else 0
    chosen = st.selectbox(
        "Model", ids, index=index, format_func=lambda value: model_label(by_id[value]), key=key
    )
    st.session_state["selected_model_id"] = chosen
    return by_id[chosen]
