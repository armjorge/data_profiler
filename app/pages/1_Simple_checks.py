import streamlit as st

from data_profiler.app_support import setup_page
from data_profiler.dialects import PROVIDER_LABELS, get_dialect, supported_providers
from data_profiler.tables import TablePathError, parse_table_path

setup_page("1. Simple checks")
st.caption("Total rows, unique rows, and distinct values of the keys you give, for one table.")

table_text = st.text_input("Table", placeholder="database.schema.table")
keys_text = st.text_input("Keys", placeholder="at1, at2")
provider = st.selectbox(
    "Language", supported_providers(), format_func=lambda name: PROVIDER_LABELS[name]
)

keys = [key.strip() for key in keys_text.split(",") if key.strip()]
if not table_text.strip():
    st.info("Enter a table.")
    st.stop()
if not keys:
    st.info("Enter at least one key.")
    st.stop()

try:
    ref = parse_table_path(table_text)
except TablePathError as error:
    st.error(str(error))
    st.stop()

sql = get_dialect(provider).simple_checks(ref, keys)
st.code(sql, language="sql")
st.download_button(
    "Download .sql",
    data=sql,
    file_name=f"simple_checks_{provider}_{ref.table}.sql",
    mime="text/plain",
)
