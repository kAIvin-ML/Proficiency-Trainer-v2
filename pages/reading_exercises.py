# Libraries
import os
from pathlib import Path
import random
import re
import time

import google.generativeai as genai
import streamlit as st

# Own modules & packages
from src.navbar import custom_sidebar
from src.utils import load_css, load_json, load_spacy_model, save_stats

# ==============================================================================
# 0. Load
# ==============================================================================

# Navbar 
current_page = Path(__file__).stem
custom_sidebar(current_page)

# Styles
load_css(".streamlit/style.css")

# Text, Stats, Session
USER_DATA = "data/user/"
TEXTS_FILE = USER_DATA + "texts.json"
STATS_FILE = USER_DATA + "stats.json"

# Settings file for API keys
#SETTINGS_FILE_DEVS = "config.json"

# Exercise types
EXERCISE_TYPES = ["Open Cloze", 
                  "Multiple Choice Lexical Cloze", 
                  "Word Formation", 
                  "Keyword Transformation"]

# ==============================================================================
# 1. NLP functions
# ==============================================================================

# Load SpaCy for NLP functions
nlp = load_spacy_model()

def get_word_lemma(word):
    # Refactor
    """
    Returns the base form (lemma) of a word.
    Input: ?
    Output: Lemma as a string.
    """
    doc = nlp(word)
    return doc[0].lemma_

