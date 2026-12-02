import pandas as pd
import streamlit as st

import data_prep


@st.cache_data(show_spinner="Loading and preparing the retail data...")
def load_data():
    """Load the cleaned CSV from data/ (relative path) and build the dashboard tables. Cached."""
    path = data_prep.CLEAN_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"{path.name} was not found in data/. Put the Kaggle CSV in data/raw/ and run `python prepare_data.py`."
        )
    clean = pd.read_csv(path, dtype={"invoice": str, "stock_code": str, "description": str, "country": str})
    return data_prep.build_dataset(clean)
