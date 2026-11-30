"""
Traffic Simulation Engine
--------------------------
Implements a capacity-based congestion model using the BPR (Bureau of
Public Roads) travel-time function, the standard equation used in
traffic engineering and simulators like SUMO/VISUM:

    travel_time = free_flow_time * (1 + alpha * (volume/capacity)^beta)

alpha=0.15, beta=4 are the classic BPR calibration constants.

Supports "what-if" scenarios:
  - close_road(u, v)          -> road closure (construction/accident)
  - reduce_capacity(u, v, pct)-> partial closure / lane reduction
  - demand_multiplier(x)      -> tourist season / event surge on all edges
  - reroute after closure via shortest-path recomputation
"""

import copy
import sys
import os
import networkx as nx

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from network.dehradun_network import build_network

ALPHA = 0.15
BETA = 4


def bpr_travel_time(free_flow_time_min, volume, capacity):
    if capacity <= 0:
        return float("inf")
    ratio = volume / capacity
    return free_flow_time_min * (1 + ALPHA * (ratio ** BETA))


def assign_baseline_demand(G: nx.Graph, base_volume_ratio=0.55):
    """
    Assigns a baseline traffic volume to each edge as a fraction of its
    capacity, representing typical peak-hour loading. This is a
    simplified stand-in for a full demand matrix / OD assignment,
    documented here as a modeling limitation.
    """
    for u, v, d in G.edges(data=True):
        d["volume_vph"] = round(d["capacity_vph"] * base_volume_ratio)
    return G


def compute_travel_times(G: nx.Graph):
    for u, v, d in G.edges(data=True):
        if d.get("status") == "closed":
            d["travel_time_min"] = float("inf")
        else:
            d["travel_time_min"] = round(
                bpr_travel_time(d["free_flow_time_min"], d["volume_vph"], d["capacity_vph"]), 2
            )
    return G


def apply_scenario(G: nx.Graph, scenario: dict) -> nx.Graph:
    """
    scenario keys supported:
      - 'close_edges': [(u, v), ...]
      - 'capacity_reduction': [((u, v), pct), ...]   pct = fraction removed (0-1)
      - 'demand_multiplier': float applied to all edges (e.g. 1.3 = +30% tourist inflow)
      - 'reroute_multiplier': [((u, v), factor), ...] extra volume pushed onto an edge (diversion)
    """
    G2 = copy.deepcopy(G)

    mult = scenario.get("demand_multiplier", 1.0)
    for u, v, d in G2.edges(data=True):
        d["volume_vph"] = round(d["volume_vph"] * mult)

    for (u, v) in scenario.get("close_edges", []):
        if G2.has_edge(u, v):
            G2[u][v]["status"] = "closed"
            G2[u][v]["volume_vph"] = 0

    for (u, v), pct in scenario.get("capacity_reduction", []):
        if G2.has_edge(u, v):
            G2[u][v]["capacity_vph"] = round(G2[u][v]["capacity_vph"] * (1 - pct))

    for (u, v), factor in scenario.get("reroute_multiplier", []):
        if G2.has_edge(u, v) and G2[u][v]["status"] != "closed":
            G2[u][v]["volume_vph"] = round(G2[u][v]["volume_vph"] * factor)

    compute_travel_times(G2)
    return G2


def summarize(G: nx.Graph, label: str):
    lines = [f"--- {label} ---"]
    total_delay = 0
    for u, v, d in sorted(G.edges(data=True), key=lambda e: e[0]):
        tt = d["travel_time_min"]
        ff = d["free_flow_time_min"]
        delay = 0 if tt == float("inf") else tt - ff
        total_delay += delay if tt != float("inf") else 0
        status = "CLOSED" if d["status"] == "closed" else f"{tt:6.2f} min"
        lines.append(f"  {u:18s} <-> {v:18s} vol={d['volume_vph']:5d} vph  travel_time={status}")
    lines.append(f"  Network-wide extra delay vs free-flow: {total_delay:.1f} minutes (sum across segments)")
    return "\n".join(lines)


