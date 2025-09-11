# Libraries
from pathlib import Path

import streamlit as st

# Own modules & packages
from src.navbar import custom_sidebar
from src.settings import button_save_settings, get_api_key_from_secrets, get_api_key_from_server, load_settings
from src.utils import load_css

# ==============================================================================
# Load
# ==============================================================================

# Navbar 
current_page = Path(__file__).stem
custom_sidebar(current_page)

# Styles
load_css(".streamlit/style.css")

# Settings file for API keys
SETTINGS_FILE_DEVS = ".streamlit/config.json"

# ==============================================================================
# Run
# ==============================================================================

# Title
st.title("Welcome to the Home Page")

# Text
st.write(
    """
    Hello! This is the main page of our application. Use the navigation menu
    on the left to explore the other pages.
    """
)

# Gemini API key

## Load settings for Gemini API key
app_settings = load_settings(SETTINGS_FILE_DEVS)

## Use the API key if defined
try:
    gemini_api_key = get_api_key_from_secrets()
    ### Navbar info
    with st.sidebar:
        st.info(f"Gemini API is connected. You can use all features.") 
## Else load the API key from settings
except:
    gemini_api_key = get_api_key_from_server(app_settings)
    ### Navbar info
    with st.sidebar:
        st.info(f"Gemini API is not connected. Your features are limited.") 

## Let's user enter the Gemini API key and store it in session state
st.text_input(
    "You can update your Gemini API key below or in the secrets file. This is necessary for some exercises to function and in future releases to generate hints for the missing gaps.",
    type="password",
    key="api_key"
)

## Save button for Gemini API key
button = button_save_settings(app_settings, SETTINGS_FILE_DEVS)