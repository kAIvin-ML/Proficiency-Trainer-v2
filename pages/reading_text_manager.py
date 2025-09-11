# Libraries
from collections import Counter
import json
import os
from pathlib import Path
import re

import pandas as pd
import streamlit as st
import uuid

# Own modules & packages
from src.navbar import custom_sidebar
from src.utils import load_css, load_json

# ==============================================================================
# 0. Load essentials
# ==============================================================================

# Navbar 
current_page = Path(__file__).stem
custom_sidebar(current_page)

# Styles
load_css(".streamlit/style.css")

# Text, Stats, Session
USER_DATA = "data/user/"
TEXTS_FILE = USER_DATA + "texts.json"      # load as list
STATS_FILE = USER_DATA + "stats.json"      # load as dict
SESSION_FILE = USER_DATA + "session.json"


# ==============================================================================
# 1. Helper & callback functions
# ==============================================================================

# 1.1 Texts

## Save a new text to text file (JSON)
def save_texts(texts_list):
    with open(TEXTS_FILE, "w") as f:
        json.dump(texts_list, f, indent=2)

# 1.2 Statistics

## Save new statistics to text file (JSON)
def save_all_stats(stats_data):
    with open(STATS_FILE, "w") as f:
        json.dump(stats_data, f, indent=2)

# 1.3 Session

## Saves the last active text for reuse
def save_last_active_index(index):
    with open(SESSION_FILE, "w") as f:
        json.dump({"last_active_index": index}, f)
        
## Loads the last active text
def load_last_active_index():
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "r") as f:
            try:
                data = json.load(f)
                return data.get("last_active_index")
            except json.JSONDecodeError:
                return None
    return None

## Sets the apps' state
def initialize_app_state():
    if 'active_text_index' not in st.session_state:
        st.session_state.active_text_index = None
        all_texts = load_json(TEXTS_FILE, list)
        try:
            url_idx = int(st.query_params.get("active_index"))
            if 0 <= url_idx < len(all_texts):
                st.session_state.active_text_index = url_idx
                return
        except (ValueError, TypeError):
            pass
        file_idx = load_last_active_index()
        if file_idx is not None and 0 <= file_idx < len(all_texts):
            st.session_state.active_text_index = file_idx
            if "active_index" not in st.query_params:
                st.query_params["active_index"] = file_idx

# 1.4 Callbacks

## Add
def add_as_new_callback():
    text_content = st.session_state.get("editor_content", "").strip()
    if not text_content:
        st.warning("Cannot save an empty text."); return
    all_texts = load_json(TEXTS_FILE, list)
    if any(t['content'] == text_content for t in all_texts):
        st.warning("This exact text already exists."); return
    new_id = str(uuid.uuid4())
    new_text_obj = {"id": new_id, "content": text_content}
    all_texts.append(new_text_obj)
    save_texts(all_texts)
    new_text_index = len(all_texts) - 1
    st.success("Text added as a new entry!")
    st.session_state.active_text_index = new_text_index
    st.session_state.pristine_content = text_content
    save_last_active_index(new_text_index)
    st.query_params["active_index"] = new_text_index
    st.rerun()

## Select
def select_text_callback(index):
    all_texts = load_json(TEXTS_FILE, list)
    if 0 <= index < len(all_texts):
        text_obj = all_texts[index]
        st.session_state.active_text_index = index
        st.session_state.editor_content = text_obj['content']
        st.session_state.pristine_content = text_obj['content']
        save_last_active_index(index)
        st.query_params["active_index"] = index
    
## Save / Update
def save_or_update_callback():
    st.session_state._save_button_clicked = True

    active_idx = st.session_state.get("active_text_index")
    text_content = st.session_state.get("editor_content", "").strip()
    if not text_content:
        st.warning("Cannot save an empty text.")
        return
    
    all_texts = load_json(TEXTS_FILE, list)
    
    if active_idx is not None: # UPDATE logic
        if all_texts[active_idx]['content'] == text_content:
            st.toast("No changes to save.")
            return
        all_texts[active_idx]['content'] = text_content
        save_texts(all_texts)
        st.success("Text updated successfully!")
        st.session_state.pristine_content = text_content

    else:
        if any(t['content'] == text_content for t in all_texts):
            st.warning("This exact text already exists.")
            return
        new_id = str(uuid.uuid4())
        new_text_obj = {"id": new_id, "content": text_content}
        all_texts.append(new_text_obj)
        save_texts(all_texts)
        new_text_index = len(all_texts) - 1
        st.success("New text saved!")
        st.session_state.active_text_index = new_text_index
        st.session_state.pristine_content = text_content
        save_last_active_index(new_text_index)
        st.query_params["active_index"] = new_text_index
        
