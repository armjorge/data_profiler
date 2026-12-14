from dataclasses import replace

import pandas as pd
import streamlit as st

from data_profiler.app_support import require_catalog, select_model, setup_page
from data_profiler.catalog.details import (
    HISTORY_COLUMNS,
    DetailRow,
    SaveResult,
    history,
    list_details,
    save_details,
)
from data_profiler.catalog.models import ModelError, create_model, update_model
from data_profiler.catalog.relations import (
    LinkError,
    add_link,
    import_references,
    list_links,
    picker_options,
    remove_link,
)
from data_profiler.catalog.template import TemplateError, build_template, read_template
from data_profiler.dialects import PROVIDER_LABELS, PROVIDERS

setup_page("3. Data model")
catalog = require_catalog()

EDITABLE = ["column_description", "column_type", "is_pk"]
BOOL_FIELDS = {"is_pk"}
NEW_RELATIONSHIP = "New relationship"


def show_save_result(result: SaveResult) -> None:
    st.success(f"Saved {result.inserted} row(s). Unchanged: {result.unchanged}.")
    for row, reason in result.rejected:
        st.error(f"{row.ref.full_path}.{row.column_name} was not saved: {reason}")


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

st.subheader("Template")
left, right = st.columns(2)
left.download_button(
    "Download xlsx template",
    data=build_template(),
    file_name=f"{model.model_name}_data_model_details.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
left.caption("`table` and `column_name` are required. `table` may hold `database.schema.table`.")
upload = right.file_uploader("Import a filled template", type=["xlsx"])
if upload is not None and right.button("Import"):
    try:
        imported = read_template(upload.getvalue())
    except TemplateError as error:
        st.error(str(error))
    else:
        for row_number, reason in imported.rejected:
            st.warning(f"Row {row_number} rejected: {reason}")
        if imported.rows:
            show_save_result(save_details(catalog, model.data_model_id, imported.rows, keep_empty=True))
        if imported.references:
            linked = import_references(catalog, model.data_model_id, imported.references)
            st.success(f"Relationships added: {linked.added}. Already linked: {linked.unchanged}.")
            for row_number, reason in linked.rejected:
                st.warning(f"Row {row_number} relationship not saved: {reason}")

details = list_details(catalog, model.data_model_id)
links = list_links(catalog, model.data_model_id, details)
st.subheader(f"Details ({len(details)} active columns)")
if not details:
    st.info("Import a template to add columns.")
    st.stop()

references: dict[str, list[str]] = {}
for link in links:
    references.setdefault(link.source.attribute_pk, []).append(link.target.label)

frame = pd.DataFrame(
    [
        {
            "table": row.ref.full_path,
            "column_name": row.column_name,
            **{name: getattr(row, name) for name in EDITABLE},
            "is_fk": row.attribute_pk in references,
            "reference": ", ".join(references.get(row.attribute_pk, [])) or None,
        }
        for row in details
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
    key=f"editor_{model.data_model_id}",
)


def _value(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return value


if st.button("Save edits", type="primary"):
    changed = []
    for original, (_, row) in zip(details, edited.iterrows()):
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

st.subheader("Fill in bulk")
labels = {row.label: row for row in details}
selected = st.multiselect("Columns", list(labels))
field = st.selectbox("Field", EDITABLE)
if field in BOOL_FIELDS:
    value = st.checkbox("Value", value=True)
else:
    value = st.text_input("Value") or None
if st.button("Apply to selected", disabled=not selected):
    rows: list[DetailRow] = [replace(labels[label], **{field: value}) for label in selected]
    show_save_result(save_details(catalog, model.data_model_id, rows))

st.subheader("Relationships")
notice = st.session_state.pop("relationship_notice", None)
if notice:
    st.success(notice)
source = labels[st.selectbox("Source column", list(labels))]
options = picker_options(details, links, source)
if not options:
    st.info("Add another table to this model to link this column.")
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
