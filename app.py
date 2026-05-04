import json
import urllib.request

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import folium
from streamlit_folium import st_folium

DATA_URL = "data/gini_data.csv"
GEOJSON_URL = "https://raw.githubusercontent.com/python-visualization/folium/main/examples/data/world-countries.json"
WID_COL = "Gini according to the World Inequality Database"
WB_COL = "Gini according to the World Bank"

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_URL)
    return df

@st.cache_data
def load_geojson():
    with urllib.request.urlopen(GEOJSON_URL) as response:
        geojson = json.load(response)
    return geojson


df = load_data()
geojson = load_geojson()

@st.cache_data
def get_country_code(country_name, geojson_data):
    normalized = country_name.strip().lower()
    features = geojson_data.get("features", [])

    for feature in features:
        name = feature.get("properties", {}).get("name", "")
        if name.strip().lower() == normalized:
            return feature.get("id")

    alternate_names = {
        "united states": "United States of America",
        "russia": "Russian Federation",
        "south korea": "Korea, Republic of",
        "north korea": "Korea, Democratic People's Republic of",
        "czech republic": "Czechia",
        "ivory coast": "Côte d'Ivoire",
        "venezuela": "Venezuela (Bolivarian Republic of)",
        "tanzania": "Tanzania, United Republic of",
        "laos": "Lao People's Democratic Republic",
        "moldova": "Republic of Moldova",
    }
    if normalized in alternate_names:
        desired = alternate_names[normalized].strip().lower()
        for feature in features:
            name = feature.get("properties", {}).get("name", "")
            if name.strip().lower() == desired:
                return feature.get("id")

    for feature in features:
        name = feature.get("properties", {}).get("name", "")
        if name and (normalized in name.strip().lower() or name.strip().lower() in normalized):
            return feature.get("id")

    return None

country_codes = {
    entity: get_country_code(entity, geojson)
    for entity in df["Entity"].dropna().unique()
}
df["Code"] = df["Entity"].map(country_codes)

st.title("Gini Inequality Dashboard")
st.sidebar.header("Filters")

entities = df["Entity"].dropna().unique()

countries = st.sidebar.multiselect(
    "Select countries",
    sorted(entities),
    default=sorted(entities),
)

year_min = int(df["Year"].min())
year_max = int(df["Year"].max())
years = st.sidebar.slider(
    "Select year range",
    year_min,
    year_max,
    (2000, 2020),
    step=1,
)

filtered = df[
    df["Entity"].isin(countries) &
    df["Year"].between(years[0], years[1])
]

if filtered.empty:
    st.warning("No data available for the selected countries or year range.")
    st.stop()

st.subheader("Inequality Over Time")
fig, ax = plt.subplots()
for country in countries:
    country_data = filtered[filtered["Entity"] == country]
    ax.plot(country_data["Year"], country_data[WID_COL], label=country)

ax.set_xlabel("Year")
ax.set_ylabel("Gini (WID)")
ax.legend()
ax.grid(True)
st.pyplot(fig)

st.subheader("WID vs World Bank Gini")
scatter_data = filtered.dropna(subset=[WID_COL, WB_COL])
fig, ax = plt.subplots()
ax.scatter(scatter_data[WID_COL], scatter_data[WB_COL], alpha=0.75)
ax.set_xlabel("Gini according to the World Inequality Database")
ax.set_ylabel("Gini according to the World Bank")
ax.set_title("WID vs World Bank Gini")
ax.grid(True)
st.pyplot(fig)

st.subheader("Top Countries by Latest WID Gini")
latest_year = filtered["Year"].max()
latest = filtered[filtered["Year"] == latest_year]
top = latest.sort_values(by=WID_COL, ascending=False).head(10)
fig, ax = plt.subplots()
ax.barh(top["Entity"][::-1], top[WID_COL][::-1])
ax.set_xlabel("Gini (WID)")
ax.set_title(f"Top 10 countries in {latest_year}")
st.pyplot(fig)

st.subheader("Interactive WID Map")
map_data = filtered.dropna(subset=["Code", WID_COL]).groupby(["Code", "Entity"], as_index=False)[WID_COL].mean()
if map_data.empty:
    st.warning("No geographic data available for the selected filters.")
else:
    m = folium.Map(location=[20, 0], zoom_start=2, tiles="CartoDB positron")
    folium.Choropleth(
        geo_data=geojson,
        name="choropleth",
        data=map_data,
        columns=["Code", WID_COL],
        key_on="feature.id",
        fill_color="YlGnBu",
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name="Average WID Gini",
        nan_fill_color="transparent",
    ).add_to(m)
    tooltip = folium.GeoJson(
        geojson,
        style_function=lambda feature: {
            "fillOpacity": 0,
            "color": "transparent",
        },
        tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["Country:"], labels=True),
    )
    tooltip.add_to(m)
    st_folium(m, width=700, height=450)

st.subheader("WID Gini Distribution")
fig, ax = plt.subplots()
ax.hist(filtered[WID_COL].dropna(), bins=10, color="#1f77b4", edgecolor="black")
ax.set_xlabel("Gini (WID)")
ax.set_ylabel("Frequency")
st.pyplot(fig)

