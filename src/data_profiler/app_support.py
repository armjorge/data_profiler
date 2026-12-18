"""State shared by the Streamlit pages: the catalog connection and the selected model."""

from __future__ import annotations

from dataclasses import dataclass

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
from data_profiler.catalog.odbc_connections import (
    OdbcConnectionError,
    add_connection,
    deactivate_connection,
    list_connections,
    mask_dsn_or_conn,
    update_connection,
)
from data_profiler.dialects import PROVIDER_LABELS, PROVIDERS
from data_profiler.execution import (
    DEFAULT_QUERY_TIMEOUT_SECONDS,
    ExecutionSetupError,
    default_query_timeout_seconds,
    resolve_connection_string,
    setting_name,
)
from data_profiler.execution.odbc_discover import list_odbc_drivers, list_odbc_dsns

CONNECTION_PAGE = "pages/2_Catalog_connection.py"
MODEL_PAGE = "pages/2_Data_model.py"
QUERY_ODBC_CONNECTION_KEY = "query_odbc_connection_id"
ERD_ODBC_CONNECTION_KEY = "erd_odbc_connection_id"
ENV_CONNECTION_SENTINEL = "__env__"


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


@dataclass(frozen=True)
class SelectedOdbcConnection:
    """Resolved picker choice: catalog row or env fallback."""

    connection_id: str | None
    dsn_or_conn: str | None
    label: str


def _connection_options(catalog: Catalog, provider: str) -> dict[str, str]:
    options: dict[str, str] = {
        item.connection_id: item.label for item in list_connections(catalog, provider)
    }
    options[ENV_CONNECTION_SENTINEL] = f"Env ({setting_name(provider)})"
    return options


def _resolve_selected_connection(
    catalog: Catalog, provider: str, selected: str
) -> SelectedOdbcConnection:
    if selected == ENV_CONNECTION_SENTINEL:
        return SelectedOdbcConnection(None, None, f"Env ({setting_name(provider)})")
    match = next(
        (item for item in list_connections(catalog, provider) if item.connection_id == selected),
        None,
    )
    if match is None:
        return SelectedOdbcConnection(None, None, f"Env ({setting_name(provider)})")
    return SelectedOdbcConnection(match.connection_id, match.dsn_or_conn, match.label)


def pick_odbc_connection(
    catalog: Catalog,
    provider: str,
    *,
    key: str,
    label: str = "ODBC connection",
    help: str | None = None,
) -> SelectedOdbcConnection:
    """Selectbox over catalog connections for the provider, plus env fallback."""
    options = _connection_options(catalog, provider)
    ids = list(options)
    stored = st.session_state.get(key)
    if stored not in ids:
        preferred = next((cid for cid in ids if cid != ENV_CONNECTION_SENTINEL), ENV_CONNECTION_SENTINEL)
        st.session_state[key] = preferred
    chosen = st.selectbox(
        label,
        ids,
        format_func=lambda value: options[value],
        key=key,
        persist_state="session",
        help=help,
    )
    return _resolve_selected_connection(catalog, provider, chosen)


def ensure_odbc_ready(provider: str, selected: SelectedOdbcConnection) -> str:
    """Validate the chosen connection resolves; return the ODBC string or stop with an error."""
    try:
        return resolve_connection_string(provider, dsn_or_conn=selected.dsn_or_conn)
    except ExecutionSetupError as error:
        st.error(str(error))
        st.stop()
        raise  # pragma: no cover


def query_timeout_input(*, key: str = "odbc_query_timeout_seconds") -> int:
    default = default_query_timeout_seconds()
    st.session_state.setdefault(key, default)
    return int(
        st.number_input(
            "Timeout (seconds)",
            min_value=1,
            step=60,
            key=key,
            persist_state="session",
            help=(
                f"Per SQL file. Default {DEFAULT_QUERY_TIMEOUT_SECONDS}s; "
                "override with env odbc_query_timeout_seconds."
            ),
        )
    )


def render_odbc_connections_editor(catalog: Catalog, provider: str) -> None:
    """Compact CRUD expander for catalog ODBC connections (current model provider)."""
    with st.expander("ODBC connections"):
        st.caption(
            f"Named DSN or connection strings for {PROVIDER_LABELS.get(provider, provider)}. "
            "Secrets are masked in the list. Discovery does not auto-bind a driver."
        )
        rows = list_connections(catalog, provider)
        if rows:
            st.dataframe(
                [
                    {
                        "label": row.label,
                        "provider": row.sql_provider,
                        "dsn_or_conn": mask_dsn_or_conn(row.dsn_or_conn),
                    }
                    for row in rows
                ],
                hide_index=True,
            )
        else:
            st.caption("No catalog connections for this provider yet. Env fallback still works on Query pages.")

        dsns = list_odbc_dsns()
        drivers = list_odbc_drivers()
        discovered = sorted(set(dsns + drivers), key=str.lower)
        with st.form("add_odbc_connection", clear_on_submit=True):
            label_value = st.text_input("Label")
            source = st.selectbox(
                "Discovered DSN or driver",
                ["(custom)"] + discovered,
                help="Pick a discovered name or choose custom and type a DSN / connection string.",
            )
            custom = st.text_input("DSN name or connection string", help="Used when Discovered is (custom), or to override.")
            if st.form_submit_button("Add connection"):
                dsn_value = custom.strip() if custom.strip() else ("" if source == "(custom)" else source)
                try:
                    add_connection(catalog, label_value, provider, dsn_value)
                except OdbcConnectionError as error:
                    st.error(str(error))
                else:
                    st.success(f"Added connection '{label_value.strip()}'.")
                    st.rerun()

        if not rows:
            return
        labels = {row.connection_id: row.label for row in rows}
        by_id = {row.connection_id: row for row in rows}
        edit_id = st.selectbox(
            "Edit or deactivate",
            list(labels),
            format_func=lambda value: labels[value],
            key=f"odbc_edit_{provider}",
        )
        current = by_id[edit_id]
        st.caption(f"Current DSN/string (masked): `{mask_dsn_or_conn(current.dsn_or_conn)}`")
        with st.form(f"edit_odbc_{edit_id}"):
            new_label = st.text_input("Label", value=current.label)
            new_provider = st.selectbox(
                "SQL provider",
                PROVIDERS,
                index=PROVIDERS.index(current.sql_provider)
                if current.sql_provider in PROVIDERS
                else 0,
                format_func=lambda value: PROVIDER_LABELS[value],
            )
            new_dsn = st.text_input(
                "New DSN name or connection string",
                help="Leave blank to keep the current value.",
            )
            save = st.form_submit_button("Save changes")
            deactivate = st.form_submit_button("Deactivate")
            if save:
                dsn_value = new_dsn.strip() or current.dsn_or_conn
                try:
                    update_connection(catalog, edit_id, new_label, new_provider, dsn_value)
                except OdbcConnectionError as error:
                    st.error(str(error))
                else:
                    st.success("Connection updated.")
                    st.rerun()
            if deactivate:
                deactivate_connection(catalog, edit_id)
                st.success(f"Deactivated '{current.label}'.")
                st.rerun()
