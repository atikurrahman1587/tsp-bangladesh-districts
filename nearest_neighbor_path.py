import json
import math
from shapely.geometry import shape

FILE_NAME = "gadm41_BGD_2.json"
START_NODE = "Satkhira"
END_NODE = "Satkhira"


# ---------- DISTANCE FUNCTION ----------
def haversine(lon1, lat1, lon2, lat2):
    R = 6371

    lon1, lat1, lon2, lat2 = map(
        math.radians,
        [lon1, lat1, lon2, lat2]
    )

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.asin(math.sqrt(a))
    return R * c


# ---------- LOAD GEOJSON ----------
with open(FILE_NAME, "r", encoding="utf-8") as f:
    data = json.load(f)

districts = {}

for feature in data["features"]:
    name = feature["properties"]["NAME_2"]
    geom = shape(feature["geometry"]).buffer(0)
    districts[name] = geom

district_names = sorted(districts.keys())


# ---------- CREATE CENTROIDS ----------
centroids = {}

for district in district_names:
    c = districts[district].centroid
    centroids[district] = (c.x, c.y)


# ---------- FIND ADJACENT NEIGHBORS ----------
neighbors = {name: [] for name in district_names}

for d1 in district_names:
    for d2 in district_names:

        if d1 == d2:
            continue

        if districts[d1].boundary.intersects(
            districts[d2].boundary
        ):

            lon1, lat1 = centroids[d1]
            lon2, lat2 = centroids[d2]

            dist = haversine(
                lon1,
                lat1,
                lon2,
                lat2
            )

            neighbors[d1].append((d2, dist))


# Sort neighbors by nearest first
for district in neighbors:
    neighbors[district] = sorted(
        neighbors[district],
        key=lambda x: x[1]
    )


# ---------- DISTANCE BETWEEN ANY 2 DISTRICTS ----------
def distance_between(d1, d2):

    lon1, lat1 = centroids[d1]
    lon2, lat2 = centroids[d2]

    return haversine(
        lon1,
        lat1,
        lon2,
        lat2
    )


# ---------- FULL 64 DISTRICT ROUTE ----------
def nearest_neighbor_all_districts(start, end):

    visited = set()
    visited.add(start)

    path = [start]

    total_distance = 0

    current = start

    jumps = []

    while len(visited) < len(district_names):

        nearest_adjacent = None

        # Try adjacent district first
        for nb, dist in neighbors[current]:

            if nb not in visited:
                nearest_adjacent = (nb, dist)
                break

        # If adjacent found
        if nearest_adjacent:

            next_node, dist = nearest_adjacent

        else:
            # Jump to nearest unvisited district anywhere
            unvisited = [
                d for d in district_names
                if d not in visited
            ]

            next_node = min(
                unvisited,
                key=lambda d:
                distance_between(current, d)
            )

            dist = distance_between(
                current,
                next_node
            )

            jumps.append(
                (current, next_node)
            )

        path.append(next_node)

        total_distance += dist

        visited.add(next_node)

        current = next_node

    # Return to ending node
    if current != end:

        return_dist = distance_between(
            current,
            end
        )

        path.append(end)

        total_distance += return_dist

    return path, total_distance, jumps


# ---------- MAIN ----------
if __name__ == "__main__":

    if START_NODE not in districts:
        print(f"Start node not found: {START_NODE}")
        exit()

    if END_NODE not in districts:
        print(f"End node not found: {END_NODE}")
        exit()

    path, distance, jumps = nearest_neighbor_all_districts(
        START_NODE,
        END_NODE
    )

    print()
    print("64 District Route:")
    print()

    print("->".join(path))

    print()
    print(f"Total districts found: {len(district_names)}")
    print(f"Unique districts visited: {len(set(path))}")

    print()
    print(f"Total distance: {round(distance, 2)} km")

    # Save route
    with open(
        "nearest_path.txt",
        "w",
        encoding="utf-8"
    ) as f:

        f.write("->".join(path))

    print()
    print("Saved path: nearest_path.txt")

    # Optional: show non-adjacent jumps
    if jumps:

        print()
        print("Non-adjacent jumps used:")

        for a, b in jumps:
            print(f"{a} -> {b}")