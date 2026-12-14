import streamlit as st

pages = {
    "": [
        st.Page("overview.py", title="Home", default=True),
        st.Page("pages/1_Simple_checks.py", title="1. Simple checks"),
        st.Page("pages/2_Catalog_connection.py", title="2. Catalog connection"),
        st.Page("pages/2_Data_model.py", title="3. Data model"),
        st.Page("pages/Model_ERD.py", title="4. Model ERD", url_path="model_erd"),
    ],
    "Data profiling": [
        st.Page("pages/3_Data_profiling.py", title="3. Data profiling"),
        st.Page("pages/4_Query_generated_SQL.py", title="4. Query generated SQL"),
        st.Page("pages/5_Data_profile_analysis.py", title="5. Data profile analysis"),
    ],
    "Relationships": [
        st.Page("pages/3_Relationships.py", title="3. Relationships", url_path="relationships"),
        st.Page(
            "pages/4_Query_relationships_SQL.py",
            title="4. Query generated SQL",
            url_path="relationships_query",
        ),
        st.Page(
            "pages/5_Relationships_profile_analysis.py",
            title="5. Relationships profile analysis",
            url_path="relationships_analysis",
        ),
    ],
}
st.navigation(pages).run()