## Clear / Delete / Cancel
def clear_editor_callback():
    st.session_state.active_text_index = None
    st.session_state.editor_content = ""
    st.session_state.pristine_content = ""
    save_last_active_index(None)
    if "active_index" in st.query_params:
        del st.query_params['active_index']

def prompt_for_delete_callback(index):
    st.session_state.index_to_delete = index

def confirm_delete_callback():
    idx = st.session_state.index_to_delete
    if idx is not None:
        all_texts = load_json(TEXTS_FILE, list)
        all_stats = load_json(STATS_FILE)
        if 0 <= idx < len(all_texts):
            text_to_delete = all_texts.pop(idx)
            id_to_delete = text_to_delete['id']
            save_texts(all_texts)
            if id_to_delete in all_stats:
                del all_stats[id_to_delete]
                save_all_stats(all_stats)
            current_active_idx = st.session_state.get('active_text_index')
            if current_active_idx is not None:
                if current_active_idx == idx:
                    clear_editor_callback()
                elif current_active_idx > idx:
                    select_text_callback(current_active_idx - 1)
            st.success("Text and its stats deleted.")
            st.session_state.index_to_delete = None
            st.rerun()
        else:
            st.error("Could not delete text.")
            st.session_state.index_to_delete = None

def cancel_delete_callback():
    st.session_state.index_to_delete = None

# ==============================================================================
# 2. Text manager
# ==============================================================================

## 2.1 Initialize state of app
initialize_app_state()

if 'editor_content' not in st.session_state:
    select_text_callback(st.session_state.get("active_text_index"))
    
all_texts = load_json(TEXTS_FILE, list)

if st.session_state.get("index_to_delete") is not None:
    idx_to_check = st.session_state.index_to_delete
    if 0 <= idx_to_check < len(all_texts):
        st.error(f"### 🛑 Confirm Deletion")
        st.markdown(f"Are you sure you want to permanently delete **Text {idx_to_check + 1}**?")
        st.text_area("Full text to be deleted:", value=all_texts[idx_to_check]['content'], height=300, disabled=True)
        btn1, btn2, _ = st.columns([1, 1, 4])
        btn1.button("✅ Yes, Delete", on_click=confirm_delete_callback, use_container_width=True, type="primary")
        btn2.button("❌ No, Cancel", on_click=cancel_delete_callback, use_container_width=True)
        st.stop()

## 2.2 Text Editor ("Row 1")
st.header("Text Editor")
active_idx = st.session_state.get("active_text_index")

if active_idx is not None:
    is_active_text = f"Editing existing **Text {active_idx + 1}** (`{all_texts[active_idx]['id']}`):"
else:
    is_active_text = "Editor is clear. Type here and click 'Save' to create a new text."

editor_content = st.text_area(is_active_text, key="editor_content", height=120)

has_unsaved_changes = (st.session_state.get("editor_content") != 
                       st.session_state.get("pristine_content"))

if has_unsaved_changes and not st.session_state.get("_save_button_clicked", False):
    st.warning("You have unsaved changes.")

if st.session_state.get("_save_button_clicked", False):
    st.session_state._save_button_clicked = False

btn_col1, btn_col2, btn_col3 = st.columns(3)
save_label = "💾 Save Changes" if active_idx is not None else "💾 Save New Text"
btn_col1.button(save_label, on_click=save_or_update_callback, use_container_width=True, type="primary")
btn_col2.button("➕ Add as New", on_click=add_as_new_callback, use_container_width=True, disabled=not editor_content)
btn_col3.button("✨ New / Clear", on_click=clear_editor_callback, use_container_width=True)

