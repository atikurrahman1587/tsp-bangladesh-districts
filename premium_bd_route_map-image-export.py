import json
import time
import os
import folium

from shapely.geometry import shape
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from branca.element import Figure

GEOJSON_FILE = "gadm41_BGD_2.json"
PATH_FILE = "nearest_path.txt"

HTML_OUTPUT = "premium_bd_route_map_A3.html"
PNG_OUTPUT = "premium_bd_route_map_A3.png"

POSTER_WIDTH = 3508
POSTER_HEIGHT = 4961

PIN_WIDTH = 58
PIN_HEIGHT = 78
PIN_INNER = 38
PIN_FONT = 16

DISTRICT_LABEL_WIDTH = 130
DISTRICT_LABEL_HEIGHT = 22
DISTRICT_LABEL_FONT = 12

DIVISION_COLORS = {
    "Dhaka": "#16a085",
    "Chittagong": "#e74c3c",
    "Rajshahi": "#e74c3c",
    "Rangpur": "#13a85b",
    "Khulna": "#f1c40f",
    "Barisal": "#7ac943",
    "Sylhet": "#7ac943",
    "Mymensingh": "#f4c542",
}


def get_division_color(feature):
    division = feature["properties"]["NAME_1"]
    return DIVISION_COLORS.get(division, "#cccccc")


def export_a3_png(html_file, png_file):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument(f"--window-size={POSTER_WIDTH},{POSTER_HEIGHT}")
    options.add_argument("--disable-gpu")
    options.add_argument("--hide-scrollbars")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.get("file://" + os.path.abspath(html_file))
    time.sleep(40)

    driver.save_screenshot(png_file)
    driver.quit()

    print(f"A3 PNG saved: {png_file}")


with open(PATH_FILE, "r", encoding="utf-8") as f:
    path_text = f.read().strip()

PATH = [x.strip() for x in path_text.split("->") if x.strip()]

if len(PATH) < 2:
    raise ValueError("Path must contain at least 2 districts.")

