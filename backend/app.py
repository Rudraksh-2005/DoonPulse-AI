"""
Flask Backend API — Doon Traffic Twin
----------------------------------------
Exposes the network model, traffic simulation, ML forecasting, and
GenAI interface (built in ../network, ../simulation, ../ml, ../genai)
as REST endpoints, and serves the static frontend.

Run:
    python3 backend/app.py
Then open:
    http://localhost:5000
"""
import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, request, send_from_directory

from network.dehradun_network import build_network, NODES as NODE_COORDS
from simulation.traffic_sim import (
    assign_baseline_demand, compute_travel_times, apply_scenario,
    shortest_path_between, evaluate_mitigation_strategies,
)
from ml.congestion_forecast import (
    generate_synthetic_dataset, train_model, predict_congestion,
)
from genai.dehradun_knowledge import retrieve_relevant_precedents
from genai.genai_interface import (
    HAS_API_KEY, parse_query_rule_based, explain_rule_based,
    parse_query_with_llm, explain_with_llm,
)

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

# ---- Build the base network once at startup ----
_BASE_GRAPH = build_network()
_BASE_GRAPH = assign_baseline_demand(_BASE_GRAPH, base_volume_ratio=0.6)
compute_travel_times(_BASE_GRAPH)

# ---- Train the ML model once at startup (documented synthetic dataset) ----
print("[startup] Training ML congestion forecasting model on synthetic dataset...")
_ML_DF = generate_synthetic_dataset()
_ML_MODEL, _ML_MAE, _ML_R2 = train_model(_ML_DF)
print(f"[startup] Model trained. MAE={_ML_MAE:.4f}  R2={_ML_R2:.4f}")
print(f"[startup] GenAI mode: {'LIVE Cloud LLM' if HAS_API_KEY else 'Autonomous DSS Engine (Local - No API Key Required)'}")

DEMO_ROUTE = ("Rajpur_Road_N", "ISBT")  # representative long route shown in impact summary

# ---- Load Real-World Road Curve Geometries (OSM/Google Maps format) ----
ROAD_GEOM_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "network", "road_geometries.json")
ROAD_GEOMETRIES = {}
if os.path.exists(ROAD_GEOM_FILE):
    try:
        with open(ROAD_GEOM_FILE, "r") as f:
            ROAD_GEOMETRIES = json.load(f)
        print(f"[startup] Loaded real road curve geometries for {len(ROAD_GEOMETRIES)} corridors")
    except Exception as e:
        print(f"[warning] Failed to load road geometries: {e}")


def serialize_graph(G):
    edges = []
    for u, v, d in G.edges(data=True):
        geom = ROAD_GEOMETRIES.get(f"{u}|{v}")
        if not geom:
            rev = ROAD_GEOMETRIES.get(f"{v}|{u}")
            geom = list(reversed(rev)) if rev else None

        edges.append({
            "u": u, "v": v,
            "length_km": d["length_km"],
            "lanes": d["lanes"],
            "capacity_vph": d["capacity_vph"],
            "free_flow_time_min": d["free_flow_time_min"],
            "volume_vph": d.get("volume_vph", 0),
            "travel_time_min": (None if d.get("travel_time_min") == float("inf") else d.get("travel_time_min")),
            "closed": d.get("status") == "closed",
            "road_type": d.get("road_type", "arterial"),
            "geometry": geom,
        })
    nodes = [{"name": n, "lat": lat, "lon": lon} for n, (lat, lon) in NODE_COORDS.items()]
    return {"nodes": nodes, "edges": edges}


def worst_impact(G):
    worst_ratio, worst_seg = 1.0, None
    for u, v, d in G.edges(data=True):
        tt = d.get("travel_time_min")
        ff = d["free_flow_time_min"]
        if tt is None or tt == float("inf") or not ff:
            continue
        ratio = tt / ff
        if ratio > worst_ratio:
            worst_ratio, worst_seg = ratio, f"{u} <-> {v}"
    return {"impact_pct": round((worst_ratio - 1) * 100, 1), "worst_segment": worst_seg}


def run_simulation(scenario_payload):
    """scenario_payload: {close_edges: [[u,v],...], demand_multiplier: float, reroute_multiplier: [[[u,v],factor],...], origin: str, destination: str}"""
    scenario = {
        "close_edges": [tuple(e) for e in scenario_payload.get("close_edges", [])],
        "demand_multiplier": scenario_payload.get("demand_multiplier", 1.0),
        "reroute_multiplier": [
            (tuple(e[0]), e[1]) for e in scenario_payload.get("reroute_multiplier", [])
        ],
    }
    G_scenario = apply_scenario(_BASE_GRAPH, scenario)

    def _resolve_node(val, default):
        if not val:
            return default
        if val in _BASE_GRAPH:
            return val
        clean = val.lower().replace(" ", "_").replace("-", "_")
        for node in _BASE_GRAPH.nodes:
            if clean in node.lower() or node.lower() in clean:
                return node
        return default

    # Dynamic Origin-Destination Route
    origin = _resolve_node(scenario_payload.get("origin") or scenario_payload.get("from"), DEMO_ROUTE[0])
    destination = _resolve_node(scenario_payload.get("destination") or scenario_payload.get("to"), DEMO_ROUTE[1])

    active_route = (origin, destination)
    before_path, before_cost = shortest_path_between(_BASE_GRAPH, *active_route)
    after_path, after_cost = shortest_path_between(G_scenario, *active_route)

    impact = worst_impact(G_scenario)
    graph_json = serialize_graph(G_scenario)
    mitigation = evaluate_mitigation_strategies(_BASE_GRAPH, scenario, active_route)

    return {
        "graph": graph_json,
        "impact": impact,
        "mitigation": mitigation,
        "route": {
            "from": origin,
            "to": destination,
            "baseline_path": before_path,
            "baseline_cost_min": None if before_cost == float("inf") else round(before_cost, 2),
            "scenario_path": after_path,
            "scenario_cost_min": None if after_cost == float("inf") else round(after_cost, 2),
        },
    }


