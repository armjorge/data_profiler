from dataclasses import replace

import pandas as pd
import streamlit as st

from data_profiler.analysis import preferred_profile_report
from data_profiler.app_support import (
    ERD_ODBC_CONNECTION_KEY,
    pick_odbc_connection,
    render_odbc_connections_editor,
    require_catalog,
    select_model,
    setup_page,
)
from data_profiler.catalog.details import (
    HISTORY_COLUMNS,
    DetailRow,
    SaveResult,
    deactivate_table,
    history,
    list_details,
    save_details,
)
from data_profiler.catalog.exchange import build_export, read_export
from data_profiler.catalog.filters import FIELDS, OPERATORS, Rule, apply_filters, parse_filter_rows
from data_profiler.catalog.models import ModelError, create_model, update_model
from data_profiler.catalog.relations import (
    LinkError,
    add_link,
    import_references,
    list_links,
    picker_options,
    remove_link,
)
from data_profiler.catalog.template import TemplateError
from data_profiler.dialects import PROVIDER_LABELS, PROVIDERS, UnsupportedProviderError
from data_profiler.erd import (
    ERD_DIRECTION_KEY,
    ERD_DIRECTION_LR,
    ERD_DIRECTION_OPTIONS,
    ERD_SHOW_TYPES_KEY,
    ERD_THEME_BRIGHT,
    ERD_THEME_DARK,
    ERD_THEME_KEY,
    ERD_THEME_OPTIONS,
    cardinality,
    merge_edges,
    mermaid_direction,
    mermaid_html,
    mermaid_theme_name,
    metrics_from_report,
    render_erd,
)
from data_profiler.relationships import model_relationships, relationship_result_path
from data_profiler.relationships.analysis import RelationshipAnalysisError, read_raw

setup_page("3. Data model")
catalog = require_catalog()

EDITABLE = ["column_description", "column_type", "is_pk"]
BOOL_FIELDS = {"is_pk"}
NEW_RELATIONSHIP = "New relationship"
OPERATOR_LABELS = {
    "starts_with": "starts with",
    "ends_with": "ends with",
    "contains": "contains",
    "equals": "equals",
}
FILTER_KEY = "data_model_filter_rows"


def show_save_result(result: SaveResult) -> None:
    st.success(f"Saved {result.inserted} row(s). Unchanged: {result.unchanged}.")
    for row, reason in result.rejected:
        st.error(f"{row.ref.full_path}.{row.column_name} was not saved: {reason}")


def parse_filter_editor(frame: pd.DataFrame) -> list[list[Rule]]:
    groups, errors = parse_filter_rows(frame.to_dict("records"))
    for message in errors:
        st.warning(f"Ignored filter row: {message}")
    return groups


with st.expander("Create a model", expanded=False):
    with st.form("create_model", clear_on_submit=True):
        name = st.text_input("Model name")
        provider = st.selectbox("SQL provider", PROVIDERS, format_func=lambda p: PROVIDER_LABELS[p])
        if st.form_submit_button("Create"):
            try:
                model = create_model(catalog, name, provider)
            except ModelError as error:
                st.error(str(error))
            else:
                st.session_state["selected_model_id"] = model.data_model_id
                st.success(f"Model '{model.model_name}' created.")

model = select_model(catalog)
if model is None:
    st.stop()

with st.expander("Edit model name or provider"):
    with st.form("edit_model"):
        new_name = st.text_input("Model name", value=model.model_name)
        new_provider = st.selectbox(
            "SQL provider",
            PROVIDERS,
            index=PROVIDERS.index(model.sql_provider),
            format_func=lambda p: PROVIDER_LABELS[p],
        )
        if st.form_submit_button("Save model"):
            try:
                update_model(catalog, model.data_model_id, new_name, new_provider)
            except ModelError as error:
                st.error(str(error))
            else:
                st.rerun()

render_odbc_connections_editor(catalog, model.sql_provider)