st.markdown("---")

## 2.3 Create the columns ("Row 2")
col1, col2 = st.columns(2)

### 2.3.1 Col: Saved texts
with col1:
    
    st.header("Saved Texts")
    if not all_texts:
        st.write("No texts saved yet.")
    else:
        for i, text_obj in enumerate(all_texts):
            text_content = text_obj['content']
            dots = "." * 3 if len(text_content) >= 30 else ""
            label = f"Text {i+1}: {text_content[:30].strip().replace(os.linesep, ' ')}{dots}"
            is_active = (i == st.session_state.get("active_text_index"))
            list_col1, list_col2 = st.columns([0.85, 0.15])
            with list_col1:
                if st.button(label, key=f"text_{i}", on_click=select_text_callback, args=(i,), use_container_width=True, type="secondary" if not is_active else "primary"):
                    pass
            with list_col2:
                st.button("🗑️", key=f"delete_{i}", on_click=prompt_for_delete_callback, args=(i,), use_container_width=True, help=f"Delete Text {i+1}")

### 2.3.2 Col: Saved texts
with col2:

    st.header("Breakdown")
    
    def analyze_text_with_vocab(text_to_analyze, vocab_df):
        """
        Analyzes text against a vocabulary DataFrame.
        Returns a dictionary with detailed analysis results.
        """
        if not text_to_analyze or not text_to_analyze.strip():
            return None

        try:
            #### Get vocabulary from the DataFrame's 'WORD' column
            words_to_match = vocab_df['WORD'].dropna().tolist()
            if not words_to_match:
                st.error("Vocabulary list is empty. Check your DataFrame.")
                return None

            #### Build the dynamic regex pattern
            pattern_string = '|'.join([re.escape(str(word)) for word in words_to_match])
            dynamic_pattern = fr'\b({pattern_string})\b'

            #### Find all matches and count total words in the text
            all_matches = re.findall(dynamic_pattern, text_to_analyze, re.IGNORECASE)
            total_text_words = len(text_to_analyze.split())
            
            #### Count occurrences of each unique matched word
            match_counts = Counter(word.lower() for word in all_matches)

            return {
                "total_text_words": total_text_words,
                "total_matched_words": len(all_matches),
                "match_counts": match_counts
            }
        except KeyError:
            st.error("Error: The vocabulary DataFrame must have a column named 'WORD'.")
            return None

    #### Load the vocabulary
    csv_file_path = 'data/app/EN_sample.csv'
    words_df = pd.read_csv(csv_file_path)
    vocab_data = words_df.dropna(subset=['WORD'])

    vocabulary_df = pd.DataFrame(vocab_data) 

    #### Get the active text from the session state
    active_text = st.session_state.get("editor_content", "")

    #### Run the analysis on the active text
    analysis_results = analyze_text_with_vocab(active_text, vocabulary_df)

    if analysis_results:
        total_matched = analysis_results["total_matched_words"]
        total_words = analysis_results["total_text_words"]
        match_counts = analysis_results["match_counts"]

        ##### Calculate the number of unique words in the text
        words = re.findall(r'\b\w+\b', active_text.lower())
        total_unique_words = len(set(words))
        
        if total_matched > 0:
            ##### Prepare the data for the table
            table_data = []
            for word, count in match_counts.items():
                percentage = (count / total_matched) * 100
                table_data.append({"Word": word, "Count": count, "Frequency": percentage})

            ##### Create and format a Pandas DataFrame
            df = pd.DataFrame(table_data)
            df = df.sort_values(by="Count", ascending=False).reset_index(drop=True)
            df['Count'] = df['Count'].astype(str)
            df['Frequency'] = df['Frequency'].map('{:.1f}%'.format)

            ##### Display the final summary line
            st.info(f"Total words: **{total_words}** | Total unique words: **{total_unique_words}** | Words from exam: **{total_matched}**")
            
            ##### Display the DataFrame as a table
            st.dataframe(df, use_container_width=True, hide_index=True)
            
        else:
            st.warning("No words from the vocabulary list were found in the active text.")
    else:
        st.info("There is no active text to analyze.")