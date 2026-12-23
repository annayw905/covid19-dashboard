import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# 1. Page configuration
st.set_page_config(
    page_title="Global COVID-19 Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("Global COVID-19 Dashboard")
st.markdown(
    "Explore and compare reported COVID-19 cases "
    "and deaths across countries and regions."
)

# 2. Load data
@st.cache_data
def load_data():
    path = Path(__file__).parent / "covid_cleaned.csv"
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values(["Country/Region", "Date"])

df = load_data()

# 3. Sidebar controls
st.sidebar.header("Dashboard Settings")

countries = sorted(df["Country/Region"].unique())

selected_countries = st.sidebar.multiselect(
    "Select countries or regions",
    options=countries,
    default=["US", "China", "United Kingdom"]
)

outcome = st.sidebar.radio(
    "Select outcome",
    ["Confirmed Cases", "Deaths"]
)

count_type = st.sidebar.radio(
    "Select count type",
    ["Daily", "Cumulative"]
)

start_date = df["Date"].min().date()
end_date = df["Date"].max().date()

date_range = st.sidebar.date_input(
    "Select date range",
    value=(start_date, end_date),
    min_value=start_date,
    max_value=end_date
)

moving_average = st.sidebar.checkbox(
    "Show 7-day moving average",
    value=False,
    disabled=(count_type == "Cumulative")
)

# 4. Determine outcome variable
if outcome == "Confirmed Cases":
    column = count_type + "_Cases"
else:
    column = count_type + "_Deaths"

# 5. Filter selected countries
if not selected_countries:
    st.warning("Please select at least one country.")
    st.stop()

if len(date_range) != 2:
    st.warning("Please select a start and end date.")
    st.stop()

filtered = df[
    df["Country/Region"].isin(selected_countries)
].copy()

# Calculate moving average before filtering dates
plot_column = column

if moving_average and count_type == "Daily":
    filtered["Moving_Average"] = (
        filtered.groupby("Country/Region")[column]
        .transform(
            lambda x: x.rolling(7, min_periods=7).mean()
        )
    )
    plot_column = "Moving_Average"

filtered = filtered[
    (filtered["Date"] >= pd.Timestamp(date_range[0])) &
    (filtered["Date"] <= pd.Timestamp(date_range[1]))
].copy()

if filtered.empty:
    st.warning("No data available for this selection.")
    st.stop()

# 6. Summary statistics
st.subheader("Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Selected Countries/Regions",
    len(selected_countries)
)

col2.metric(
    "Days Selected",
    (date_range[1] - date_range[0]).days + 1
)

if count_type == "Daily":
    peak = filtered[plot_column].max()
    col3.metric(
        "Highest Daily Count (One Country)",
        f"{peak:,.0f}" if pd.notna(peak) else "N/A"
    )
else:
    total = (
        filtered.groupby("Country/Region")[column]
        .last().sum()
    )
    col3.metric(
        "Combined Cumulative Count",
        f"{total:,.0f}"
    )

# 7. Interactive visualization
st.subheader("COVID-19 Trends")

chart_title = f"{count_type} COVID-19 {outcome}"

if moving_average and count_type == "Daily":
    chart_title += " (7-Day Moving Average)"

fig = px.line(
    filtered,
    x="Date",
    y=plot_column,
    color="Country/Region",
    title=chart_title,
    labels={
        "Date": "Date",
        plot_column: chart_title,
        "Country/Region": "Country/Region"
    },
    template="plotly_white"
)

fig.update_layout(
    hovermode="x unified",
    height=550
)

fig.update_xaxes(rangeslider_visible=True)

st.plotly_chart(fig, use_container_width=True)

# 8. Country-level summary table
st.subheader("Country-Level Summary")

summary = (
    filtered.groupby("Country/Region")
    .agg(
        Cumulative_Cases=("Cumulative_Cases", "last"),
        Cumulative_Deaths=("Cumulative_Deaths", "last"),
        Average_Daily_Cases=("Daily_Cases", "mean"),
        Average_Daily_Deaths=("Daily_Deaths", "mean")
    )
    .reset_index()
)

summary = summary.round(2)

st.caption(
    "Cumulative counts are as of the selected end date. "
    "Daily averages are calculated over the selected period."
)

st.dataframe(summary, use_container_width=True,
             hide_index=True)

# 9. Download data
st.subheader("Download Data")

st.download_button(
    label="Download Selected Data (CSV)",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="covid_selected_data.csv",
    mime="text/csv"
)

# 10. Instructions and limitations
st.divider()

with st.expander("How to Use This Dashboard"):
    st.markdown("""
    1. Select one or more countries or regions.
    2. Choose confirmed cases or deaths.
    3. Choose daily or cumulative counts.
    4. Adjust the date range.
    5. Optionally enable the 7-day moving average.
    6. Hover over the graph to examine specific values.
    7. Download the selected data for further analysis.
    """)

with st.expander("Data Source and Limitations"):
    st.markdown("""
    **Data source:** Johns Hopkins University Center for
    Systems Science and Engineering (JHU CSSE).

    **Coverage:** January 22, 2020 – March 9, 2023.

    Provincial and regional records were aggregated
    to the country level. Daily counts were calculated
    from differences in consecutive cumulative counts.

    This dashboard displays historical reported counts,
    not real-time surveillance data. Reporting practices,
    testing availability, retrospective corrections and
    population sizes differ across countries.

    Absolute counts should not be interpreted as
    population-adjusted incidence or mortality rates.
    """)

    st.markdown(
        "[Original JHU CSSE Dataset]"
        "(https://github.com/CSSEGISandData/COVID-19)"
    )