def get_gemini_distractors(correct_word, context_sentence):
    # Refactor
    """
    Generates three incorrect multiple-choice options using the Gemini API.
    Input: The gap word as a string
    Output: A set of 4 words, including the gap word
    """
    try:
        gemini_api_key = os.environ.get("GEMINI_API_KEY")
        if not gemini_api_key:
            st.error("GEMINI_API_KEY environment variable not set.")
            return ["(API Error)", "(API Error)", "(API Error)"]
        genai.configure(api_key=gemini_api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        prompt = f"""For a multiple-choice quiz, I need three incorrect but plausible distractors for the word '{correct_word}' in the following sentence context: "{context_sentence}". The distractors must be single words. Return ONLY a comma-separated list of the three words."""
        response = model.generate_content(prompt)
        distractors = [word.strip() for word in response.text.split(',') if word.strip()]
        return distractors[:3]
    except Exception as e:
        st.error(f"An error occurred with the Gemini API: {e}")
        return ["(API Error)", "(API Error)", "(API Error)"]

# ==============================================================================
# 2. Progress & Stats
# ==============================================================================

# Progress
def check_progress(text_id, stats_data):
    # Refactor
    """
    Checks the progress of the user during the exercise.
    Input: The ID of a text as an int & the new stats data
    Output: The status of the exercise and its type
    """
    if text_id not in stats_data or not stats_data[text_id].get("gaps"):
        return "not_started", None
    
    text_stats = stats_data[text_id]
    exercise_type = text_stats.get("exercise_type", "Unknown")
    
    # Check if all gaps have been answered correctly
    all_correct = all(g.get('status') == 'correct' for g in text_stats['gaps'])
    if all_correct:
        return "completed", exercise_type
        
    # An exercise is "in_progress" if any guesses have been made at all
    if text_stats.get("total_guesses", 0) > 0:
        return "in_progress", exercise_type
        
    return "not_started", None

# Stat initialization
def initialize_stats_for_text(text_id, gap_matches, exercise_type):
    """
    Initializes or resets stats for a text and exercise type.
    Input: The ID of a text, the correct answers and the exercise type.
    Output: A dict containing all the stats
    """
    return {
        "total_guesses": 0, "total_time_seconds": 0.0,
        "exercise_type": exercise_type,
        "gaps": [
            {
                "word": match.group(0),
                "base_word": get_word_lemma(match.group(0)),
                "mc_options": [], "guesses": 0, "time_seconds": 0.0, "status": "unanswered"
            }
            for match in gap_matches
        ]
    }
    
    
# ==============================================================================
# 3. Session management
# ==============================================================================

def get_default_state():
    # REFACTOR
    """Returns a dictionary containing the initial state of the quiz."""
    return {
        'gap_index': 0,
        'validation_status': {},
        'gap_start_time': time.time(),
        'show_finish_confirm': False,
        'mc_options': {},
        'perfect_finish': None,
        'quiz_part': 'intro'
    }

def reset_quiz_state():
    # REFACTOR
    """
    Resets the state for a new quiz, returning to the intro screen.
    """
    default_state = get_default_state()
    
    for key in default_state:
        if key in st.session_state:
            del st.session_state[key]
            #st.session_state[key] = value
    st.session_state.quiz_part = 'intro'

# ==============================================================================
# 4. Run quiz
# ==============================================================================

# Load the texts and stats
all_texts_objs = load_json(TEXTS_FILE, list)
all_stats = load_json(STATS_FILE)

if not all_texts_objs:
    st.warning("📚 No texts found. Please go to the 'Text Manager' page to add a text first.")
    st.stop()

# Load the session
default_state = get_default_state()

if 'quiz_part' not in st.session_state: st.session_state.quiz_part = 'intro'
if 'gap_index' not in st.session_state: st.session_state.gap_index = 0
if 'validation_status' not in st.session_state: st.session_state.validation_status = {}
if 'gap_start_time' not in st.session_state: st.session_state.gap_start_time = time.time()
if 'show_finish_confirm' not in st.session_state: st.session_state.show_finish_confirm = False
if 'mc_options' not in st.session_state: st.session_state.mc_options = {}

# Ensure active_text_index is valid
if 'active_text_index' not in st.session_state or st.session_state.active_text_index is None:
    st.session_state.active_text_index = 0
if st.session_state.active_text_index >= len(all_texts_objs):
    st.session_state.active_text_index = 0
    reset_quiz_state()

# Load data for the active text
active_text_index = st.session_state.active_text_index
active_text_obj = all_texts_objs[active_text_index]
text_id = active_text_obj['id']
active_text_content = active_text_obj['content']

import pandas as pd
csv_file_path = 'data/app/EN_sample.csv'
words_df = pd.read_csv(csv_file_path)
words_series = words_df['WORD'].dropna()
words_to_match = words_series.tolist()
pattern_string = '|'.join([re.escape(str(word)) for word in words_to_match])
dynamic_pattern = fr'\b({pattern_string})\b'
pattern_string = '|'.join([re.escape(str(word)) for word in words_to_match])
dynamic_pattern = fr'\b({pattern_string})\b'
gap_matches = list(re.finditer(dynamic_pattern, active_text_content, re.IGNORECASE))

current_stats = all_stats.get(text_id)

# ==============================================================================
# 5. Page render
# ==============================================================================
def set_quiz_part(part_name):
    """Transitions to a new part of the quiz app."""
    st.session_state.quiz_part = part_name
    st.session_state.gap_start_time = time.time()

def start_new_exercise():
    """Resets progress and starts a new exercise for the current text."""
    chosen_exercise = st.session_state.exercise_type_selector
    reset_quiz_state() # Clear old state like gap_index, validation status, etc.
    all_stats[text_id] = initialize_stats_for_text(text_id, gap_matches, chosen_exercise)
    save_stats(all_stats, STATS_FILE)
    st.session_state.quiz_part = 'quiz'
    st.session_state.gap_start_time = time.time()

current_part_quiz_reading = st.session_state.quiz_part

match current_part_quiz_reading:
    # 5.1 Intro part
    case 'intro':
        st.header(f"Welcome to the Quiz!")
        
        ## 5.1.1 Text selection
        dots = "." * 3
        formatted_options = [f"{i+1}) {t['content'][:60].strip().replace(os.linesep, ' ')}{dots if len(t['content']) > 60 else ''}" for i, t in enumerate(all_texts_objs)]
        selected_option = st.selectbox(
            label="**1. Select a text to practice with:**",
            options=formatted_options,
            index=active_text_index,
            key='quiz_page_selector'
        )
        selected_index = formatted_options.index(selected_option)
        
        # Rerun script if new text is selected
        if selected_index != active_text_index:
            st.session_state.active_text_index = selected_index
            st.rerun()

        st.markdown("---")
        
        progress_status, exercise_type = check_progress(text_id, all_stats)

        ## 5.1.2 Resume exercise
        if progress_status == "in_progress":
            st.info(f"You have an exercise in progress for this text: **{exercise_type}**")
            st.button("🚀 Resume Exercise", on_click=set_quiz_part, args=('quiz',), use_container_width=True, type="primary")
            st.markdown("--- \n ### Or, Start a New Exercise")
            st.warning("Starting a new exercise will **reset** your current progress on this text.")
        
        ## 5.1.3 Start new exercise
        else:
            if progress_status == "completed":
                st.success(f"You have successfully completed the '{exercise_type}' exercise for this text. Feel free to try it again or choose a different exercise type!")
            st.subheader("Start a New Exercise")

        if not gap_matches:
            st.warning("This text does not contain any target words ('will', 'though') to create a quiz.")
        else:
            st.selectbox("**2. Choose your exercise type:**", options=EXERCISE_TYPES, key='exercise_type_selector')
            st.button("Start Exercise", on_click=start_new_exercise, use_container_width=True, type="primary" if progress_status != "in_progress" else "secondary")

    # 5.2 Quiz part
    case 'quiz':
        if not gap_matches or not current_stats:
            st.error("Something went wrong. No gaps or stats found for this quiz.")
            st.button("Return to selection", on_click=reset_quiz_state)
            st.stop()

        ## 5.2.1 Gap navigation logic
        if st.session_state.gap_index >= len(gap_matches): st.session_state.gap_index = 0
        elif st.session_state.gap_index < 0: st.session_state.gap_index = len(gap_matches) - 1

        gap_index = st.session_state.gap_index
        current_match = gap_matches[gap_index]
        correct_word = current_match.group(0)
        exercise_type = current_stats["exercise_type"]
        
        doc = nlp(active_text_content)
        sentences = list(doc.sents)

        target_sentence_index = -1
        for i, sent in enumerate(sentences):
            if sent.start_char <= current_match.start() < sent.end_char:
                target_sentence_index = i
                break
        
        full_context_for_ai = ""
        full_display_html = ""
        if target_sentence_index != -1:
            start_slice = max(0, target_sentence_index - 2)
            end_slice = min(len(sentences), target_sentence_index + 3)
            context_spans = sentences[start_slice:end_slice]
            
            window_start_char = context_spans[0].start_char
            window_end_char = context_spans[-1].end_char
            gaps_in_window = [m for m in gap_matches if window_start_char <= m.start() < window_end_char]

            html_parts = []
            ai_text_parts = []
            for i, sent_span in enumerate(context_spans):
                current_sent_index_in_doc = start_slice + i
                
                # Create text for display (with all gaps)
                display_text = sent_span.text.strip()
                matches_in_this_sentence = [m for m in gaps_in_window if sent_span.start_char <= m.start() < sent_span.end_char]
                for match in sorted(matches_in_this_sentence, key=lambda m: m.start(), reverse=True):
                    gap_placeholder = f"`{'_' * len(match.group(0))}`"
                    relative_start = match.start() - sent_span.start_char
                    relative_end = match.end() - sent_span.start_char
                    display_text = display_text[:relative_start] + gap_placeholder + display_text[relative_end:]

                # Create text for Gemini (with only the current gap)
                ai_text = sent_span.text.strip()
                if current_sent_index_in_doc == target_sentence_index:
                    relative_start = current_match.start() - sent_span.start_char
                    relative_end = current_match.end() - sent_span.start_char
                    ai_text = ai_text[:relative_start] + "[GAP]" + ai_text[relative_end:]
                ai_text_parts.append(ai_text)
                
                # Apply styling
                if current_sent_index_in_doc == target_sentence_index:
                    html_parts.append(f"<b>{display_text}</b>")
                else:
                    html_parts.append(f"<span style='opacity: 0.7;'>{display_text}</span>")
            
            full_display_html = f"<p>{' '.join(html_parts)}</p>"
            full_context_for_ai = " ".join(ai_text_parts)

        st.header(f"{exercise_type} - Gap {gap_index + 1} of {len(gap_matches)}")
        if full_display_html:
            st.markdown(full_display_html, unsafe_allow_html=True)
        st.markdown("---")

        ## 5.2.2 Exercise-specific input area
        user_guess = None
        if exercise_type == "Open Cloze":
            user_guess = st.text_input("What is the hidden word?", key=f"guess_input_{gap_index}")

        elif exercise_type == "Word Formation" or exercise_type == "Keyword Transformation":
            base_word = current_stats["gaps"][gap_index]["base_word"]
            prompt = "Transform the word in parenthesis to fit the gap:"
            if exercise_type == "Keyword Transformation":
                prompt = "Use the keyword to form the correct word for the gap:"
            st.info(f"{prompt} **({base_word})**")
            user_guess = st.text_input("Your answer:", key=f"guess_input_{gap_index}")

        elif exercise_type == "Multiple Choice Lexical Cloze":
            gap_mc_key = f"mc_options_{gap_index}"
            if gap_mc_key not in st.session_state.mc_options:
                with st.spinner("Generating choices with AI..."):
                    distractors = get_gemini_distractors(correct_word, full_context_for_ai)
                options = [correct_word] + distractors
                random.shuffle(options)
                st.session_state.mc_options[gap_mc_key] = options
            
            options = st.session_state.mc_options.get(gap_mc_key, [correct_word])
            user_guess = st.radio(
                "Select the best word to fill the gap:", options=options,
                key=f"guess_radio_{gap_index}", index=None
            )

        ## 5.2.3 Answer logic
        if st.button("Check Answer", key=f"submit_{gap_index}"):
            is_correct = user_guess is not None and user_guess.strip().lower() == correct_word.lower()
            elapsed_time = time.time() - st.session_state.gap_start_time
            
            current_gap_stats = current_stats["gaps"][gap_index]
            current_gap_stats["guesses"] += 1
            current_gap_stats["time_seconds"] += elapsed_time
            current_stats["total_guesses"] += 1
            current_stats["total_time_seconds"] += elapsed_time

            if is_correct:
                st.session_state.validation_status[gap_index] = 'correct'
                current_gap_stats["status"] = "correct"
                st.balloons()
            else:
                st.session_state.validation_status[gap_index] = 'incorrect'
                if current_gap_stats["status"] != 'correct':
                    current_gap_stats["status"] = "incorrect"
            
            save_stats(all_stats, STATS_FILE)
            st.session_state.gap_start_time = time.time()
            st.rerun()

        ## x5.2.4 Display validation result
        validation_result = st.session_state.validation_status.get(gap_index)
        if validation_result == 'correct': st.success(f"✅ Correct! The word is **'{correct_word}'**.")
        elif validation_result == 'incorrect': st.error(f"❌ Not quite. Please try again or move to the next gap.")
        st.markdown("---")

        ## 5.2.5 Finish control
        def update_time_and_navigate(direction):
            elapsed_time = time.time() - st.session_state.gap_start_time
            current_stats["gaps"][gap_index]["time_seconds"] += elapsed_time
            current_stats["total_time_seconds"] += elapsed_time
            save_stats(all_stats, STATS_FILE)
            st.session_state.gap_index += direction
            st.session_state.gap_start_time = time.time()

        def update_time_before_exit():
            """Saves the time spent on the current gap before finishing or aborting."""
            elapsed_time = time.time() - st.session_state.gap_start_time
            current_stats["gaps"][gap_index]["time_seconds"] += elapsed_time
            current_stats["total_time_seconds"] += elapsed_time
            save_stats(all_stats, STATS_FILE)

        def handle_finish():
            """Checks if all answers are correct and decides whether to show confirmation."""
            update_time_before_exit()
            all_correct = all(g['status'] == 'correct' for g in current_stats['gaps'])
            st.session_state.perfect_finish = all_correct
            if all_correct:
                set_quiz_part('outro')
            else:
                st.session_state.show_finish_confirm = True

        def handle_next_or_finish():
            """Navigates to the next gap or triggers finish logic on the last gap."""
            is_last_gap = st.session_state.gap_index == len(gap_matches) - 1
            if is_last_gap:
                handle_finish()
            else:
                update_time_and_navigate(1)

        c1, c2 = st.columns(2)
        c1.button("⬅️ Previous Gap", on_click=update_time_and_navigate, args=(-1,), use_container_width=True, disabled=(gap_index == 0))
        
        is_last_gap = (gap_index == len(gap_matches) - 1)
        next_button_text = "Finish" if is_last_gap else "Next Gap ➡️"
        c2.button(next_button_text, on_click=handle_next_or_finish, use_container_width=True, type="primary")
        st.markdown("---")

        def handle_abort():
            """Immediately exits to the summary screen."""
            update_time_before_exit()
            st.session_state.perfect_finish = False
            set_quiz_part('outro')

        col1, col2 = st.columns(2)
        col1.button("🏁 Finish Exercise", on_click=handle_finish, use_container_width=True)
        col2.button("🛑 Abort Exercise", on_click=handle_abort, use_container_width=True, type="secondary")

        if st.session_state.show_finish_confirm:
            unanswered_count = sum(1 for g in current_stats['gaps'] if g['status'] == 'unanswered')
            incorrect_count = sum(1 for g in current_stats['gaps'] if g['status'] == 'incorrect')
            warning_message = "Are you sure you want to finish?"
            if unanswered_count > 0: warning_message += f" You still have **{unanswered_count} unanswered** gaps."
            if incorrect_count > 0: warning_message += f" You have **{incorrect_count} incorrect** answers."
            st.warning(warning_message)
            b1, b2 = st.columns(2)
            if b1.button("Yes, finish now", use_container_width=True, type="primary"):
                st.session_state.show_finish_confirm = False; set_quiz_part('outro'); st.rerun()
            if b2.button("No, I want to continue", use_container_width=True):
                st.session_state.show_finish_confirm = False; st.rerun()
        
        with st.expander("Show current statistics"):
            total_seconds = current_stats["total_time_seconds"]
            minutes, seconds = divmod(total_seconds, 60)
            stat_col1, stat_col2 = st.columns(2)
            stat_col1.metric("Total Time Spent", f"{int(minutes):02d}:{int(seconds):02d}")
            stat_col2.metric("Total Guesses Made", current_stats["total_guesses"])

    # 5.3 Outro part
    case 'outro':
        # Animation depending on success rate
        if st.session_state.get('perfect_finish', False):
            st.header("Exercise Complete! 🎉")
            st.balloons()
        else:
            st.header("Exercise Summary")

        # Statistics
        correct_count = sum(1 for g in current_stats['gaps'] if g['status'] == 'correct')
        incorrect_count = sum(1 for g in current_stats['gaps'] if g['status'] == 'incorrect')
        unanswered_count = len(gap_matches) - correct_count - incorrect_count
        total_seconds = current_stats["total_time_seconds"]
        minutes, seconds = divmod(total_seconds, 60)
        
        st.subheader(f"Final Summary for '{current_stats.get('exercise_type', 'Quiz')}'")
        c1, c2, c3 = st.columns(3)
        c1.metric("✅ Correct Answers", f"{correct_count}/{len(gap_matches)}")
        c2.metric("❌ Incorrect / Skipped", f"{incorrect_count + unanswered_count}/{len(gap_matches)}")
        c3.metric("⏱️ Total Time", f"{int(minutes):02d}:{int(seconds):02d}")
        
        st.markdown("---")
        
        # Return button
        st.button("↩️ Return to Main Menu", on_click=reset_quiz_state, use_container_width=True, type="primary")