with open(GEOJSON_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

districts = {}

for feature in data["features"]:
    name = feature["properties"]["NAME_2"]
    geom = shape(feature["geometry"]).buffer(0)

    districts[name] = {
        "feature": feature,
        "centroid": [geom.centroid.y, geom.centroid.x],
    }

missing = [d for d in PATH if d not in districts]

if missing:
    print("Districts not found:")
    for d in missing:
        print("-", d)
    raise SystemExit

start_node = PATH[0]
end_node = PATH[-1]
route_points = [districts[d]["centroid"] for d in PATH]


fig = Figure(width=POSTER_WIDTH, height=POSTER_HEIGHT)

m = folium.Map(
    location=[23.6850, 90.3563],
    zoom_start=7,
    tiles=None,
    control_scale=False,
    prefer_canvas=True,
    width=POSTER_WIDTH,
    height=POSTER_HEIGHT
)

fig.add_child(m)


folium.GeoJson(
    data,
    name="Bangladesh Districts",
    style_function=lambda feature: {
        "fillColor": get_division_color(feature),
        "color": "#333333",
        "weight": 1.5,
        "fillOpacity": 0.95,
    },
    tooltip=folium.GeoJsonTooltip(
        fields=["NAME_2", "NAME_1"],
        aliases=["District:", "Division:"],
        sticky=True
    )
).add_to(m)


folium.PolyLine(
    route_points,
    color="#8b0000",
    weight=18,
    opacity=0.25,
).add_to(m)

folium.PolyLine(
    route_points,
    color="#ff0000",
    weight=8,
    opacity=0.95,
    tooltip="Route"
).add_to(m)


# ---------- CENTERED DISTRICT NAME LABELS ----------
for district, info in districts.items():
    district_label = f"""
    <div style="
        width: {DISTRICT_LABEL_WIDTH}px;
        height: {DISTRICT_LABEL_HEIGHT}px;
        line-height: {DISTRICT_LABEL_HEIGHT}px;
        text-align: center;

        background: transparent;
        border: none;
        box-shadow: none;
        text-shadow: none;
        outline: none;

        padding: 0;
        margin: 0;

        font-size: {DISTRICT_LABEL_FONT}px;
        font-weight: 800;
        color: #111111;
        white-space: nowrap;
        font-family: Arial, sans-serif;

        pointer-events: none;
    ">
        {district}
    </div>
    """

    folium.Marker(
        location=info["centroid"],
        icon=folium.DivIcon(
            html=district_label,
            icon_size=(DISTRICT_LABEL_WIDTH, DISTRICT_LABEL_HEIGHT),
            icon_anchor=(DISTRICT_LABEL_WIDTH // 2, DISTRICT_LABEL_HEIGHT // 2),
            class_name="district-name-label"
        )
    ).add_to(m)


# ---------- LARGE NUMBERED PIN MARKERS ----------
for index, district in enumerate(PATH, start=1):
    location = districts[district]["centroid"]

    if district == start_node and district == end_node:
        bg = "#6a040f"
        label = "S/E"
    elif district == start_node:
        bg = "#006400"
        label = "S"
    elif district == end_node:
        bg = "#d00000"
        label = "E"
    else:
        bg = "#2d9cdb"
        label = str(index)

    inner_left = (PIN_WIDTH - PIN_INNER) // 2
    inner_top = (PIN_WIDTH - PIN_INNER) // 2

    marker_html = f"""
    <div style="
        position: relative;
        width: {PIN_WIDTH}px;
        height: {PIN_HEIGHT}px;
        font-family: Arial;
    ">
        <div style="
            background: {bg};
            width: {PIN_WIDTH}px;
            height: {PIN_WIDTH}px;
            border-radius: 50% 50% 50% 0;
            transform: rotate(-45deg);
            border: 6px solid white;
            box-shadow: 0 6px 18px rgba(0,0,0,0.42);
            box-sizing: border-box;
        "></div>

        <div style="
            position: absolute;
            top: {inner_top}px;
            left: {inner_left}px;
            width: {PIN_INNER}px;
            height: {PIN_INNER}px;
            border-radius: 50%;
            background: white;
            color: {bg};
            text-align: center;
            line-height: {PIN_INNER}px;
            font-weight: bold;
            font-size: {PIN_FONT}px;
            z-index: 10;
        ">
            {label}
        </div>
    </div>
    """

    folium.Marker(
        location=location,
        popup=f"<b>{index}. {district}</b>",
        tooltip=f"{index}. {district}",
        icon=folium.DivIcon(
            html=marker_html,
            icon_size=(PIN_WIDTH, PIN_HEIGHT),
            icon_anchor=(PIN_WIDTH // 2, PIN_HEIGHT)
        )
    ).add_to(m)


# ---------- ANIMATED TRAVERSAL FOR HTML ----------
animated_js = f"""
<script>
document.addEventListener("DOMContentLoaded", function() {{
    setTimeout(function() {{
        var route = {route_points};
        var map = {m.get_name()};

        var traveledLine = L.polyline([], {{
            color: '#ff0000',
            weight: 12,
            opacity: 1
        }}).addTo(map);

        var movingPin = L.divIcon({{
            className: '',
            iconSize: [70, 94],
            iconAnchor: [35, 94],
            html: `
                <div style="
                    position: relative;
                    width: 70px;
                    height: 94px;
                    font-family: Arial;
                ">
                    <div style="
                        background: #00b050;
                        width: 70px;
                        height: 70px;
                        border-radius: 50% 50% 50% 0;
                        transform: rotate(-45deg);
                        border: 7px solid white;
                        box-shadow: 0 6px 20px rgba(0,0,0,0.45);
                        box-sizing: border-box;
                    "></div>

                    <div id="moving-pin-number" style="
                        position: absolute;
                        top: 16px;
                        left: 16px;
                        width: 38px;
                        height: 38px;
                        border-radius: 50%;
                        background: white;
                        color: #00b050;
                        text-align: center;
                        line-height: 38px;
                        font-weight: bold;
                        font-size: 16px;
                        z-index: 10;
                    ">1</div>
                </div>
            `
        }});

        var movingMarker = L.marker(route[0], {{
            icon: movingPin
        }}).addTo(map);

        var index = 0;

        function move() {{
            if (index < route.length) {{
                traveledLine.addLatLng(route[index]);
                movingMarker.setLatLng(route[index]);

                var numberEl = document.getElementById("moving-pin-number");
                if (numberEl) {{
                    numberEl.innerText = index + 1;
                }}

                index++;
                setTimeout(move, 500);
            }}
        }}

        move();
    }}, 2000);
}});
</script>
"""

m.get_root().html.add_child(folium.Element(animated_js))


title_html = f"""
<div style="
    position: fixed;
    top: 55px;
    left: 75px;
    z-index: 9999;
    background: rgba(255,255,255,0.96);
    padding: 28px 36px;
    border-radius: 22px;
    box-shadow: 0 10px 32px rgba(0,0,0,0.25);
    font-family: Arial, sans-serif;
    min-width: 560px;
">
    <div style="font-size: 20px; color: #006400; font-weight: bold;">
        BANGLADESH DISTRICT ROUTE MAP
    </div>

    <h2 style="margin: 10px 0 12px 0; font-size: 38px; color: #111;">
        Nearest Neighbor Route
    </h2>

    <div style="font-size: 23px; color: #333; line-height: 1.45;">
        <b>Start:</b> {start_node}<br>
        <b>End:</b> {end_node}<br>
        <b>Total route stops:</b> {len(PATH)}<br>
        <b>Unique districts:</b> {len(set(PATH))}<br>
    </div>
</div>
"""

m.get_root().html.add_child(folium.Element(title_html))


legend_html = """
<div style="
    position: fixed;
    bottom: 65px;
    left: 75px;
    z-index: 9999;
    background: rgba(255,255,255,0.96);
    padding: 24px 32px;
    border-radius: 20px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.22);
    font-family: Arial;
    font-size: 22px;
    line-height: 1.45;
">
    <b>Legend</b><br>
    <span style="color:#16a085;">●</span> Dhaka Division<br>
    <span style="color:#e74c3c;">●</span> Chittagong/Rajshahi<br>
    <span style="color:#f1c40f;">●</span> Khulna/Mymensingh<br>
    <span style="color:#7ac943;">●</span> Barisal/Sylhet<br>
    <span style="color:#ff0000;">━</span> Traversal Line<br>
    <span style="color:#00b050;">●</span> Animated Traversal Point
</div>
"""

m.get_root().html.add_child(folium.Element(legend_html))


m.fit_bounds([
    [20.5, 88.0],
    [26.8, 92.8]
])

m.save(HTML_OUTPUT)

print(f"HTML map saved: {HTML_OUTPUT}")

export_a3_png(HTML_OUTPUT, PNG_OUTPUT)