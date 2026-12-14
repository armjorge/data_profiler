import pandas as pd
import streamlit as st

from data_profiler.app_support import require_catalog, select_model, setup_page
from data_profiler.dialects import UnsupportedProviderError, get_dialect
from data_profiler.execution import ExecutionSetupError, connection_string, run_with_odbc
from data_profiler.relationships import relationship_result_folder, relationship_sql_files

setup_page("4. Query generated SQL")
st.caption("Runs the relationship SQL through ODBC and saves one CSV per SQL file.")
catalog = require_catalog()
model = select_model(catalog)
if model is None:
    st.stop()

try:
    get_dialect(model.sql_provider)
except UnsupportedProviderError as error:
    st.error(str(error))
    st.stop()

files = relationship_sql_files(model.model_name)
if not files:
    st.info("No relationship SQL files. Generate them in 3. Relationships first.")
    st.stop()

chosen = st.multiselect("Files to run", [path.name for path in files], default=[path.name for path in files])
out_dir = relationship_result_folder(model.model_name)
st.write(f"Results go to `{out_dir}`.")

try:
    connection_string(model.sql_provider)
except ExecutionSetupError as error:
    st.error(str(error))
    st.stop()

if st.button("Run", type="primary", disabled=not chosen):
    selected = [path for path in files if path.name in chosen]
    progress = st.progress(0.0, text="Starting")

    def on_progress(index, total, result):
        state = "ok" if result.ok else "failed"
        progress.progress(index / total, text=f"{index}/{total}: {result.sql_file.name} {state}")

    summary = run_with_odbc(selected, out_dir, model.sql_provider, on_progress=on_progress)
    st.write(f"**{summary.succeeded} succeeded, {summary.failed} failed.**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "file": result.sql_file.name,
                    "status": "ok" if result.ok else "failed",
                    "seconds": round(result.seconds, 2),
                    "keys": result.rows,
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
