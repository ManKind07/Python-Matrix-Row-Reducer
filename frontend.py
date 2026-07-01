import streamlit as st
import requests
import pandas as pd

# Set page config for a wider layout
st.set_page_config(page_title="Matrix Reducer", layout="wide")

st.title("🧮 Concurrent Matrix Row Reducer")
st.write("Enter your matrices below and send them to the FastAPI backend for parallel processing.")

# --- Sidebar Controls ---
with st.sidebar:
    st.header("Settings")
    num_matrices = st.number_input("Number of Matrices", min_value=1, max_value=10, value=2)
    backend_url = st.text_input("FastAPI Backend URL", value="http://127.0.0.1:8000/solve")

# --- Matrix Input Section ---
matrices_payload = []

# Create tabs for a cleaner UI if there are many matrices
tabs = st.tabs([f"Matrix {i+1}" for i in range(int(num_matrices))])

for i, tab in enumerate(tabs):
    with tab:
        col1, col2 = st.columns(2)
        rows = col1.number_input(f"Rows", min_value=1, max_value=10, value=3, key=f"rows_{i}")
        cols = col2.number_input(f"Columns", min_value=1, max_value=10, value=4, key=f"cols_{i}")
        
        # Initialize an empty dataframe with zeros based on selected dimensions
        df = pd.DataFrame(0, index=range(rows), columns=range(cols))
        
        st.write("Edit the matrix values below:")
        # Display the interactive data grid
        edited_df = st.data_editor(df, key=f"grid_{i}", use_container_width=True)
        
        # Convert the dataframe back to a standard Python list of lists
        matrices_payload.append(edited_df.values.tolist())

# --- Submission & Display ---
st.divider()

if st.button("🚀 Calculate RREF Concurrently", type="primary"):
    with st.spinner("Sending to backend..."):
        payload = {"matrices": matrices_payload}
        
        try:
            # Send the POST request to the FastAPI server
            response = requests.post(backend_url, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                st.success(f"Successfully processed {len(data['results'])} matrices!")
                
                # Display results in expanders to keep the UI clean
                for result in data["results"]:
                    with st.expander(f"View Steps for Matrix {result['matrix_id']}", expanded=True):
                        # Use st.code to preserve the monospaced text alignment
                        st.code(result["log"], language="text")
            else:
                st.error(f"Backend Error {response.status_code}: {response.text}")
                
        except requests.exceptions.ConnectionError:
            st.error("⚠️ Could not connect to the backend. Is your FastAPI server running?")