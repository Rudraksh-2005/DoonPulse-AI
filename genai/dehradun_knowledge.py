"""
Dehradun Local Traffic Knowledge Base & Incident Precedents
-----------------------------------------------------------
Provides structured domain knowledge and historical incident precedents
for Dehradun's major road corridors. Used by the GenAI Decision Support
layer to ground recommendations in real urban and terrain realities
(e.g., Char Dham Yatra surges, monsoon landslides, tourist choke points).
"""

DEHRADUN_KNOWLEDGE_BASE = [
    {
        "id": "rajpur_road_weekend_surge",
        "corridor": ["Rajpur_Road_S", "Rajpur_Road_N", "Clock_Tower"],
        "keywords": ["rajpur", "mussoorie", "weekend", "tourist", "hill"],
        "context": "Rajpur Road is the primary arterial connecting central Dehradun to Mussoorie. On weekends and holidays, tourist volume spikes by 35-50%, creating recurring bottlenecks between Great Value hotel and Dilaram Chowk.",
        "precedent": "Past data shows closure or lane restriction on Rajpur Road immediately diverts up to 60% of northbound traffic to Sahastradhara Road via IT Park, creating gridlock at Survey Chowk.",
        "recommended_action": "Deploy traffic marshals at Dilaram Bazaar, divert Mussoorie-bound private vehicles via Sahastradhara-Kempty bypass, and prohibit on-street parking along Rajpur arterial."
    },
    {
        "id": "bidholi_upes_monsoon_landslide",
        "corridor": ["Prem_Nagar", "UPES_Bidholi", "Ballupur_Chowk"],
        "keywords": ["bidholi", "upes", "prem nagar", "landslide", "monsoon", "rain"],
        "context": "The Ballupur-Prem Nagar-Bidholi route serves over 15,000 students and university staff daily. The single-lane stretch past Nanda Ki Chowki is vulnerable to road sinking, tree falls, and waterlogging during heavy monsoon rains.",
        "precedent": "During previous road blockages between Ballupur and Bidholi, traffic was forced onto the Prem Nagar interior rural road, which quickly exceeded its 1,800 veh/hr single-lane capacity within 40 minutes.",
        "recommended_action": "Implement staggered university transit shifts, enforce one-way loop movement through Prem Nagar market, and restrict heavy construction vehicles during peak hours (8-10 AM, 4-6 PM)."
    },
    {
        "id": "isbt_railway_bus_congestion",
        "corridor": ["ISBT", "Railway_Station", "Saharanpur_Chowk"],
        "keywords": ["isbt", "bus", "railway", "delhi", "interstate", "accident"],
        "context": "The ISBT to Railway Station corridor handles all interstate passenger bus movements from Delhi, UP, and Punjab. High friction caused by auto-rickshaw staging and pedestrian crossings near Saharanpur Chowk.",
        "precedent": "Blockages on this spine trap buses leaving ISBT, creating tailbacks reaching the flyover. Diverted vehicles overwhelm Race Course residential roads.",
        "recommended_action": "Divert outbound interstate buses via Shimla Bypass / Transport Nagar; stage local e-rickshaws strictly inside terminal bays; synchronize signal lights at Saharanpur Chowk."
    },
    {
        "id": "char_dham_yatra_surge",
        "corridor": ["ISBT", "Clock_Tower", "Sahastradhara_Rd", "Rajpur_Road_N"],
        "keywords": ["char dham", "yatra", "tourist season", "pilgrim", "surge", "summer"],
        "context": "The Char Dham pilgrimage season (May-June and Sept-Oct) injects over 10,000 additional outside vehicles daily into Dehradun's ring roads, primarily moving between Rishikesh/Haridwar exits and foothill routes.",
        "precedent": "Uncontrolled entry of outside commercial buses during morning peaks leads to city-wide average travel time inflation of 30-45%.",
        "recommended_action": "Enforce green-corridor priority for pilgrim convoys along outer ring routes, hold heavy buses at outer holding bays during 8:00-11:00 AM, and broadcast live dynamic VMS signage."
    },
    {
        "id": "clock_tower_paltan_market",
        "corridor": ["Clock_Tower", "Rajpur_Road_S", "Railway_Station", "Ballupur_Chowk"],
        "keywords": ["clock tower", "ghanta ghar", "market", "paltan", "bazaar", "commercial"],
        "context": "Clock Tower (Ghanta Ghar) is the historical convergence point of six major city arterials. High pedestrian volumes and retail deliveries at Paltan Bazaar constantly throttle vehicle throughput.",
        "precedent": "Any partial lane closure at Clock Tower reduces intersection throughput by over 40%, generating shockwaves along Chakrata Road and Rajpur Road.",
        "recommended_action": "Enforce strict delivery-window curbs (no commercial unloading 9 AM - 8 PM), activate rotary signal priority, and encourage bypass routes via Ballupur and Race Course."
    }
]


def retrieve_relevant_precedents(query: str, affected_nodes: list = None, top_k: int = 2) -> list:
    """
    Retrieves the most relevant Dehradun domain precedents and context
    based on query text and affected graph nodes.
    Works deterministically without external vector DB dependencies.
    """
    q = query.lower()
    nodes = set(affected_nodes or [])
    scored = []

    for entry in DEHRADUN_KNOWLEDGE_BASE:
        score = 0
        # Check node overlap
        for node in entry["corridor"]:
            if node in nodes or node.lower().replace("_", " ") in q:
                score += 3

        # Check keyword matches
        for kw in entry["keywords"]:
            if kw in q:
                score += 2

        if score > 0:
            scored.append((score, entry))

    # Sort descending by score
    scored.sort(key=lambda x: x[0], reverse=True)

    if not scored:
        # Default fallback to general corridor precedent
        return [DEHRADUN_KNOWLEDGE_BASE[0]]

    return [item[1] for item in scored[:top_k]]

