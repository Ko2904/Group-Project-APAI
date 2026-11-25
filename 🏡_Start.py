
import streamlit as st
from PIL import Image
from api_connection import load_css

st.session_state.update(st.session_state)
st.set_page_config(page_title="SlopeSeeker · Home", page_icon="logo.png")

st.sidebar.markdown(f'<style>{load_css()}</style>', unsafe_allow_html=True)
st.sidebar.markdown("""
<div class="footer">
<a style='color: gray;' href='https://github.com/Ko2904/Group-Project-APAI/issues'>🪲 Report an issue</a>
</div>
""", unsafe_allow_html=True)

st.title("SlopeSeeker", anchor="SlopeSeeker")
st.caption("Applied Programming and AI · NOVA University Lisbon")
st.header("🏡 Home", anchor="Home", divider="blue")

col1, col2 = st.columns([2, 4])
col1.page_link("pages/1_🔴_Live.py", label="Live conditions", icon="🔴")
col1.page_link("pages/2_⚙️_Finder.py", label="Resort finder", icon="⚙️")
col1.page_link("pages/3_💬_Vacation_Planner.py", label="Vacation planner", icon="💬")
col2.write("View European resort lift status and reported snow conditions.")
col2.write("Find ski resorts that match your preferences.")
col2.write("Plan a ski vacation with data-grounded recommendations.")

headerIMG = Image.open("header.png")
st.image(headerIMG)