def shortest_path_between(G: nx.Graph, source, target, weight="travel_time_min"):
    try:
        path = nx.shortest_path(G, source, target, weight=weight)
        cost = nx.shortest_path_length(G, source, target, weight=weight)
        return path, round(cost, 2)
    except nx.NetworkXNoPath:
        return None, float("inf")


def evaluate_mitigation_strategies(base_G: nx.Graph, scenario: dict, od_pair=("Rajpur_Road_N", "ISBT")):
    """
    Evaluates alternative traffic management interventions for a given scenario:
      0. Unmanaged Diversion (Status Quo)
      1. Heavy Vehicle & Peak Demand Ban (-18% demand cap)
      2. Adaptive Signal Priority & Green Wave (+25% capacity on detour routes)
      3. Combined Active Traffic Management (ATM) (both 1 and 2)
    
    Returns structured metrics showing delay reduction and tactical advice for DSS.
    """
    source, target = od_pair
    base_path, base_cost = shortest_path_between(base_G, source, target)

    # 0. Unmanaged
    G_unmanaged = apply_scenario(base_G, scenario)
    un_path, un_cost = shortest_path_between(G_unmanaged, source, target)
    un_delay = max(0.0, un_cost - base_cost) if (un_cost != float("inf") and base_cost != float("inf")) else 0.0

    # 1. Strategy 1: Demand Management / Commercial vehicle diversion (-18% demand)
    scen_strat1 = copy.deepcopy(scenario)
    scen_strat1["demand_multiplier"] = round(scenario.get("demand_multiplier", 1.0) * 0.82, 2)
    G_strat1 = apply_scenario(base_G, scen_strat1)
    s1_path, s1_cost = shortest_path_between(G_strat1, source, target)

    # 2. Strategy 2: Adaptive Signal Green Wave (+25% capacity on active roads)
    scen_strat2 = copy.deepcopy(scenario)
    G_strat2 = apply_scenario(base_G, scen_strat2)
    for u, v, d in G_strat2.edges(data=True):
        if d.get("status") != "closed":
            d["capacity_vph"] = round(d["capacity_vph"] * 1.25)
    compute_travel_times(G_strat2)
    s2_path, s2_cost = shortest_path_between(G_strat2, source, target)

    # 3. Strategy 3: Combined Active Traffic Management
    scen_strat3 = copy.deepcopy(scen_strat1)
    G_strat3 = apply_scenario(base_G, scen_strat3)
    for u, v, d in G_strat3.edges(data=True):
        if d.get("status") != "closed":
            d["capacity_vph"] = round(d["capacity_vph"] * 1.25)
    compute_travel_times(G_strat3)
    s3_path, s3_cost = shortest_path_between(G_strat3, source, target)

    def calc_savings(strat_cost):
        if un_cost == float("inf") or strat_cost == float("inf"):
            return 0.0, 0.0
        saved = max(0.0, un_cost - strat_cost)
        pct_saved = (saved / (un_delay if un_delay > 0 else 1.0)) * 100
        return round(saved, 1), round(min(100.0, pct_saved), 1)

    s1_saved_min, s1_saved_pct = calc_savings(s1_cost)
    s2_saved_min, s2_saved_pct = calc_savings(s2_cost)
    s3_saved_min, s3_saved_pct = calc_savings(s3_cost)

    strategies = [
        {
            "id": "unmanaged",
            "name": "Option 0: Unmanaged Diversion (Status Quo)",
            "description": "No active intervention; vehicles reroute organically based on individual navigation.",
            "travel_time_min": None if un_cost == float("inf") else round(un_cost, 1),
            "delay_vs_baseline_pct": round(((un_cost - base_cost) / base_cost) * 100, 1) if base_cost else 0,
            "delay_saved_min": 0.0,
            "delay_reduction_pct": 0.0,
            "tactical_action": "Routine observation; high risk of secondary gridlock on adjacent corridors.",
            "rating": "POOR"
        },
        {
            "id": "demand_cap",
            "name": "Option 1: Heavy Commercial Vehicle Restriction",
            "description": "Restrict inter-city freight and heavy commercial vehicles from entering the core during peak hours (-18% peak load).",
            "travel_time_min": None if s1_cost == float("inf") else round(s1_cost, 1),
            "delay_vs_baseline_pct": round(((s1_cost - base_cost) / base_cost) * 100, 1) if base_cost else 0,
            "delay_saved_min": s1_saved_min,
            "delay_reduction_pct": s1_saved_pct,
            "tactical_action": "Set up police checkpoints at ISBT and Transport Nagar to divert heavy goods vehicles to outer bypass.",
            "rating": "MODERATE"
        },
        {
            "id": "signal_priority",
            "name": "Option 2: Adaptive Signal Green-Wave on Detour Corridor",
            "description": "Dynamically extend green-light durations (+25% throughput) at key detour junctions (Ballupur, Survey Chowk).",
            "travel_time_min": None if s2_cost == float("inf") else round(s2_cost, 1),
            "delay_vs_baseline_pct": round(((s2_cost - base_cost) / base_cost) * 100, 1) if base_cost else 0,
            "delay_saved_min": s2_saved_min,
            "delay_reduction_pct": s2_saved_pct,
            "tactical_action": "Override automated signal cycle times via Central Control Room; deploy traffic marshals to prevent intersection box-blocking.",
            "rating": "GOOD"
        },
        {
            "id": "combined_atm",
            "name": "Option 3: Combined Active Traffic Management (RECOMMENDED)",
            "description": "Integrated strategy combining heavy vehicle peak bans with synchronized signal priority along designated bypass.",
            "travel_time_min": None if s3_cost == float("inf") else round(s3_cost, 1),
            "delay_vs_baseline_pct": round(((s3_cost - base_cost) / base_cost) * 100, 1) if base_cost else 0,
            "delay_saved_min": s3_saved_min,
            "delay_reduction_pct": s3_saved_pct,
            "tactical_action": "Full emergency protocol: deploy VMS signage at ISBT, adjust signal controllers, and issue mobile traffic advisory alert.",
            "rating": "OPTIMAL"
        }
    ]

    return {
        "baseline_cost_min": None if base_cost == float("inf") else round(base_cost, 1),
        "strategies": strategies
    }


