import json
import time
import folium
from shapely.geometry import shape
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

GEOJSON_FILE = "gadm41_BGD_2.json"
PATH_FILE = "nearest_path.txt"
HTML_OUTPUT = "satkhira_modern_path_map.html"
PNG_OUTPUT = "satkhira_modern_path_map.png"


# ---------- LOAD PATH ----------
with open(PATH_FILE, "r", encoding="utf-8") as f:
    path_text = f.read().strip()

PATH = [x.strip() for x in path_text.split("->") if x.strip()]

if len(PATH) < 2:
    raise ValueError("Path must contain at least 2 districts.")


# ---------- LOAD GEOJSON ----------
with open(GEOJSON_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

districts = {}

for feature in data["features"]:
    name = feature["properties"]["NAME_2"]
    geom = shape(feature["geometry"]).buffer(0)

    districts[name] = {
        "geometry": geom,
        "feature": feature,
        "centroid": [geom.centroid.y, geom.centroid.x],
    }


# ---------- VALIDATE PATH ----------
missing = [d for d in PATH if d not in districts]

if missing:
    print("These districts were not found in GeoJSON:")
    for d in missing:
        print("-", d)
    raise SystemExit


# ---------- MAP CENTER ----------
center_lat = sum(districts[d]["centroid"][0] for d in PATH) / len(PATH)
center_lon = sum(districts[d]["centroid"][1] for d in PATH) / len(PATH)

m = folium.Map(
    location=[23.6850, 90.3563],   # Bangladesh center
    zoom_start=7,
    tiles=None,
    control_scale=True
)

# Modern map tiles
folium.TileLayer(
    tiles="CartoDB positron",
    name="Modern Light Map",
    control=True
).add_to(m)

folium.TileLayer(
    tiles="OpenStreetMap",
    name="OpenStreetMap",
    control=True
).add_to(m)


# ---------- DRAW ALL DISTRICTS ----------
folium.GeoJson(
    data,
    name="All Bangladesh Districts",
    style_function=lambda feature: {
        "fillColor": "#d9d9d9",
        "color": "#777777",
        "weight": 0.7,
        "fillOpacity": 0.18,
    },
    tooltip=folium.GeoJsonTooltip(
        fields=["NAME_2", "NAME_1"],
        aliases=["District:", "Division:"]
    )
).add_to(m)


# ---------- HIGHLIGHT PATH DISTRICTS ----------
path_set = set(PATH)
start_node = PATH[0]
end_node = PATH[-1]

for district in PATH:
    feature = districts[district]["feature"]

    if district == start_node and district == end_node:
        fill_color = "#7b2cbf"   # purple if start=end
        border_color = "#3c096c"
    elif district == start_node:
        fill_color = "#2ecc71"   # green start
        border_color = "#145a32"
    elif district == end_node:
        fill_color = "#e74c3c"   # red end
        border_color = "#7b241c"
    else:
        fill_color = "#f39c12"   # orange path
        border_color = "#b9770e"

    folium.GeoJson(
        feature,
        name=f"Path District - {district}",
        style_function=lambda feature, fill_color=fill_color, border_color=border_color: {
            "fillColor": fill_color,
            "color": border_color,
            "weight": 3,
            "fillOpacity": 0.45,
        },
        tooltip=district
    ).add_to(m)


# ---------- ROUTE POINTS ----------
route_points = [districts[d]["centroid"] for d in PATH]


# ---------- DRAW MAIN ROUTE LINE ----------
folium.PolyLine(
    route_points,
    color="#1f77b4",
    weight=5,
    opacity=0.85,
    tooltip="TSP Approximation Route"
).add_to(m)


# ---------- ANIMATED ROUTE ----------
animated_js = f"""
<script>
setTimeout(function() {{
    var route = {route_points};

    var animatedLine = L.polyline([], {{
        color: '#005eff',
        weight: 7,
        opacity: 0.95
    }}).addTo({m.get_name()});

    var index = 0;

    function animateRoute() {{
        if (index < route.length) {{
            animatedLine.addLatLng(route[index]);
            index++;
            setTimeout(animateRoute, 650);
        }}
    }}

    animateRoute();
}}, 1200);
</script>
"""

m.get_root().html.add_child(folium.Element(animated_js))


# ---------- ADD NUMBERED MARKERS ----------
for index, district in enumerate(PATH, start=1):
    location = districts[district]["centroid"]

    if district == start_node and district == end_node:
        color = "purple"
        label = "START / END"
    elif district == start_node:
        color = "green"
        label = "START"
    elif district == end_node:
        color = "red"
        label = "END"
    else:
        color = "blue"
        label = f"STOP {index}"

    popup_html = f"""
    <div style="font-family: Arial; font-size: 14px;">
        <b>{label}</b><br>
        {index}. {district}
    </div>
    """

    folium.Marker(
        location=location,
        popup=popup_html,
        tooltip=f"{index}. {district}",
        icon=folium.Icon(color=color, icon="map-marker")
    ).add_to(m)


# ---------- ADD TITLE ----------
title_html = f"""
<div style="
    position: fixed;
    top: 20px;
    left: 50px;
    z-index: 9999;
    background: white;
    padding: 14px 18px;
    border-radius: 12px;
    box-shadow: 0 3px 14px rgba(0,0,0,0.25);
    font-family: Arial;
">
    <h3 style="margin: 0;">Nearest Neighbor District Route</h3>
    <p style="margin: 6px 0 0 0;">
        {start_node} → ... → {end_node}
    </p>
    <p style="margin: 4px 0 0 0; font-size: 12px; color: #555;">
        Total stops: {len(PATH)}
    </p>
</div>
"""

m.get_root().html.add_child(folium.Element(title_html))


# ---------- FIT MAP TO ROUTE ----------
m.fit_bounds(route_points)

folium.LayerControl().add_to(m)

m.save(HTML_OUTPUT)

print(f"HTML map saved: {HTML_OUTPUT}")


# ---------- EXPORT PNG ----------
options = webdriver.ChromeOptions()
options.add_argument("--headless=new")
options.add_argument("--window-size=1400,1000")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

driver.get("file://" + __import__("os").path.abspath(HTML_OUTPUT))

time.sleep(4)

driver.save_screenshot(PNG_OUTPUT)
driver.quit()

print(f"PNG map saved: {PNG_OUTPUT}")