##[DEPLOY] AUGMENT: Configured relative file path 'power_plants_6_countries.csv' and requirements.txt for Streamlit Community Cloud deployment
"""
CS 230 Final Project
Developing an Interactive Data Explorer with an AI Coding Partner
Keeara Valencia
Section 6
Title: Global Power Plants Data Explorer
App URL: https://cs230-final-keearav.streamlit.app/
Dataset: Global Power Plants (World Resources Institute)
App Description: A web app to explore power plants across six countries, compare 
clean energy to fossil fuels, check out top fuel shares, and map out big wind and solar farms.
LLM Used: Gemini
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import pydeck as pdk

#Loading the data set into pandas
def load_data():
    df = pd.read_csv("power_plants_6_countries.csv")
    return df

df = load_data()

#App Title and intro
st.title("Global Power Plants Data Explorer")
st.markdown("""
Welcome! This app helps clean-energy advocates and environmental researchers explore how different countries 
generate their electricity, comparing renewable energy sources against fossil fuels and mapping out large-scale installations.
""")

st.sidebar.header("Navigation & Filters")

# #[DICT_DRIVEN] AUGMENT: Added custom dictionary mapping individual fuel types into broader energy categories for grouping
FUEL_CATEGORIES = {
    "Renewable (Green)": ["Solar", "Wind", "Hydro", "Geothermal", "Wave and Tidal", "Biomass"],
    "Fossil Fuels": ["Coal", "Gas", "Oil"],
    "Other / Nuclear": ["Nuclear", "Waste", "Other", "Storage", "Cogeneration"]}

#Sidebar Input 1: Country Selection (using .unique())
all_countries = sorted(df["country_long"].unique())
selected_countries = st.sidebar.multiselect(
    "Select Country/Countries for Comparison:",
    options=all_countries,
    default=["United Kingdom", "Germany"])

#Check if user selected countries; handling the empty cases as needed
if not selected_countries:
    st.warning("Please select at least one country from the sidebar to start exploring!")
    st.stop()

#Filter DataFrame by user selection
filtered_df = df[df["country_long"].isin(selected_countries)].copy()

# #[STR_CLEAN] IDENTIFY & EXPLAIN
#AI wrote this line to clean messy text in the primary_fuel column before grouping.
#It converts entries to strings, strips extra spaces, and converts them to Title Case so
#duplicates like "solar" and "Solar" combine properly.
#Example: "wind" becomes "Wind"
filtered_df["primary_fuel"] = filtered_df["primary_fuel"].astype(str).str.strip().str.title()

#Assign broader energy categories for analysis
def categorize_fuel(fuel):
    for cat, fuels in FUEL_CATEGORIES.items():
        if fuel in fuels:
            return cat
    return "Other / Nuclear"

filtered_df["fuel_category"] = filtered_df["primary_fuel"].apply(categorize_fuel)

#QUESTION 1: Average Sizes of Green vs Fossil Plants

st.header("1. Renewable vs. Fossil Fuel Plant Capacity Comparison")
st.write("Comparing the average generation capacity (in MW) between green energy sources and fossil fuels across your selected countries.")

#Group data by country and fuel category
q1_data = filtered_df.groupby(["country_long", "fuel_category"])["capacity_mw"].mean().unstack(fill_value=0)

##[REUSE_FUNC] REVISE / REWRITE: Replaced AI's basic plt.bar() call with a reusable function featuring a default colormap parameter
#Original AI code:
#fig, ax = plt.subplots()
#q1_data.plot(kind="bar", ax=ax)

def plot_grouped_barchart(data, title, ylabel, xlabel="Country", colors=["gray", "blue", "green"], rot=0):
    fig, ax = plt.subplots(figsize=(10, 5))
    data.plot(kind="bar", ax=ax, color=colors, edgecolor="black")
    ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.set_xlabel(xlabel, fontsize=12)
    plt.xticks(rotation=rot)
    ax.grid(axis="y", linestyle="--", alpha=0.7)
    plt.tight_layout()
    return fig



fig1 = plot_grouped_barchart(
    q1_data, 
    "Average Plant Capacity: Renewables vs. Fossils (MW)", 
    "Average Capacity (MW)"
)
st.pyplot(fig1)

#QUESTION 2: #1 Fuel Type & Percentage Share in Single Country
st.header("2. Dominant Fuel Share Analysis")

single_country = st.sidebar.selectbox("Choose a country for deep-dive analysis (Q2 & Q3):", options=selected_countries)

st.write(f"Analyzing the power generation breakdown and top fuel source in **{single_country}**.")

country_df = filtered_df[filtered_df["country_long"] == single_country]
fuel_totals = country_df.groupby("primary_fuel")["capacity_mw"].sum().sort_values(ascending=False)
total_country_capacity = fuel_totals.sum()

if total_country_capacity > 0:
    top_fuel = fuel_totals.index[0]
    top_fuel_capacity = fuel_totals.iloc[0]
    top_fuel_pct = (top_fuel_capacity / total_country_capacity) * 100

    col1, col2, col3 = st.columns(3)
    col1.metric("Top Fuel Type", top_fuel)
    col2.metric("Total Capacity", f"{total_country_capacity:,.1f} MW")
    col3.metric("Top Fuel Share", f"{top_fuel_pct:.1f}%")

    #Build summary list of dictionaries
    summary_list = [
        {"Fuel": fuel, "Capacity (MW)": cap, "Share (%)": (cap / total_country_capacity) * 100}
        for fuel, cap in fuel_totals.items()]
    
    summary_df = pd.DataFrame(summary_list)
    st.dataframe(summary_df.style.format({"Capacity (MW)": "{:,.1f}", "Share (%)": "{:.1f}%"}))


    st.subheader(f"Average Plant Capacity by Fuel Type in {single_country}")
    avg_fuel_size = country_df.groupby("primary_fuel")["capacity_mw"].mean().sort_values(ascending=False)
    
    #Reusing the reusable function here
    fig2 = plot_grouped_barchart(
    avg_fuel_size,
    f"Average Plant Size by Fuel Type in {single_country} (MW)",
    "Average Capacity (MW)",
    xlabel="Primary Fuel Type",
    colors=["skyblue"],
    rot=45)
    
    st.pyplot(fig2)

else:
    st.info(f"No capacity data available for {single_country}.")

#QUESTION 3: PyDeck Map of Giant Wind & Solar Farms

st.header("3. Large-Scale Wind & Solar Mapping")
st.sidebar.subheader("Map Filters (Q3)")
min_capacity = st.sidebar.slider("Minimum Plant Capacity (MW):", min_value=10, max_value=500, value=50, step=10)

st.write(f"Mapping renewable power plants (Solar and Wind) in **{single_country}** with a capacity of **at least {min_capacity} MW**.")

#Filter for wind and solar above threshold, using conditionals (pd.notna) to exclude missing coordinates
map_df = country_df[
    (country_df["primary_fuel"].isin(["Solar", "Wind"])) & 
    (country_df["capacity_mw"] >= min_capacity) &
    (pd.notna(country_df["latitude"])) &
    (pd.notna(country_df["longitude"]))]

##[MANUAL_CALC] AUGMENT: Added a manual loop to find max capacity and verified it matches Pandas .max()
max_cap_manual = 0
for cap in map_df["capacity_mw"]:
    if cap > max_cap_manual:
        max_cap_manual = cap

max_cap_pandas = map_df["capacity_mw"].max() if not map_df.empty else 0

if not map_df.empty:
    st.success(f"Found {len(map_df)} matching renewable plants! (Max capacity: {max_cap_manual:,.1f} MW | Pandas check: {max_cap_pandas:,.1f} MW)")

    #PyDeck Map Setup
    view_state = pdk.ViewState(
        latitude=map_df["latitude"].mean(),
        longitude=map_df["longitude"].mean(),
        zoom=5,
        pitch=30)

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[longitude, latitude]",
        get_radius="capacity_mw * 100",
        get_color="[0, 150, 255, 160]",
        pickable=True,
        auto_highlight=True)

    tool_tip = {
        "html": "<b>Plant Name:</b> {name} <br/>"
                "<b>Primary Fuel:</b> {primary_fuel} <br/>"
                "<b>Capacity:</b> {capacity_mw} MW",
        "style": {"backgroundColor": "steelblue", "color": "white"}}

    r = pdk.Deck(
        map_style="light",
        initial_view_state=view_state,
        layers=[layer],
        tooltip=tool_tip)

    st.pydeck_chart(r)
else:
    st.warning(f"No solar or wind plants found with capacity >= {min_capacity} MW in {single_country}. Try lowering the slider!")