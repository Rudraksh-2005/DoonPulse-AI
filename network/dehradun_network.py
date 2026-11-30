"""
Dehradun Road Network Model
----------------------------
Builds a simplified graph representation of Dehradun's major traffic
corridors and junctions. Node coordinates are approximate (lat, lon)
based on known landmark locations. Edge attributes (length, lanes,
free-flow speed, capacity) are estimated for prototyping purposes and
are documented as such -- they are NOT sourced from live sensor data.

This is the "digital twin" backbone that the simulation and ML modules
operate on.
"""

import networkx as nx

# Approximate coordinates (lat, lon) of major junctions / landmarks in Dehradun
NODES = {
    "Clock_Tower":        (30.3255, 78.0436),
    "Rajpur_Road_N":      (30.3554, 78.0847),
    "Rajpur_Road_S":      (30.3298, 78.0512),
    "ISBT":               (30.2932, 78.0234),
    "Railway_Station":    (30.3165, 78.0322),
    "Ballupur_Chowk":     (30.3402, 78.0398),
    "Prem_Nagar":         (30.3312, 77.9758),
    "UPES_Bidholi":       (30.4136, 77.9585),
    "Clement_Town":       (30.2801, 78.0011),
    "Sahastradhara_Rd":   (30.3667, 78.1000),
    "Saharanpur_Chowk":   (30.2989, 77.9998),
    "Race_Course":        (30.3103, 78.0389),
    # Inner Galis & Local Shortcut Nodes
    "Survey_Chowk":       (30.3235, 78.0558),
    "Paltan_Bazaar_Gali": (30.3210, 78.0378),
    "GMS_Road":           (30.3125, 78.0068),
    "Garhi_Cantt_Gali":   (30.3545, 78.0270),
    "Canal_Road_Gali":    (30.3635, 78.0715),
}

# Edges: (node_a, node_b, length_km, lanes, free_flow_speed_kmph, road_type)
# Capacity (veh/hr) is derived from lanes * per-lane capacity (~1800 veh/hr/lane, urban)
EDGES = [
    # Main Arterial Corridors
    ("Clock_Tower", "Rajpur_Road_S", 2.1, 2, 30, "arterial"),
    ("Rajpur_Road_S", "Rajpur_Road_N", 6.5, 2, 40, "arterial"),
    ("Clock_Tower", "Railway_Station", 2.4, 2, 25, "arterial"),
    ("Clock_Tower", "Ballupur_Chowk", 3.0, 3, 35, "arterial"),
    ("Ballupur_Chowk", "Sahastradhara_Rd", 4.2, 2, 35, "arterial"),
    ("Railway_Station", "ISBT", 4.8, 2, 30, "arterial"),
    ("ISBT", "Saharanpur_Chowk", 3.3, 2, 35, "arterial"),
    ("Saharanpur_Chowk", "Clement_Town", 3.6, 2, 35, "arterial"),
    ("Clock_Tower", "Prem_Nagar", 6.0, 2, 35, "arterial"),
    ("Prem_Nagar", "Clement_Town", 5.4, 1, 30, "arterial"),
    ("Ballupur_Chowk", "Race_Course", 2.2, 2, 30, "arterial"),
    ("Race_Course", "Railway_Station", 1.8, 2, 25, "arterial"),
    ("Rajpur_Road_N", "Sahastradhara_Rd", 5.0, 2, 35, "arterial"),
    ("Ballupur_Chowk", "UPES_Bidholi", 13.5, 2, 45, "arterial"),
    ("Prem_Nagar", "UPES_Bidholi", 14.0, 1, 40, "arterial"),
    # Inner Galis & Local Shortcut Lanes
    ("Clock_Tower", "Paltan_Bazaar_Gali", 0.9, 1, 16, "gali"),
    ("Paltan_Bazaar_Gali", "Railway_Station", 1.1, 1, 18, "gali"),
    ("Rajpur_Road_S", "Survey_Chowk", 1.4, 1, 22, "gali"),
    ("Survey_Chowk", "Race_Course", 2.2, 1, 22, "gali"),
    ("Ballupur_Chowk", "GMS_Road", 3.2, 2, 28, "gali"),
    ("GMS_Road", "Saharanpur_Chowk", 2.1, 2, 28, "gali"),
    ("GMS_Road", "Prem_Nagar", 4.1, 1, 24, "gali"),
    ("Ballupur_Chowk", "Garhi_Cantt_Gali", 2.3, 1, 22, "gali"),
    ("Garhi_Cantt_Gali", "UPES_Bidholi", 11.2, 1, 26, "gali"),
    ("Rajpur_Road_N", "Canal_Road_Gali", 1.8, 1, 22, "gali"),
    ("Canal_Road_Gali", "Sahastradhara_Rd", 3.5, 1, 24, "gali"),
]

PER_LANE_CAPACITY_VPH = 1800  # vehicles/hour/lane, standard urban arterial estimate


def build_network() -> nx.Graph:
    """Constructs the Dehradun road network as an undirected weighted graph."""
    G = nx.Graph()

    for name, (lat, lon) in NODES.items():
        G.add_node(name, pos=(lon, lat))  # (x, y) = (lon, lat) for plotting

    for u, v, length_km, lanes, free_flow_kmph, road_type in EDGES:
        capacity = lanes * PER_LANE_CAPACITY_VPH
        free_flow_time_min = (length_km / free_flow_kmph) * 60
        G.add_edge(
            u, v,
            length_km=length_km,
            lanes=lanes,
            free_flow_speed_kmph=free_flow_kmph,
            capacity_vph=capacity,
            free_flow_time_min=round(free_flow_time_min, 2),
            road_type=road_type,
            status="open",       # can be set to "closed" for what-if scenarios
        )
    return G


def describe_network(G: nx.Graph) -> str:
    lines = []
    lines.append(f"Nodes (junctions/landmarks): {G.number_of_nodes()}")
    lines.append(f"Edges (road segments):       {G.number_of_edges()}")
    total_km = sum(d["length_km"] for _, _, d in G.edges(data=True))
    lines.append(f"Total modeled road length:   {total_km:.1f} km")
    lines.append("")
    lines.append(f"{'Segment':45s} {'Len(km)':>8s} {'Lanes':>6s} {'Cap(vph)':>9s} {'FreeFlow(min)':>14s}")
    lines.append("-" * 90)
    for u, v, d in sorted(G.edges(data=True), key=lambda e: e[0]):
        seg = f"{u} <-> {v}"
        lines.append(
            f"{seg:45s} {d['length_km']:8.1f} {d['lanes']:6d} "
            f"{d['capacity_vph']:9d} {d['free_flow_time_min']:14.2f}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    G = build_network()
    print("=" * 90)
    print("DEHRADUN ROAD NETWORK MODEL -- built successfully")
    print("=" * 90)
    print(describe_network(G))
