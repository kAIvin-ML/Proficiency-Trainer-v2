# Libraries
from pathlib import Path

import streamlit as st

def is_expanded(current_page):
    if current_page in ("reading_text_manager", "reading_exercises"):
        is_expanded = True
    else:
        is_expanded = False
    return is_expanded

def custom_sidebar(current_page):
    """
    Creates a custom sidebar.
    """
    with st.sidebar:
        # Title
        st.title("Proficiency Trainer")

        # Items
        ## Home
        st.page_link("streamlit_app.py", label="Home")
        ## Exercises
        with st.expander("Reading", expanded=is_expanded(current_page)):
            st.page_link("pages/reading_text_manager.py", label="Text Manager") 
            st.page_link("pages/reading_exercises.py", label="Reading Exercses")
        st.page_link("pages/speaking_exercises.py", label="Speaking")
        st.page_link("pages/writing_exercises.py", label="Writing")
        st.page_link("pages/listening_exercises.py", label="Listening")
        ## Statistics
        st.page_link("pages/statistics.py", label="Statistics")
        ## Settings
        st.page_link("pages/settings.py", label="Settings")