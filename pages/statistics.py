# Libraries
from pathlib import Path

import plotly.express as px 
import streamlit as st

# Own modules & packages
from src.navbar import custom_sidebar
from src.utils import load_css, load_json, process_stats_to_df

# ==============================================================================
# 0. Load
# ==============================================================================

# Navbar 
current_page = Path(__file__).stem
custom_sidebar(current_page)

# Styles
load_css(".streamlit/style.css")

# Text & Stats
USER_DATA = "data/user/"
TEXTS_FILE = USER_DATA + "texts.json" # load as list
STATS_FILE = USER_DATA + "stats.json" # load as dict

# ==============================================================================
# 1. Get data
# ==============================================================================

st.title("Performance Statistics")

# Get data as dataframe
texts_data = load_json(TEXTS_FILE, list)
all_stats_data = load_json(STATS_FILE)

df = process_stats_to_df(texts_data, all_stats_data)
if df.empty:
    st.warning("No statistics found. Please complete some exercises first.")
    st.stop()
    
# ==============================================================================
# 2. Display sidebar filters
# ==============================================================================

# Filter pane in navbar
st.sidebar.header("Filters")

# Filter by text
text_options = sorted(df['text_label'].unique())
selected_texts = st.sidebar.multiselect("Text", options=text_options, default=text_options)

# Filter by exercise
type_options = sorted(df['exercise_type'].unique())
selected_types = st.sidebar.multiselect("Exercise Type", options=type_options, default=type_options)

# Filter by gap word
word_options = sorted(df['word'].unique())
selected_words = st.sidebar.multiselect("Gap Word", options=word_options, default=word_options)

# Filter by status
status_options = sorted(df['status'].unique())
selected_statuses = st.sidebar.multiselect("Status", options=status_options, default=status_options)

# Apply filters
filtered_df = df[
    df['text_label'].isin(selected_texts) &
    df['exercise_type'].isin(selected_types) &
    df['word'].isin(selected_words) &
    df['status'].isin(selected_statuses)
]

if filtered_df.empty:
    st.warning("No data matches the current filter selection."); st.stop()

# ==============================================================================
# 3. Display overall performance
# ==============================================================================

# Title
st.header("Overall Performance")

# Precalculation
answered_gaps = filtered_df[filtered_df['status'] != 'unanswered']
correct_gaps = answered_gaps[answered_gaps['status'] == 'correct']

# Calculate Metrics
accuracy = (len(correct_gaps) / len(answered_gaps)) * 100 if not answered_gaps.empty else 0
avg_guesses = filtered_df['guesses'].mean()
avg_time = filtered_df['time_seconds'].mean()

# Display metrics in columns
col1, col2, col3 = st.columns(3)

col1.metric("Overall Accuracy", f"{accuracy:.1f}%")
col2.metric("Avg. Guesses per Gap", f"{avg_guesses:.2f}")
col3.metric("Avg. Time per Gap", f"{avg_time:.2f}s")

# ==============================================================================
# 4. Display visualizations with subhears/tabs
# ==============================================================================

# Title
st.header("Visualizations")

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["Performance by Type", "Trends Across Texts", "Heatmaps", "Status Breakdown"])

## Tab 1: Performance by exercise type
with tab1:
    st.subheader("Performance by Exercise Type")
    type_perf_df = filtered_df.groupby('exercise_type').agg(
        accuracy=('is_correct', lambda x: x.sum() / len(x) if len(x) > 0 else 0),
        avg_guesses=('guesses', 'mean')
    ).reset_index()
    type_perf_df['accuracy'] *= 100
    fig_type = px.bar(
        type_perf_df, x='exercise_type', y=['accuracy', 'avg_guesses'],
        barmode='group', title="Accuracy vs. Average Guesses by Exercise Type",
        labels={'value': 'Value', 'exercise_type': 'Exercise Type', 'variable': 'Metric'}
    )
    st.plotly_chart(fig_type, use_container_width=True)

## Tab 2: Trends across texts
with tab2:
    st.subheader("Performance Across Texts")
    trend_df = filtered_df.groupby('text_label').agg(
        avg_guesses=('guesses', 'mean'),
        avg_time=('time_seconds', 'mean'),
        accuracy=('is_correct', 'mean')
    ).reset_index()
    trend_df['accuracy'] *= 100
    fig_line = px.line(
        trend_df, x='text_label', y=['avg_guesses', 'avg_time'],
        title="Average Guesses and Time per Gap Across Texts",
        labels={'value': 'Average Value', 'text_label': 'Text', 'variable': 'Metric'},
        markers=True
    )
    st.plotly_chart(fig_line, use_container_width=True)

## Tab 3: Heatmaps
with tab3:
    st.subheader("Performance Heatmap")
    try:
        pivot_guesses = filtered_df.pivot_table(index='exercise_type', columns='word', values='guesses', aggfunc='mean')
        fig_heatmap = px.imshow(
            pivot_guesses, text_auto=".2f", aspect="auto",
            color_continuous_scale="Reds",
            labels=dict(x="Gap Word", y="Exercise Type", color="Avg. Guesses"),
            title="Heatmap of Average Guesses"
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)
    except Exception:
        st.warning("Could not generate heatmap. Not enough diverse data for the current filter selection.")

## Tab 4: Status breakdown
with tab4:
    st.subheader("Breakdown by Status")
    status_counts = filtered_df['status'].value_counts().reset_index()
    fig_pie = px.pie(
        status_counts, values='count', names='status',
        title="Overall Distribution of Gap Statuses",
        color_discrete_map={'correct': 'green', 'incorrect': 'red', 'unanswered': 'grey'}
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# Display raw data
with st.expander("View Filtered Raw Data"):
    st.dataframe(filtered_df)