if __name__ == "__main__":
    print("=" * 90)
    print("TRAFFIC SIMULATION -- SCENARIO: Rajpur Road segment closed for construction")
    print("=" * 90)

    G = build_network()
    G = assign_baseline_demand(G, base_volume_ratio=0.6)
    compute_travel_times(G)
    print(summarize(G, "BASELINE (typical peak-hour conditions)"))

    print()
    baseline_path, baseline_cost = shortest_path_between(G, "Rajpur_Road_N", "Clock_Tower")
    print(f"Baseline route Rajpur_Road_N -> Clock_Tower: {baseline_path}  (~{baseline_cost} min)")

    print()
    scenario = {
        "close_edges": [("Rajpur_Road_S", "Rajpur_Road_N")],
        "reroute_multiplier": [
            (("Ballupur_Chowk", "Sahastradhara_Rd"), 1.4),
            (("Rajpur_Road_N", "Sahastradhara_Rd"), 1.5),
        ],
    }
    G_scenario = apply_scenario(G, scenario)
    print(summarize(G_scenario, "SCENARIO: Rajpur Road (S<->N) closed, traffic diverted via Sahastradhara Rd"))

    print()
    new_path, new_cost = shortest_path_between(G_scenario, "Rajpur_Road_N", "Clock_Tower")
    print(f"New route Rajpur_Road_N -> Clock_Tower: {new_path}  (~{new_cost} min)")
    if baseline_cost != float("inf"):
        pct_increase = ((new_cost - baseline_cost) / baseline_cost) * 100
        print(f"=> Travel time impact: +{pct_increase:.1f}% vs baseline")
