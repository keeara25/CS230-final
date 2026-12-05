"""
Name: [Your Name]
Section: [Your Section]
Dataset: power_plants_6_countries.csv (Global Power Plant Database subset)
App URL: [Add Streamlit Cloud URL after deployment]
Description: An interactive dashboard for exploring national power mixes, user-defined 
clean energy shares, and large power plant locations using Streamlit, Matplotlib, and PyDeck.
LLMs Used: Gemini
References: Global Power Plant Database (World Resources Institute) & Lecture Notes
"""

import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import streamlit as st

# Page configuration (matching lecture style)
st.set_page_config(page_title="Global Clean Power Explorer", layout="wide")

# Load data with caching
@st.cache_data
def load_data(filepath="power_plants_6_countries.csv"):
  data = pd.read_csv(filepath)
  data["primary_fuel"] = data["primary_fuel"].str.strip()
  data["country_long"] = data["country_long"].str.strip()
  return data


df = load_data()

# Consistent dictionary for fuel colors (similar to st_sidebar.py and st_stocks.py)
FUEL_COLORS = {
    "Solar": "#FDB813",
    "Wind": "#00A8E8",
    "Hydro": "#0077B6",
    "Nuclear": "#9B5DE5",
    "Biomass": "#2A9D8F",
    "Geothermal": "#E76F51",
    "Wave and Tidal": "#48CAE4",
    "Storage": "#8D99AE",
    "Gas": "#F4A261",
    "Oil": "#E63946",
    "Coal": "#2B2D42",
    "Waste": "#6D597A",
    "Cogeneration": "#B5838D",
    "Other": "#ADB5BD",
}

# Default clean fuels list
DEFAULT_CLEAN_FUELS = ["Solar", "Wind", "Hydro", "Nuclear", "Geothermal", "Wave and Tidal"]
all_fuels = sorted(df["primary_fuel"].unique())

# --- HELPER FUNCTIONS (matching lecture style: def, loops, stats) ---


def calculate_country_stats(subset_df):
  """Calculate basic summary statistics for the dataset subset."""
  total_plants = len(subset_df)
  total_cap = subset_df["capacity_mw"].sum()
  avg_cap = subset_df["capacity_mw"].mean()
  num_countries = subset_df["country_long"].nunique()
  return total_plants, total_cap, avg_cap, num_countries


def create_power_mix_chart(subset_df, selected_countries, unit_mode):
  """Create stacked bar chart of capacity by fuel using matplotlib."""
  pivot_df = subset_df.pivot_table(
      index="country_long",
      columns="primary_fuel",
      values="capacity_mw",
      aggfunc="sum",
      fill_value=0,
  )

  # Re-index to ensure all selected countries are present
  pivot_df = pivot_df.reindex(selected_countries, fill_value=0)

  if unit_mode == "% of Total":
    pivot_df = pivot_df.div(pivot_df.sum(axis=1), axis=0) * 100
    ylabel = "Share of Capacity (%)"
  else:
    ylabel = "Total Capacity (MW)"

  fig, ax = plt.subplots(figsize=(10, 5))
  bottom = None

  # For loop to stack bars by fuel, using consistent colors
  for fuel in pivot_df.columns:
    color = FUEL_COLORS.get(fuel, "#ADB5BD")
    values = pivot_df[fuel]
    ax.bar(
        pivot_df.index,
        values,
        bottom=bottom,
        label=fuel,
        color=color,
        edgecolor="white",
    )
    if bottom is None:
      bottom = values
    else:
      bottom = bottom + values

  ax.set_title(f"Power Plant Capacity by Fuel ({unit_mode})", fontsize=14)
  ax.set_xlabel("Country", fontsize=12)
  ax.set_ylabel(ylabel, fontsize=12)
  ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", title="Fuel Type")
  plt.xticks(rotation=15)
  plt.tight_layout()
  return fig


def create_clean_share_chart(subset_df, clean_fuels_list):
  """Calculate clean share percentage per country and return a ranked bar chart."""
  # Add boolean column for clean vs fossil
  subset_df = subset_df.copy()
  subset_df["is_clean"] = subset_df["primary_fuel"].isin(clean_fuels_list)

  grouped = (
      subset_df.groupby("country_long")
      .agg(total_cap=("capacity_mw", "sum"), clean_cap=("capacity_mw", lambda x: x[subset_df.loc[x.index, "is_clean"]].sum()))
      .reset_index()
  )

  grouped["clean_share"] = (grouped["clean_cap"] / grouped["total_cap"]) * 100
  grouped = grouped.sort_values(by="clean_share", ascending=False)

  fig, ax = plt.subplots(figsize=(10, 5))
  bars = ax.bar(
      grouped["country_long"],
      grouped["clean_share"],
      color="#2A9D8F",
      edgecolor="black",
  )
  ax.set_title("Clean Energy Share (%) by Country (User Defined)", fontsize=14)
  ax.set_xlabel("Country", fontsize=12)
  ax.set_ylabel("Clean Share (%)", fontsize=12)
  ax.set_ylim(0, 100)

  # Add text labels on top of bars using a for loop
  for bar in bars:
    height = bar.get_height()
    ax.annotate(
        f"{height:.1f}%",
        xy=(bar.get_x() + bar.get_width() / 2, height),
        xytext=(0, 3),  # 3 points vertical offset
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=10,
    )

  plt.xticks(rotation=15)
  plt.tight_layout()
  return fig, grouped


