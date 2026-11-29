"""Demo app: find trial patients in pathology reports, and similar tissue in slides. Run: streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Find the right patients", page_icon=":microscope:", layout="wide")

pages = [
    st.Page("views/home.py", title="About", icon=":material/info:", default=True),
    st.Page("views/find_patients.py", title="Find patients", icon=":material/person_search:"),
    st.Page("views/check_report.py", title="Check a report", icon=":material/description:"),
    st.Page("views/similar_tissue.py", title="Similar tissue", icon=":material/grid_view:"),
    st.Page("views/same_hospital.py", title="Same hospital?", icon=":material/local_hospital:"),
]
st.navigation(pages).run()
