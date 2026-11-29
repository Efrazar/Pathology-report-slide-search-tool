"""Demo app: find trial patients in pathology reports. Run: streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Find the right patients", page_icon=":microscope:", layout="wide")

pages = [
    st.Page("pages/home.py", title="About", icon=":material/info:", default=True),
    st.Page("pages/find_patients.py", title="Find patients", icon=":material/person_search:"),
    st.Page("pages/check_report.py", title="Check a report", icon=":material/description:"),
]
st.navigation(pages).run()
