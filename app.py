import streamlit as st
from streamlit_ace import st_ace
from st_aggrid import AgGrid
from st_aggrid.grid_options_builder import GridOptionsBuilder
import pandas as pd
import duckdb
from pathlib import Path
import re

# --- Config ---
st.set_page_config(page_title="SliceLab", layout="wide", page_icon="assets/logo.png")

LOGO_PATH = "assets/logo.png"
DATA_DIR = Path("data/")

# --- Utility Functions ---
def load_duckdb(db_path: Path):
    """Safely connect to DuckDB or return None with Streamlit error."""
    if not db_path.exists():
        st.error(f"Database file not found: {db_path}")
        return None
    try:
        return duckdb.connect(str(db_path))
    except Exception as e:
        st.error(f"Failed to connect to DuckDB: {e}")
        return None

def execute_query(conn, query: str):
    """Run query and handle datetime conversion."""
    try:
        result = conn.execute(query).fetchdf()
        for col in result.select_dtypes(include=["datetime64[ns]"]):
            result[col] = result[col].dt.date.astype(str)
        return result, None
    except Exception as e:
        return None, str(e)

def convert_df_to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")

def format_week(week: str) -> str:
    # return re.sub(r"challenge(\d+)", r"challenge \1", week, flags=re.IGNORECASE)
    return str(week.split("_")[1])

def unformat_week(week_label: str) -> str:
    # return re.sub(r"challenge\s*(\d+)", r"challenge\1", week_label, flags=re.IGNORECASE)
    return f"challenge_{week_label}"

def format_sql_error(error_msg: str) -> str:
    """Clean up common DuckDB SQL errors."""
    if not error_msg:
        return ""
    error_msg = re.sub(r"duckdb\.Error: ", "", error_msg, flags=re.IGNORECASE)
    error_msg = error_msg.replace("Catalog Error", "Table or column not found")
    error_msg = error_msg.replace("Parser Error", "Syntax error in your SQL query")
    error_msg = error_msg.replace("Binder Error", "Invalid column or reference")
    return error_msg

def clean_display(df: pd.DataFrame, grid_height=300, key=None):
    """Display a clean AgGrid table without index or weird columns."""
    df = df.reset_index(drop=True)
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_pagination(enabled=True)
    gb.configure_default_column(editable=False, groupable=True)
    grid_options = gb.build()
    AgGrid(
        df,
        gridOptions=grid_options,
        height=grid_height,
        fit_columns_on_grid_load=True,
        key=key,
    )

# --- Sidebar ---
# st.sidebar.image(LOGO_PATH, width=100)
week_dirs = sorted(
    [d.name for d in DATA_DIR.iterdir() if d.is_dir() and d.name.lower().startswith("challenge")]
)
clean_weeks = [format_week(w) for w in week_dirs]
print(clean_weeks)
st.sidebar.title('SliceLab: An interactive playground by Slice & Dice')
week_selection = st.sidebar.selectbox("Select Challenge #", clean_weeks)
selected_week_dir = DATA_DIR / unformat_week(week_selection)

# --- Session State ---
if "query_history" not in st.session_state:
    st.session_state.query_history = []
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "last_query" not in st.session_state:
    st.session_state.last_query = ""
if "selected_table" not in st.session_state:
    st.session_state.selected_table = None

# Sidebar: Query History
st.sidebar.subheader("Query History")
if st.session_state.query_history:
    for q in reversed(st.session_state.query_history):
        st.sidebar.code(q, language="sql")
else:
    st.sidebar.info("No queries run yet.")

# --- Header ---
st.title(f"🧪 SliceLab")
# st.markdown(f"Challenge #{week_selection}")
# st.markdown("💡 **Goal:** Understand the challenge objective here. Replace this with each week's goal.")

# --- Challenge Breakdown ---
md_file = selected_week_dir / "challenge.md"
if md_file.exists():
    with st.expander("Show Challenge Breakdown"):
        with open(md_file, "r") as f:
            st.markdown(f.read(), unsafe_allow_html=True)
