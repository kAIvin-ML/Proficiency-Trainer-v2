# Libraries
 
import json
import os

import pandas as pd
import spacy
import streamlit as st

# ==============================================================================
# Data Loading
# ==============================================================================

def load_css(file_name):
    """Loads and applies CSS from a file."""
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    return

def load_json(json_file, default_factory=dict):
    """
    Loads a JSON file by default into a dict and returns the content.
    Input: Data as JSON (default dict).
    Output: Parsed data.
    """
    if os.path.exists(json_file):
        with open(json_file, "r") as f:
            try: 
                return json.load(f)
            except json.JSONDecodeError: 
                return "Could not decode JSON file."
    else:
        return "Please specify a JSON file."
    return default_factory()

# ==============================================================================
# Data saving
# ==============================================================================

def save_stats(stats, json_file):
    # Refactor
    """
    Saves new stats to existing ones.
    Input: data as xxx, file as json
    Output: 
    """
    with open(json_file, "w") as f:
        json.dump(stats, f, indent=2)
    return stats
        
# ==============================================================================
# Model loading
# ==============================================================================

@st.cache_resource # loads the SpaCy model only once
def load_spacy_model():
    """Loads the SpaCy model and returns it."""
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        st.error("SpaCy model 'en_core_web_sm' not found. Please run 'python -m spacy download en_core_web_sm'")
        st.stop()

# ==============================================================================
# Data Processing
# ==============================================================================

def process_stats_to_df(texts_data, stats_data):
    # Refactor and comment
    """
    Transforms stats into a DataFrame, joining with text data, including exercise type.
    Input: Text data as list & statistics data as dict.
    Output: Dataframe
    """
    records = []
    # Map the data
    id_to_text_map = {text['id']: text for text in texts_data}
    text_id_to_label_map = {text['id']: f"Text {i+1}" for i, text in enumerate(texts_data)}

    for text_id, text_stats in stats_data.items():
        if text_id not in id_to_text_map or not text_stats.get("gaps"):
            continue

        text_obj = id_to_text_map[text_id]
        # Get exercise type, provide a default for old data
        exercise_type = text_stats.get("exercise_type", "Unknown")

        for i, gap_stat in enumerate(text_stats['gaps']):
            is_correct = 1 if gap_stat.get('status') == 'correct' else 0
            record = {
                "text_id": text_id,
                "text_label": text_id_to_label_map.get(text_id, "Unknown"),
                "text_content": text_obj['content'],
                "exercise_type": exercise_type,
                "gap_index": i + 1,
                "word": gap_stat.get('word', 'N/A').lower(),
                "guesses": gap_stat.get('guesses', 0),
                "time_seconds": gap_stat.get('time_seconds', 0.0),
                "status": gap_stat.get('status', 'unanswered'),
                "is_correct": is_correct
            }
            records.append(record)

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df['time_per_guess'] = df.apply(
        lambda row: row['time_seconds'] / row['guesses'] if row['guesses'] > 0 else 0,
        axis=1
    )
    return df