details = list_details(catalog, model.data_model_id)
links = list_links(catalog, model.data_model_id, details)
visible: list[DetailRow] = details
references: dict[str, list[str]] = {}

if details:
    st.subheader("Filter")
    st.caption("Rules in the same group are AND; different groups are OR. Leave empty to show all.")
    st.session_state.setdefault(
        FILTER_KEY,
        pd.DataFrame([{"group": 1, "field": "table", "operator": "starts_with", "value": ""}]),
    )
    filter_frame = st.data_editor(
        st.session_state[FILTER_KEY],
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "group": st.column_config.NumberColumn("group", min_value=1, step=1, help="Same group = AND"),
            "field": st.column_config.SelectboxColumn("field", options=list(FIELDS)),
            "operator": st.column_config.SelectboxColumn(
                "operator",
                options=list(OPERATORS),
                format_func=lambda value: OPERATOR_LABELS.get(value, value),
            ),
            "value": st.column_config.TextColumn("value"),
        },
        key=f"filter_editor_{model.data_model_id}",
    )
    st.session_state[FILTER_KEY] = filter_frame
    visible = apply_filters(details, parse_filter_editor(filter_frame))
    st.caption(f"Showing {len(visible)} of {len(details)} columns.")
    for link in links:
        references.setdefault(link.source.attribute_pk, []).append(link.target.label)

st.subheader("Export / import")
st.caption(
    "One workbook shape: `details` and `relationships` sheets. "
    "Download a blank template, export the current view, or import either."
)
export_left, export_right = st.columns(2)
export_left.download_button(
    "Download blank template",
    data=build_export([], []),
    file_name=f"{model.model_name}_data_model_template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    help="Empty details + relationships sheets with the same headers as an export.",
)
if details:
    export_left.download_button(
        "Export visible details + relationships",
        data=build_export(visible, links, references),
        file_name=f"{model.model_name}_data_model_export.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="export_visible_download",
    )
exchange_upload = export_right.file_uploader(
    "Import workbook",
    type=["xlsx"],
    key="exchange_upload",
    help="Accepts a blank template or a previous export. Sheets are detected by name.",
)
import_details = export_right.checkbox("Import details", value=True)
import_relationships = export_right.checkbox("Import relationships", value=True)
if exchange_upload is not None and export_right.button(
    "Import",
    disabled=not (import_details or import_relationships),
):
    try:
        exchanged = read_export(
            exchange_upload.getvalue(),
            import_details=import_details,
            import_relationships=import_relationships,
        )
    except TemplateError as error:
        st.error(str(error))
    else:
        for row_number, reason in exchanged.detail_rejected:
            st.warning(f"Details row {row_number} rejected: {reason}")
        if exchanged.details:
            show_save_result(save_details(catalog, model.data_model_id, exchanged.details, keep_empty=True))
        for row_number, reason in exchanged.links.rejected:
            st.warning(f"Relationships row {row_number} rejected: {reason}")
        if exchanged.links.references:
            linked = import_references(catalog, model.data_model_id, exchanged.links.references)
            st.success(f"Relationships added: {linked.added}. Already linked: {linked.unchanged}.")
            for row_number, reason in linked.rejected:
                st.warning(f"Row {row_number} relationship not saved: {reason}")
        st.rerun()

if not details:
    st.info("Import a workbook to add columns.")
    st.stop()

st.subheader(f"Details ({len(visible)} visible)")
if not visible:
    st.subheader("ERD preview")
    st.info("Nothing to draw. Adjust the filter to show columns.")
    st.info("No columns match the filter.")
    st.stop()