# --- SIDEBAR (ALWAYS VISIBLE) ---
st.sidebar.title("⚡ Clean Power Explorer")
st.sidebar.caption("Energy Policy Decision Support System")

page = st.sidebar.radio(
    "Select Page:",
    ["Overview", "Power Mix", "Clean Share", "Big Plants and Map"],
)

st.sidebar.markdown("---")
st.sidebar.subheader("Global Filters")

all_countries = sorted(df["country_long"].unique())
selected_countries = st.sidebar.multiselect(
    "Select countries:", options=all_countries, default=all_countries
)

min_capacity = st.sidebar.slider(
    "Minimum plant capacity (MW):", 0.0, 1000.0, 0.0, 10.0
)

# Apply global filters using boolean filtering
filtered_df = df[
    (df["country_long"].isin(selected_countries))
    & (df["capacity_mw"] >= min_capacity)
]


# --- PAGE 1: OVERVIEW / ABOUT ---
if page == "Overview":
  st.title("Project Overview: National Power Mixes")
  st.write(
      "Welcome! This application is designed for energy policy analysts and students "
      "to explore power plant generation capacity, compare fuel portfolios, and evaluate "
      "clean energy shares across major nations."
  )

  if filtered_df.empty:
    st.warning(
        "No plants match your current sidebar filters. Please adjust your selections."
    )
  else:
    # Use st.columns for headline metrics (matching lecture style)
    total_plants, total_cap, avg_cap, num_countries = calculate_country_stats(
        filtered_df
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Plants", f"{total_plants:,}")
    col2.metric("Total Capacity", f"{total_cap/1000:,.1f} GW")
    col3.metric("Average Capacity", f"{avg_cap:,.1f} MW")
    col4.metric("Countries", f"{num_countries}")

    st.markdown("---")
    st.subheader("How to Read This Dashboard & Cautions")
    st.info(
        """
        * **Capacity vs. Generation:** Capacity (MW) measures maximum potential output under ideal conditions, 
          not actual electricity generated (GWh) over a year. Solar and wind have lower capacity factors than coal or nuclear.
        * **Subjective Clean Definitions:** On the *Clean Share* page, you choose which fuels count as clean (e.g., deciding whether nuclear counts).
        * **Dataset Scope:** These findings reflect 11,323 power plants across 6 countries in the Global Power Plant Database.
        """
    )


# --- PAGE 2: POWER MIX (QUESTION 1) ---
elif page == "Power Mix":
  st.title("Question 1: Power Mix by Fuel Type")
  st.write(
      "Compare how different countries distribute their power generation capacity across various fuel sources."
  )

  if filtered_df.empty:
    st.warning("No plants match your filters.")
  else:
    col_ctrl1, col_ctrl2 = st.columns(2)
    unit_mode = col_ctrl1.radio(
        "Select Unit Display:", ["Total Capacity (MW)", "% of Total"]
    )

    st.markdown("---")

    # Display chart
    fig = create_power_mix_chart(filtered_df, selected_countries, unit_mode)
    st.pyplot(fig)

    st.write(
        "**Context & Interpretation:** Fossil fuels (coal, gas, oil) dominate historical baseload capacity in "
        "several regions, while hydro and wind lead renewable deployment depending on geographic advantages."
    )

    if st.checkbox("Show raw data table behind chart"):
      pivot_table = filtered_df.pivot_table(
          index="country_long",
          columns="primary_fuel",
          values="capacity_mw",
          aggfunc="sum",
          fill_value=0,
      )
      st.dataframe(pivot_table)


# --- PAGE 3: CLEAN SHARE (QUESTION 2 - CORE PROJECT QUESTION) ---
elif page == "Clean Share":
  st.title("Question 2: Clean Share Ranking Under Your Definition")
  st.write(
      "**Central Question:** How clean is each country under your definition of clean? "
      "Use the multi-select below to set your own criteria for which fuels count as clean."
  )

  # User input for clean fuels (checkboxes/multiselect)
  selected_clean_fuels = st.multiselect(
      "Select which fuels count as CLEAN:",
      options=all_fuels,
      default=DEFAULT_CLEAN_FUELS,
  )

  st.markdown("---")

  if filtered_df.empty:
    st.warning("No plants match your filters.")
  elif not selected_clean_fuels:
    st.warning("Please select at least one fuel type as clean above.")
  else:
    fig, ranked_df = create_clean_share_chart(filtered_df, selected_clean_fuels)
    st.pyplot(fig)

    st.subheader("Clean Share Summary Table")
    display_table = ranked_df.rename(
        columns={
            "country_long": "Country",
            "total_cap": "Total Capacity (MW)",
            "clean_cap": "Clean Capacity (MW)",
            "clean_share": "Clean Share (%)",
        }
    )
    display_table["Total Capacity (MW)"] = display_table["Total Capacity (MW)"].map("{:,.1f}".format)
    display_table["Clean Capacity (MW)"] = display_table["Clean Capacity (MW)"].map("{:,.1f}".format)
    display_table["Clean Share (%)"] = display_table["Clean Share (%)"].map("{:.1f}%".format)

    st.table(display_table.reset_index(drop=True))

    st.info(
        "**Borderline Fuels Note:** Depending on whether you include nuclear or biomass as clean, rankings "
        "shift dramatically. Nuclear provides massive zero-carbon baseload in countries like France, "
        "while biomass is treated differently across environmental frameworks."
    )


# --- PAGE 4: BIG PLANTS AND MAP (QUESTION 3) ---
elif page == "Big Plants and Map":
  st.title("Question 3: Largest Power Plants & Geographic Map")
  st.write(
      "Explore the largest individual power plants in your filtered selection, view their capacity share, "
      "and examine their geographic distribution."
  )

  col_top1, col_top2 = st.columns(2)
  top_n = col_top1.slider("Show Top N Largest Plants:", 5, 50, 10)
  fuel_filter = col_top2.selectbox(
      "Filter by specific fuel (or All):", ["All"] + all_fuels
  )

  map_df = filtered_df.copy()
  if fuel_filter != "All":
    map_df = map_df[map_df["primary_fuel"] == fuel_filter]

  if map_df.empty:
    st.warning(
        "No plants match these filters, try lowering the minimum capacity or broadening fuel selections."
    )
  else:
    # Sort and get top N
    top_plants = map_df.sort_values(by="capacity_mw", ascending=False).head(top_n)

    st.subheader(f"Top {top_n} Largest Plants")
    st.dataframe(
        top_plants[
            [
                "name",
                "country_long",
                "primary_fuel",
                "capacity_mw",
                "commissioning_year",
            ]
        ].reset_index(drop=True)
    )

    # Calculate share of total filtered capacity held by these top plants
    total_subset_cap = filtered_df["capacity_mw"].sum()
    top_cap_sum = top_plants["capacity_mw"].sum()
    share_pct = (top_cap_sum / total_subset_cap) * 100 if total_subset_cap > 0 else 0
    st.metric(
        f"Capacity Share of These Top {top_n} Plants", f"{share_pct:.1f}%"
    )

    st.markdown("---")
    st.subheader("Geographic Distribution Map (PyDeck)")

    # Color code markers based on whether fuel is clean or fossil
    clean_set = set(DEFAULT_CLEAN_FUELS)


    def get_color_rgb(fuel):
      if fuel in clean_set:
        return [42, 157, 143, 180]  # Green for clean
      else:
        return [230, 57, 70, 180]  # Red for fossil/other


    map_df["color"] = map_df["primary_fuel"].apply(get_color_rgb)
    # Scale radius relative to capacity
    map_df["radius"] = (map_df["capacity_mw"] ** 0.5) * 500

    view_state = pdk.ViewState(
        latitude=map_df["latitude"].mean(),
        longitude=map_df["longitude"].mean(),
        zoom=3,
        pitch=0,
    )

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[longitude, latitude]",
        get_radius="radius",
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
    )

    tool_tip = {
        "html": (
            "<b>Plant Name:</b> {name}<br/><b>Country:</b>"
            " {country_long}<br/><b>Fuel:</b>"
            " {primary_fuel}<br/><b>Capacity:</b> {capacity_mw} MW"
        ),
        "style": {"backgroundColor": "#2B2D42", "color": "white"},
    }

    deck_map = pdk.Deck(
        map_style="mapbox://styles/mapbox/light-v9",
        initial_view_state=view_state,
        layers=[layer],
        tooltip=tool_tip,
    )

    st.pydeck_chart(deck_map)
    st.caption(
        "Green circles represent clean energy plants (by default), red circles represent fossil/other fuels."
        " Circle size scales with plant capacity (MW)."
    )