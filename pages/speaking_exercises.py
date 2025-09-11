# Libraries
from pathlib import Path

import streamlit as st

# Own modules & packages
from src.navbar import custom_sidebar
from src.utils import load_css

############################################# Load #############################################
# Load navbar 
current_page = Path(__file__).stem
custom_sidebar(current_page)

# Load styles
load_css(".streamlit/style.css")

############################################# Run #############################################
st.title("Speaking Exercises")
st.write("""
         This section will be updated shortly with the relevant speaking exercises. 
         You will be able to upload your speech and get an analysis of how well you are doing against the Cambridge exams.
         """)