frame = pd.DataFrame(
    [
        {
            "table": row.ref.full_path,
            "column_name": row.column_name,
            **{name: getattr(row, name) for name in EDITABLE},
            "is_fk": row.attribute_pk in references,
            "reference": ", ".join(references.get(row.attribute_pk, [])) or None,
        }
        for row in visible
    ]
)
edited = st.data_editor(
    frame,
    hide_index=True,
    num_rows="fixed",
    disabled=["table", "column_name", "is_fk", "reference"],
    column_config={
        "is_pk": st.column_config.CheckboxColumn("is_pk"),
        "is_fk": st.column_config.CheckboxColumn("is_fk", help="Set in Relationships below"),
        "reference": st.column_config.TextColumn("reference", help="Set in Relationships below"),
    },
    key=f"editor_{model.data_model_id}_{len(visible)}",
)


def _value(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return value


if st.button("Save edits", type="primary"):
    changed = []
    for original, (_, row) in zip(visible, edited.iterrows()):
        updates = {name: _value(row[name]) for name in EDITABLE}
        updates["is_pk"] = bool(updates["is_pk"])
        candidate = replace(original, **updates)
        if candidate != original:
            changed.append(candidate)
    if changed:
        show_save_result(save_details(catalog, model.data_model_id, changed))
        st.rerun()
    else:
        st.info("Nothing changed.")

st.subheader("Drop table")
table_paths = sorted({row.ref.full_path: row.ref for row in visible}.items(), key=lambda item: item[0].lower())
table_choices = {path: ref for path, ref in table_paths}
drop_table = st.selectbox("Table to drop from the model", list(table_choices))
if st.button("Drop table and its columns", type="secondary"):
    removed = deactivate_table(catalog, model.data_model_id, table_choices[drop_table])
    st.success(f"Deactivated {removed} column(s) from {drop_table}.")
    st.rerun()

st.subheader("Fill in bulk")
labels = {row.label: row for row in visible}
selected = st.multiselect("Columns", list(labels))
field = st.selectbox("Field", EDITABLE)
if field in BOOL_FIELDS:
    value = st.checkbox("Value", value=True)
else:
    value = st.text_input("Value") or None
if st.button("Apply to selected", disabled=not selected):
    rows: list[DetailRow] = [replace(labels[label], **{field: value}) for label in selected]
    show_save_result(save_details(catalog, model.data_model_id, rows))

st.subheader("ERD preview")
st.caption(
    "Filtered tables and columns. Links appear only when both ends are visible. "
    "Layout, theme, and Show types are shared with 4. Model ERD."
)
diagram_connection = pick_odbc_connection(
    catalog,
    model.sql_provider,
    key=ERD_ODBC_CONNECTION_KEY,
    label="Diagram ODBC connection",
    help="Profile metrics and relationship cardinalities come from this connection’s results.",
)
preview_row = st.columns(4)
preview_keys_only = preview_row[0].toggle(
    "Keys only",
    key=f"erd_preview_keys_{model.data_model_id}",
    help="Show only PK and FK columns.",
)
st.session_state.setdefault(ERD_SHOW_TYPES_KEY, False)
preview_show_types = preview_row[1].toggle(
    "Show types",
    key=ERD_SHOW_TYPES_KEY,
    persist_state="session",
    help="Include warehouse column types on attributes.",
)
st.session_state.setdefault(ERD_DIRECTION_KEY, ERD_DIRECTION_LR)
preview_direction = preview_row[2].segmented_control(
    "Layout",
    options=list(ERD_DIRECTION_OPTIONS),
    key=ERD_DIRECTION_KEY,
    persist_state="session",
    help="Top–Bottom or Left–Right Mermaid layout.",
)
preview_height = preview_row[3].number_input(
    "Diagram height",
    min_value=200,
    value=400,
    step=50,
    key=f"erd_preview_height_{model.data_model_id}",
)
streamlit_dark = getattr(getattr(st.context, "theme", None), "type", None) == "dark"
st.session_state.setdefault(
    ERD_THEME_KEY,
    ERD_THEME_DARK if streamlit_dark else ERD_THEME_BRIGHT,
)
preview_erd_theme = st.segmented_control(
    "Theme",
    options=list(ERD_THEME_OPTIONS),
    key=ERD_THEME_KEY,
    persist_state="session",
    help="Bright or Dark for this preview (shared with Model ERD).",
)
preview_relationships = model_relationships(links)
preview_cardinalities = {}
for relationship in preview_relationships:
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
        preview_cardinalities[relationship.relationship_id] = cardinality(read_raw(path))
    except RelationshipAnalysisError:
        continue
preview_edges = merge_edges(preview_relationships, preview_cardinalities)
preview_tables = {row.ref.full_path for row in visible}
preview_report = preferred_profile_report(
    model.model_name, connection_id=diagram_connection.connection_id
)
preview_profiles = metrics_from_report(preview_report) if preview_report is not None else {}
if not preview_profiles:
    st.caption(f"No profile results yet for connection '{diagram_connection.label}'.")
preview_text = render_erd(
    visible,
    preview_edges,
    tables=preview_tables,
    keys_only=preview_keys_only,
    profiles=preview_profiles,
    direction=mermaid_direction(preview_direction or st.session_state[ERD_DIRECTION_KEY]),
    show_types=bool(preview_show_types),
)
preview_theme = mermaid_theme_name(preview_erd_theme or st.session_state[ERD_THEME_KEY])
st.iframe(
    mermaid_html(preview_text, preview_theme),
    height=int(preview_height),
    alt="Filtered entity relationship diagram for the current Data model view",
)

st.subheader("Relationships")
st.caption("Source and reference choices follow the filtered view.")
notice = st.session_state.pop("relationship_notice", None)
if notice:
    st.success(notice)
if not labels:
    st.info("No filtered columns to link.")
    st.stop()
source = labels[st.selectbox("Source column", list(labels))]
options = picker_options(visible, links, source)
if not options:
    st.info("Add another visible table to this model to link this column.")
else:
    tables = {option.ref.full_path: option for option in options}
    option = tables[st.selectbox("Reference table", list(tables))]
    targets = {row.column_name: row for row in option.columns}
    target = targets[st.selectbox("Reference column", list(targets))]
    relationships = {NEW_RELATIONSHIP: None}
    for relationship_id, pairs in option.relationships:
        columns = ", ".join(f"{pair.source.column_name} -> {pair.target.column_name}" for pair in pairs)
        relationships[f"{source.ref.full_path} -> {option.ref.full_path} ({columns})"] = relationship_id
    relationship = relationships[st.selectbox("Relationship", list(relationships))]
    if st.button("Add link"):
        try:
            link = add_link(
                catalog, model.data_model_id, source.attribute_pk, target.attribute_pk, relationship
            )
        except LinkError as error:
            st.error(str(error))
        else:
            st.session_state["relationship_notice"] = f"Linked {link.label}."
            st.rerun()

related = {link.relationship_id for link in links if link.source.attribute_pk == source.attribute_pk}
shown = set()
for link in links:
    if link.relationship_id not in related or link.relationship_id in shown:
        continue
    shown.add(link.relationship_id)
    pairs = [other for other in links if other.relationship_id == link.relationship_id]
    st.markdown(f"**{pairs[0].source.ref.full_path} → {pairs[0].target.ref.full_path}**")
    for pair in pairs:
        left, right = st.columns([5, 1], vertical_alignment="center")
        left.write(f"{pair.source.label} → {pair.target.label}")
        if right.button("Remove", key=f"remove_{pair.relationship_id}_{pair.target.attribute_pk}"):
            remove_link(
                catalog,
                model.data_model_id,
                pair.relationship_id,
                pair.source.attribute_pk,
                pair.target.attribute_pk,
            )
            st.session_state["relationship_notice"] = f"Removed {pair.label}."
            st.rerun()

with st.expander("History"):
    st.dataframe(
        pd.DataFrame(history(catalog, model.data_model_id), columns=list(HISTORY_COLUMNS)),
        hide_index=True,
    )
