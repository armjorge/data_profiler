import pandas as pd
import streamlit as st

from data_profiler.app_support import (
    QUERY_ODBC_CONNECTION_KEY,
    ensure_odbc_ready,
    pick_odbc_connection,
    query_timeout_input,
    require_catalog,
    select_model,
    setup_page,
)
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.execution import pending_sql_files, result_folder, run_with_odbc, sql_files

setup_page("4. Query generated SQL")
st.caption("Runs the data-profile SQL through ODBC and saves one CSV per SQL file.")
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
    help="Results are stored under this connection’s folder. Pending is per connection.",
)
timeout_seconds = query_timeout_input()
ensure_odbc_ready(model.sql_provider, selected_connection)

mode = st.radio("Mode", ["not_safe", "safe"], horizontal=True)
files = sql_files(model.model_name, mode)
if not files:
    st.info("No SQL files for this mode. Sync them in Data profiling first.")
    st.stop()

out_dir = result_folder(
    model.model_name, mode, connection_id=selected_connection.connection_id
)
pending = pending_sql_files(files, out_dir)
pending_names = [path.name for path in pending]
all_names = [path.name for path in files]
run_all = st.checkbox("Run all", value=False, help="Select every SQL file instead of only pending ones.")
default = all_names if run_all else pending_names
st.caption(f"{len(pending_names)} pending of {len(all_names)} file(s).")
chosen = st.multiselect("Files to run", all_names, default=default)
st.write(f"Results go to `{out_dir}`.")

if st.button("Run", type="primary", disabled=not chosen):
    selected = [path for path in files if path.name in chosen]
    progress = st.progress(0.0, text="Starting")

    def on_progress(index, total, result):
        state = "ok" if result.ok else "failed"
        progress.progress(index / total, text=f"{index}/{total}: {result.sql_file.name} {state}")

    summary = run_with_odbc(
        selected,
        out_dir,
        model.sql_provider,
        on_progress=on_progress,
        dsn_or_conn=selected_connection.dsn_or_conn,
        timeout_seconds=timeout_seconds,
    )
    st.write(f"**{summary.succeeded} succeeded, {summary.failed} failed.**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "file": result.sql_file.name,
                    "status": "ok" if result.ok else "failed",
                    "seconds": round(result.seconds, 2),
                    "rows": result.rows,
                    "csv": result.csv_file.name if result.csv_file else "",
                }
                for result in summary.results
            ]
        ),
        hide_index=True,
    )
    for result in summary.results:
        if not result.ok:
            st.error(f"{result.sql_file.name}: {result.error}")
