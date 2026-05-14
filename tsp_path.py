import json
import math
import networkx as nx
from shapely.geometry import shape

FILE_NAME = "gadm41_BGD_2.json"
START_NODE = "Dhaka"
OUTPUT_FILE = "nearest_path.txt"


def haversine(lon1, lat1, lon2, lat2):
    R = 6371
    lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )

    return 2 * R * math.asin(math.sqrt(a))


def distance_between(a, b, centroids):
    lon1, lat1 = centroids[a]
    lon2, lat2 = centroids[b]
    return haversine(lon1, lat1, lon2, lat2)


with open(FILE_NAME, "r", encoding="utf-8") as f:
    data = json.load(f)

centroids = {}

for feature in data["features"]:
    name = feature["properties"]["NAME_2"]
    geom = shape(feature["geometry"]).buffer(0)
    c = geom.centroid
    centroids[name] = (c.x, c.y)

district_names = sorted(centroids.keys())

if START_NODE not in district_names:
    raise ValueError(f"{START_NODE} not found in GeoJSON")

G = nx.complete_graph(district_names)

for a, b in G.edges():
    G[a][b]["weight"] = distance_between(a, b, centroids)


cycle = nx.approximation.traveling_salesman_problem(
    G,
    weight="weight",
    cycle=True,
    method=nx.approximation.greedy_tsp
)

# Remove duplicate final start if exists
if cycle[0] == cycle[-1]:
    cycle = cycle[:-1]

# Rotate so Dhaka starts first
start_index = cycle.index(START_NODE)
cycle = cycle[start_index:] + cycle[:start_index]

# Return to Dhaka
cycle.append(START_NODE)

total_distance = 0
for a, b in zip(cycle, cycle[1:]):
    total_distance += distance_between(a, b, centroids)

print(f"Total districts: {len(district_names)}")
print(f"Unique visited: {len(set(cycle))}")
print()
print("TSP approximate route:")
print("->".join(cycle))
print()
print(f"Total distance: {round(total_distance, 2)} km")

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("->".join(cycle))

print()
print(f"Saved path: {OUTPUT_FILE}")