import nh3
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="IGS Dashboard", layout="wide")
st.title("IGS Dashboard: California Census Tracts")
st.markdown("Visualize social and economic indicators for low- and high-income neighborhoods.")

LOW_INCOME_TRACTS = {
    "06037102107",
    "06065045117",
    "06059099251",
    "06001400300",
    "06073008339",
}


@st.cache_data
def login_to_api(username, password, api_url="http://localhost:8000/token"):
    try:
        response = requests.post(api_url, data={"username": username, "password": password}, timeout=5)
        response.raise_for_status()
        return response.json()["access_token"]
    except requests.RequestException as e:
        st.error(f"Login failed: {str(e)}")
        return None


@st.cache_data
def fetch_api_data(token, api_url="http://localhost:8000/tracts/"):
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(api_url, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        for item in data:
            item["census_tract"] = nh3.clean(item["census_tract"])
        return pd.DataFrame(data)
    except requests.RequestException as e:
        st.error(f"API error: {str(e)}")
        return None


@st.cache_data
def fetch_current_user(token, api_url="http://localhost:8000/users/me"):
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(api_url, headers=headers, timeout=5)
        response.raise_for_status()
        return response.json().get("username")
    except requests.RequestException:
        return None


# Sidebar Login
st.sidebar.header("Login")
username = st.sidebar.text_input("Username")
password = st.sidebar.text_input("Password", type="password")

if st.sidebar.button("Login"):
    token = login_to_api(username, password)
    if token:
        st.session_state.token = token
        st.sidebar.success("Login successful!")
    else:
        st.stop()

if "token" not in st.session_state:
    st.warning("Please log in via the sidebar to access data.")
    st.stop()

active_user = fetch_current_user(st.session_state.token)
if active_user:
    st.sidebar.info(f"Signed in as: **{active_user}**")

df = fetch_api_data(st.session_state.token)
if df is None or df.empty:
    st.stop()

# Data structure: Sorted list of unique census tracts
tract_list = sorted(list(df["census_tract"]))
st.write(f"**Available Census Tracts:** {', '.join(tract_list)}")

# Sidebar Filters
st.sidebar.header("Filters")
selected_tract = st.sidebar.selectbox("Select Census Tract", ["All"] + tract_list)
min_inclusion = st.sidebar.slider("Minimum Inclusion Score", 0, 100, 0)

filtered_df = df[df["inclusion_score"] >= min_inclusion]
if selected_tract != "All":
    filtered_df = filtered_df[filtered_df["census_tract"] == selected_tract]

# Primary Layout (Table + Scatter Plot)
col1, col2 = st.columns(2)
with col1:
    st.subheader("Census Tract Data")
    st.dataframe(filtered_df, use_container_width=True)

with col2:
    st.subheader("Inclusion vs. Growth")
    fig_scatter = px.scatter(
        filtered_df,
        x="inclusion_score",
        y="growth_score",
        color="census_tract",
        hover_data=["economy_score", "community_score"],
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

# Part 7 Challenge 3: Bar chart of average scores using list comprehension
st.subheader("Average IGS Scores: Low-Income vs. High-Income Tracts")
records = df.to_dict(orient="records")
low_income_rows = [r for r in records if r["census_tract"] in LOW_INCOME_TRACTS]
high_income_rows = [r for r in records if r["census_tract"] not in LOW_INCOME_TRACTS]

score_cols = ["inclusion_score", "growth_score", "economy_score", "community_score"]
comparison_data = []

for label, group in [("Low-Income Tracts", low_income_rows), ("High-Income Tracts", high_income_rows)]:
    if group:
        for col in score_cols:
            avg_val = sum(r[col] for r in group) / len(group)
            comparison_data.append({"Group": label, "Metric": col, "Average Score": round(avg_val, 2)})

if comparison_data:
    comp_df = pd.DataFrame(comparison_data)
    fig_bar = px.bar(
        comp_df,
        x="Metric",
        y="Average Score",
        color="Group",
        barmode="group",
        title="Mean Indicator Comparison Across Socioeconomic Tiers",
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# Ethics & Privacy Notice (Part 5 & Part 6)
st.divider()
st.caption(
    "**Data Ethics & Privacy Notice:** IGS data is aggregated and anonymized at the census-tract level "
    "to protect individual privacy. Because transaction-based metrics can underrepresent unbanked or "
    "transient populations in low-income tracts, scores should be paired with public housing and demographic datasets."
)