# ---------------------- ROUTES ----------------------

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/network", methods=["GET"])
def api_network():
    """Returns the baseline network graph (no scenario applied)."""
    return jsonify(serialize_graph(_BASE_GRAPH))


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    """
    Body: { "close_edges": [["Rajpur_Road_S","Rajpur_Road_N"]],
            "demand_multiplier": 1.0,
            "reroute_multiplier": [[["Ballupur_Chowk","Sahastradhara_Rd"], 1.4]] }
    """
    payload = request.get_json(force=True) or {}
    result = run_simulation(payload)
    return jsonify(result)


@app.route("/api/forecast", methods=["POST"])
def api_forecast():
    """
    Body: { "hour": 9, "day_of_week": 1, "tourist_season": false }
    Returns the ML-predicted congestion index (0=free flow, 1=at capacity).
    """
    payload = request.get_json(force=True) or {}
    hour = int(payload.get("hour", 9))
    day_of_week = int(payload.get("day_of_week", 1))
    tourist_season = bool(payload.get("tourist_season", False))
    pred = predict_congestion(_ML_MODEL, hour, day_of_week, tourist_season)
    level = "LOW" if pred < 0.5 else "MODERATE" if pred < 0.8 else "HIGH" if pred < 1.0 else "SEVERE"
    return jsonify({
        "predicted_congestion_index": round(pred, 3),
        "level": level,
        "model_metrics": {"mae": round(_ML_MAE, 4), "r2": round(_ML_R2, 4)},
    })


@app.route("/api/ask", methods=["POST"])
def api_ask():
    """
    Body: { "query": "What if Rajpur Road closes for construction during tourist season?" }
    Full pipeline: NL query -> structured scenario -> simulation -> NL explanation.
    """
    payload = request.get_json(force=True) or {}
    query = (payload.get("query") or "").strip()
    if not query:
        return jsonify({"error": "query is required"}), 400

    node_names = list(NODE_COORDS.keys())
    mode = "Live Cloud LLM" if HAS_API_KEY else "Autonomous DSS Engine"

    try:
        if HAS_API_KEY:
            scenario = parse_query_with_llm(query, node_names)
        else:
            scenario = parse_query_rule_based(query)
    except Exception as e:
        mode = "Autonomous DSS Engine"
        scenario = parse_query_rule_based(query)

    # Inherit origin and destination from UI if not specified in text
    if payload.get("origin") and not scenario.get("origin"):
        scenario["origin"] = payload.get("origin")
    if payload.get("destination") and not scenario.get("destination"):
        scenario["destination"] = payload.get("destination")

    sim_result = run_simulation(scenario)
    affected_nodes = [e[0] for e in scenario.get("close_edges", [])]
    precedents = retrieve_relevant_precedents(query, affected_nodes)
    best_mitigation = None
    if sim_result.get("mitigation", {}).get("strategies"):
        best_mitigation = sim_result["mitigation"]["strategies"][-1]

    try:
        if HAS_API_KEY:
            explanation = explain_with_llm(
                query,
                f"baseline route cost: {sim_result['route']['baseline_cost_min']} min",
                f"scenario route cost: {sim_result['route']['scenario_cost_min']} min",
                sim_result["impact"]["impact_pct"],
            )
        else:
            explanation = explain_rule_based(
                query, sim_result["impact"]["impact_pct"],
                sim_result["impact"]["worst_segment"] or "N/A",
                precedents=precedents,
                best_mitigation=best_mitigation,
            )
    except Exception as e:
        mode += " | explain failed: %s" % str(e)
        explanation = explain_rule_based(
            query, sim_result["impact"]["impact_pct"],
            sim_result["impact"]["worst_segment"] or "N/A",
            precedents=precedents,
            best_mitigation=best_mitigation,
        )

    return jsonify({
        "query": query,
        "mode": mode,
        "scenario": scenario,
        "simulation": sim_result,
        "explanation": explanation,
        "precedents": precedents,
    })


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "ok",
        "genai_mode": "Live Cloud LLM" if HAS_API_KEY else "Autonomous DSS Engine",
        "ml_model_r2": round(_ML_R2, 4),
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("=" * 70)
    print(f"DoonPulse AI backend running at http://localhost:{port}")
    print("=" * 70)
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