else:
    st.info("No challenge breakdown available for this week.")

# --- Database & ERD ---
db_files = list(selected_week_dir.glob("*.duckdb"))
if not db_files:
    db_files = list(selected_week_dir.glob("*.db"))  # fallback
db_path = db_files[0] if db_files else None
conn = load_duckdb(db_path) if db_path else None

erd_file = selected_week_dir / "erd.png"
if erd_file.exists() and st.checkbox("Show ERD"):
    st.image(str(erd_file), use_container_width=False)

# --- Dataset Preview (button-based table selector) ---
if conn:
    try:
        tables = [t[0] for t in conn.execute("SHOW TABLES").fetchall()]
    except Exception as e:
        st.error(f"Could not list tables: {e}")
        tables = []

    if tables:
        st.subheader("📚 Available Tables")
        cols = st.columns(min(4, len(tables)))  # display buttons in up to 4 columns

        for i, table in enumerate(tables):
            if cols[i % len(cols)].button(f"📊 {table}", key=f"btn_{table}"):
                st.session_state.selected_table = table

        if st.session_state.selected_table:
            try:
                selected_table = st.session_state.selected_table
                st.markdown(f"### 🧾 Preview: `{selected_table}` (first 10 rows)")
                preview = conn.execute(f"SELECT * FROM {selected_table} LIMIT 10").fetchdf()
                for col in preview.select_dtypes(include=["datetime64[ns]"]):
                    preview[col] = preview[col].dt.date.astype(str)
                clean_display(preview, grid_height=250, key=f"grid_{selected_table}")
            except Exception as e:
                st.error(f"Error loading preview: {e}")
        else:
            st.info("Select a table above to preview its data.")
    else:
        st.warning("No tables found in the database.")
else:
    tables = []

# --- SQL Editor ---
st.subheader("SQL Editor")
default_table = tables[0] if tables else "your_table"
default_query = st.session_state.last_query or f"SELECT * FROM {default_table} LIMIT 10;"
query = st_ace(
    value=default_query,
    language="sql",
    theme="idle_fingers",
    height=400,
    key="sql_editor"
)

# --- Run Query ---
if st.button("Run Query") and conn:
    if query.strip():
        st.session_state.query_history.append(query)
        st.session_state.last_query = query
        with st.spinner("Running query..."):
            result, error = execute_query(conn, query)
            if error:
                st.error(f"❌ {format_sql_error(error)}")
                st.session_state.last_result = None
            else:
                st.success("✅ Query executed successfully!")
                st.session_state.last_result = result
    else:
        st.warning("Please write a SQL query before running.")

# --- Show Query Results (persistent) ---
if st.session_state.last_result is not None:
    st.subheader("Query Results")
    clean_display(st.session_state.last_result, key="query_result_grid")
    st.download_button(
        label="Download Results as CSV",
        data=convert_df_to_csv(st.session_state.last_result),
        file_name="query_results.csv",
        mime="text/csv",
    )

# --- Optional: Show last query ---
if st.session_state.query_history:
    st.subheader("Last Query Used")
    st.code(st.session_state.query_history[-1], language="sql")


# --- Example SQL Reference ---
# SELECT
#     m.movie_id,
#     m.title,
#     m.genre,
#     CAST((julianday(bo.box_office_date) - julianday(m.release_date))/7 + 1 AS INTEGER) AS week_number,
#     bo.revenue_millions,
#     bo.screens,
#     AVG(r.rating) AS avg_rating_this_week,
#     COUNT(r.rating_id) AS num_ratings_this_week
# FROM movies m
# JOIN box_office bo ON m.movie_id = bo.movie_id
# LEFT JOIN ratings r 
#       ON r.movie_id = m.movie_id
#      AND r.rating_date BETWEEN bo.box_office_date AND DATE(bo.box_office_date,'+6 days')
# GROUP BY m.movie_id, week_number
# ORDER BY m.movie_id, week_number;
