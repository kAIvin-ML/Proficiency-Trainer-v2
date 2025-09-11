# Libraries
import json
import os

import streamlit as st


def load_settings(SETTINGS_FILE):
    """Loads settings from the JSON file."""
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    return {"api_key": ""}

def save_settings(settings, SETTINGS_FILE):
    """Saves settings to the JSON file."""
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f, indent=4)

def get_api_key_from_server(app_settings):
    """Gets the Gemini API key from the session."""
    if 'api_key' not in st.session_state:
        st.session_state.api_key = app_settings.get("api_key", "")
    return st.session_state

def get_api_key_from_secrets(): 
    """Gets the Gemini API key from the secrets file."""
    st.session_state.api_key = st.secrets["API_Keys"]["GEMINI_API_KEY"]
    return st.session_state

def button_save_settings(app_settings, SETTINGS_FILE): 
    # Button to trigger the save action
    if st.button("Save Settings"):
        # Update our settings dictionary from session state
        app_settings['api_key'] = st.session_state.api_key
        
        # Save the updated dictionary to the file
        save_settings(app_settings, SETTINGS_FILE)
        st.success("✅ Settings saved successfully!")
