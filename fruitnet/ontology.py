"""Common ontology of FruitNet LK (lecture slides 111-113).

The common ontology holds the knowledge shared by ALL agents: fruit types,
locations, distances, the transport cost model and the market rules.
Each agent keeps its own *personal ontology* (stock, budget, prices ...)
inside the agent itself. Agents are kept small and separate from the
ontology so that they run with fewer resources (slide 113).
"""

import math

ONTOLOGY_NAME = "fruitnet-ontology"

# ---------------------------------------------------------------- Fruits
# base_price = typical farm-gate price (Rs/kg), shelf_life = days before spoiling
FRUITS = {
    "mango":     {"base_price": 220, "shelf_life": 6},
    "banana":    {"base_price": 120, "shelf_life": 5},
    "pineapple": {"base_price": 170, "shelf_life": 8},
    "papaya":    {"base_price": 130, "shelf_life": 4},
}

# ---------------------------------------------------------------- Locations
# (latitude, longitude) of Sri Lankan towns used in the model
LOCATIONS = {
    "Colombo":      (6.9271, 79.8612),
    "Kandy":        (7.2906, 80.6337),
    "Galle":        (6.0535, 80.2210),
    "Jaffna":       (9.6615, 80.0255),
    "Negombo":      (7.2008, 79.8737),
    "Dambulla":     (7.8742, 80.6511),
    "Embilipitiya": (6.3439, 80.8490),
    "Kurunegala":   (7.4863, 80.3623),
    "Anuradhapura": (8.3114, 80.4037),
    "Matale":       (7.4675, 80.6234),
}

ROAD_FACTOR = 1.35  # road distance is roughly 1.35 x straight-line distance


def distance_km(a: str, b: str) -> float:
    """Approximate road distance between two towns (haversine x road factor)."""
    if a == b:
        return 0.0
    (lat1, lon1), (lat2, lon2) = LOCATIONS[a], LOCATIONS[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * 6371 * math.asin(math.sqrt(h)) * ROAD_FACTOR, 1)


# ---------------------------------------------------------------- Transport
INITIAL_FUEL_PRICE = 370.0  # Rs per litre (diesel)
LORRY_KM_PER_LITRE = 7.0
LORRY_FIXED_COST_PER_KM = 55.0  # driver, tyres, maintenance
LORRY_LOAD_KG = 1500


def lorry_cost_per_km(fuel_price: float) -> float:
    return fuel_price / LORRY_KM_PER_LITRE + LORRY_FIXED_COST_PER_KM


def transport_cost_per_kg(origin: str, dest: str, fuel_price: float) -> float:
    """Estimated transport cost per kg (used by farmers when quoting a delivered price)."""
    return distance_km(origin, dest) * lorry_cost_per_km(fuel_price) / LORRY_LOAD_KG


# ---------------------------------------------------------------- Market rules
# Anti-hoarding rule enforced by the Coordinator (message agent):
MAX_DAILY_PURCHASE_KG = 600  # per buyer, per fruit, per day
# Token given to legitimate businesses so they can join the platform (authentication)
REGISTRATION_TOKEN = "FRUITNET-2026"

# ---------------------------------------------------------------- Protocols
PROTOCOL_MARKET_DAY = "market-day"        # clock broadcasts (Environment)
PROTOCOL_NEWS = "news"                    # weather / fuel broadcasts
PROTOCOL_REQUEST = "fipa-request"         # registration, quotas
PROTOCOL_DF = "df-search"                 # yellow pages lookup
PROTOCOL_BLACKBOARD = "blackboard"        # post to / read from blackboard
PROTOCOL_CNP = "fipa-contract-net"        # contracting (slide 130)
PROTOCOL_NEGOTIATION = "negotiation"      # constraint relaxation (slide 131)
PROTOCOL_TRANSPORT = "transport-contract-net"  # sub-contracting transport
PROTOCOL_DELIVERY = "delivery"
PROTOCOL_DEAL_REPORT = "deal-report"
PROTOCOL_GOVERNANCE = "governance"        # warnings / suspensions

# The phases of one market day, broadcast by the Environment agent
DAY_PHASES = [
    "day-start",   # customers buy, stock ages, needs posted on blackboard
    "plan",        # Coordinator sends harvest quotas (organisational coordination)
    "harvest",     # farmers harvest
    "cfp",         # supermarkets call for proposals (Contract-Net)
    "award",       # supermarkets award contracts / negotiate
    "allocate",    # farmers confirm orders and sub-contract transport
    "transport",   # farmers choose lorries, lorries deliver
    "day-end",     # Coordinator updates market prices, checks rules
]
