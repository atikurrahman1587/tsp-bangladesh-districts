import json
import csv
import math
from shapely.geometry import shape

FILE_NAME = "gadm41_BGD_2.json"
MAX_NEIGHBORS = 4
MAX_DEPTH = 2


# ---------- LOAD DISTRICTS ----------
with open(FILE_NAME, "r", encoding="utf-8") as f:
    data = json.load(f)

districts = {}
district_to_division = {}

for feature in data["features"]:
    props = feature["properties"]
    name = props["NAME_2"]
    division = props["NAME_1"]
    geom = shape(feature["geometry"]).buffer(0)

    districts[name] = geom
    district_to_division[name] = division

district_names = sorted(districts.keys())


# ---------- FIND NEIGHBORS ----------
neighbors = {name: [] for name in district_names}

for i, d1 in enumerate(district_names):
    for j, d2 in enumerate(district_names):
        if d1 == d2:
            continue

        g1 = districts[d1]
        g2 = districts[d2]

        # boundary intersection is more reliable than plain touches()
        if g1.boundary.intersects(g2.boundary):
            neighbors[d1].append(d2)

for d in neighbors:
    neighbors[d] = sorted(set(neighbors[d]))


# ---------- BUILD TREE ----------
def build_tree(root, max_neighbors=4, max_depth=2):
    visited = set([root])

    def dfs(node, depth):
        if depth > max_depth:
            return {}

        children = {}
        count = 0

        for nb in neighbors[node]:
            if nb not in visited:
                visited.add(nb)
                children[nb] = dfs(nb, depth + 1)
                count += 1

            if count >= max_neighbors:
                break

        return children

    return {root: dfs(root, 1)}


def print_subtree(tree, indent=""):
    items = list(tree.items())
    for idx, (node, children) in enumerate(items):
        is_last = idx == len(items) - 1
        branch = "└── " if is_last else "├── "
        print(indent + branch + node)
        next_indent = indent + ("    " if is_last else "│   ")
        print_subtree(children, next_indent)


def print_tree(root, tree):
    print(root)
    children = tree[root]
    print_subtree(children)


# ---------- SAVE ALL TREES ----------
def save_all_trees(filename="all_district_trees.txt"):
    with open(filename, "w", encoding="utf-8") as f:
        for root in district_names:
            tree = build_tree(root, MAX_NEIGHBORS, MAX_DEPTH)
            f.write(root + "\n")
            write_subtree(f, tree[root], "")
            f.write("\n" + "=" * 50 + "\n\n")


def write_subtree(f, tree, indent=""):
    items = list(tree.items())
    for idx, (node, children) in enumerate(items):
        is_last = idx == len(items) - 1
        branch = "└── " if is_last else "├── "
        f.write(indent + branch + node + "\n")
        next_indent = indent + ("    " if is_last else "│   ")
        write_subtree(f, children, next_indent)


# ---------- SAVE 64x64 ADJACENCY MATRIX ----------
def save_adjacency_matrix_csv(filename="district_adjacency_matrix.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        # header
        writer.writerow(["District"] + district_names)

        # rows
        for d1 in district_names:
            row = [d1]
            for d2 in district_names:
                row.append(1 if d2 in neighbors[d1] else 0)
            writer.writerow(row)


# ---------- SAVE NEIGHBOR LIST ----------
def save_neighbor_list_csv(filename="district_neighbors.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["District", "Division", "Neighbor_Count", "Neighbors"])

        for d in district_names:
            writer.writerow([
                d,
                district_to_division[d],
                len(neighbors[d]),
                ", ".join(neighbors[d])
            ])


# ---------- OPTIONAL: ALL PAIRS ----------
def save_all_pairs_csv(filename="district_pairs_64x64.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["District_1", "District_2", "Is_Neighbor"])

        for d1 in district_names:
            for d2 in district_names:
                writer.writerow([d1, d2, 1 if d2 in neighbors[d1] else 0])

# ---------- DISTANCE MATRIX ----------
def haversine(lon1, lat1, lon2, lat2):
    R = 6371  # Earth radius in KM

    lon1, lat1, lon2, lat2 = map(
        math.radians,
        [lon1, lat1, lon2, lat2]
    )

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = math.sin(dlat / 2) ** 2 + \
        math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2

    c = 2 * math.asin(math.sqrt(a))
    return R * c


def save_distance_matrix_csv(filename="district_distance_matrix.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        # Header
        writer.writerow(["District"] + district_names)

        for d1 in district_names:
            row = [d1]

            c1 = districts[d1].centroid
            lon1, lat1 = c1.x, c1.y

            for d2 in district_names:

                if d1 == d2:
                    row.append(0)

                elif d2 in neighbors[d1]:
                    c2 = districts[d2].centroid
                    lon2, lat2 = c2.x, c2.y

                    dist = haversine(lon1, lat1, lon2, lat2)
                    row.append(round(dist, 2))

                else:
                    row.append(0)

            writer.writerow(row)

# ---------- MAIN ----------
if __name__ == "__main__":
    print(f"Total districts found: {len(district_names)}")
    print()

    # Example tree
    root = "Dhaka"
    if root in district_names:
        tree = build_tree(root, MAX_NEIGHBORS, MAX_DEPTH)
        print_tree(root, tree)
        print()

    save_all_trees("all_district_trees.txt")
    save_adjacency_matrix_csv("district_adjacency_matrix.csv")
    save_neighbor_list_csv("district_neighbors.csv")
    save_all_pairs_csv("district_pairs_64x64.csv")
    save_distance_matrix_csv("district_distance_matrix.csv")

    print("Files generated successfully:")
    print("1. all_district_trees.txt")
    print("2. district_adjacency_matrix.csv")
    print("3. district_neighbors.csv")
    print("4. district_pairs_64x64.csv")
    print("5. district_distance_matrix.csv")