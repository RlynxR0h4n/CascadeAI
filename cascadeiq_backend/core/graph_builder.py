import copy
import json

import networkx as nx

from utils.exceptions import (
    GraphValidationException,
    GraphSerializationException,
    NodeNotFoundException,
)
from utils.validators import (
    validate_node_id,
    validate_node_type,
    validate_edge_weight,
    validate_capacity,
    validate_coordinates,
)


# ========== Edge Direction Contract (FIX 2) ==========
# SUPPLIER → DEPENDENT (always)
# Edge: source = supplier, target = dependent
# Weight: dependency strength (how much target depends on source)

VALID_DIRECTIONS = {
    "power":      {"water", "hospital", "telecom", "agri", "datacenter", "power"},
    "water":      {"hospital", "agri", "water"},
    "telecom":    {"hospital", "telecom"},
    "agri":       {"agri"},
    "datacenter": {"power", "hospital", "telecom"},
}


def build_andhra_pradesh_graph() -> nx.MultiDiGraph:
    """
    Creates 50-node graph with realistic Andhra Pradesh infrastructure.

    Returns: Fully initialized, validated NetworkX MultiDiGraph.

    Determinism:
      - Every call produces IDENTICAL graph (no randomness)
      - Initial loads set to 60% of capacity
      - All nodes start with status = "healthy"
    """
    G = nx.MultiDiGraph()

    # ================================================================
    # NODE DEFINITIONS — 50 nodes total
    # Categories: Power(7), Substation(5), Water(8), Hospital(8),
    #             Telecom(8), Agriculture(10), Emergency(1), Datacenter(3)
    # ================================================================

    nodes = [
        # ----- Power Generation (7) -----
        {"id": "nagarjuna_sagar_dam",          "name": "Nagarjuna Sagar Dam Power Station",         "type": "power", "capacity": 1860.0, "latitude": 16.5730, "longitude": 79.3130, "population_served": 2500000},
        {"id": "srisailam_hydro",              "name": "Srisailam Hydroelectric Plant",             "type": "power", "capacity": 1670.0, "latitude": 15.8510, "longitude": 78.8690, "population_served": 2000000},
        {"id": "ramagundam_thermal",           "name": "Ramagundam Thermal Power Station",          "type": "power", "capacity": 2400.0, "latitude": 18.7557, "longitude": 79.4740, "population_served": 3000000},
        {"id": "simhadri_thermal",             "name": "Simhadri Thermal Power Plant",              "type": "power", "capacity": 2000.0, "latitude": 17.6460, "longitude": 83.1870, "population_served": 2200000},
        {"id": "krishnapatnam_thermal",        "name": "Krishnapatnam Thermal Power Plant",         "type": "power", "capacity": 1800.0, "latitude": 14.2570, "longitude": 80.1150, "population_served": 1800000},
        {"id": "mylavaram_hydro",              "name": "Mylavaram Hydroelectric Station",           "type": "power", "capacity": 960.0,  "latitude": 16.8470, "longitude": 80.6520, "population_served": 800000},
        {"id": "kurnool_solar_park",           "name": "Kurnool Ultra Mega Solar Park",             "type": "power", "capacity": 1000.0, "latitude": 15.8281, "longitude": 78.0373, "population_served": 900000},

        # ----- Power Substations (5) -----
        {"id": "hyderabad_main_substation",    "name": "Hyderabad Main Grid Substation",            "type": "power", "capacity": 3500.0, "latitude": 17.3850, "longitude": 78.4867, "population_served": 10000000},
        {"id": "vijayawada_substation",        "name": "Vijayawada Grid Substation",                "type": "power", "capacity": 2500.0, "latitude": 16.5062, "longitude": 80.6480, "population_served": 4500000},
        {"id": "visakhapatnam_substation",     "name": "Visakhapatnam Grid Substation",             "type": "power", "capacity": 2200.0, "latitude": 17.6868, "longitude": 83.2185, "population_served": 3500000},
        {"id": "tirupati_substation",          "name": "Tirupati Grid Substation",                  "type": "power", "capacity": 1500.0, "latitude": 13.6288, "longitude": 79.4192, "population_served": 2000000},
        {"id": "guntur_substation",            "name": "Guntur Grid Substation",                    "type": "power", "capacity": 1800.0, "latitude": 16.3067, "longitude": 80.4365, "population_served": 2500000},
        {"id": "warangal_substation",          "name": "Warangal Grid Substation",                  "type": "power", "capacity": 1200.0, "latitude": 17.9784, "longitude": 79.5941, "population_served": 1800000},

        # ----- Water Systems (8) -----
        {"id": "hyderabad_water_main",         "name": "Hyderabad Water Treatment Main",            "type": "water", "capacity": 1400.0, "latitude": 17.4400, "longitude": 78.3489, "population_served": 8000000},
        {"id": "visakhapatnam_water",          "name": "Visakhapatnam Water Treatment Plant",       "type": "water", "capacity": 600.0,  "latitude": 17.7231, "longitude": 83.2394, "population_served": 2500000},
        {"id": "vijayawada_water",             "name": "Vijayawada Water Treatment Plant",          "type": "water", "capacity": 500.0,  "latitude": 16.5175, "longitude": 80.6301, "population_served": 2000000},
        {"id": "irrigation_command_krishna",   "name": "Krishna River Irrigation Command",          "type": "water", "capacity": 2000.0, "latitude": 16.1820, "longitude": 80.1560, "population_served": 5000000},
        {"id": "irrigation_command_godavari",  "name": "Godavari River Irrigation Command",         "type": "water", "capacity": 1800.0, "latitude": 17.0100, "longitude": 81.7800, "population_served": 4500000},
        {"id": "tirupati_water",               "name": "Tirupati Water Supply System",              "type": "water", "capacity": 300.0,  "latitude": 13.6500, "longitude": 79.4200, "population_served": 1500000},
        {"id": "guntur_water",                 "name": "Guntur Water Treatment Plant",              "type": "water", "capacity": 400.0,  "latitude": 16.3100, "longitude": 80.4400, "population_served": 1200000},
        {"id": "kurnool_water",                "name": "Kurnool Water Treatment Plant",             "type": "water", "capacity": 350.0,  "latitude": 15.8300, "longitude": 78.0500, "population_served": 1000000},

        # ----- Hospitals (8) -----
        {"id": "gandhi_medical_college",       "name": "Gandhi Medical College & Hospital",         "type": "hospital", "capacity": 1200.0, "latitude": 17.3753, "longitude": 78.4744, "population_served": 3000000},
        {"id": "osmania_general",              "name": "Osmania General Hospital",                  "type": "hospital", "capacity": 1500.0, "latitude": 17.3616, "longitude": 78.4747, "population_served": 3500000},
        {"id": "nizam_institute",              "name": "Nizam's Institute of Medical Sciences",     "type": "hospital", "capacity": 750.0,  "latitude": 17.3932, "longitude": 78.3914, "population_served": 2000000},
        {"id": "kgh_visakhapatnam",            "name": "King George Hospital Visakhapatnam",        "type": "hospital", "capacity": 1100.0, "latitude": 17.7151, "longitude": 83.3036, "population_served": 2500000},
        {"id": "vijayawada_government_hosp",   "name": "Vijayawada Government General Hospital",    "type": "hospital", "capacity": 900.0,  "latitude": 16.5150, "longitude": 80.6300, "population_served": 2000000},
        {"id": "tirupati_svims",               "name": "SVIMS Tirupati",                            "type": "hospital", "capacity": 600.0,  "latitude": 13.6350, "longitude": 79.4190, "population_served": 1500000},
        {"id": "guntur_government_hosp",       "name": "Guntur Government General Hospital",        "type": "hospital", "capacity": 800.0,  "latitude": 16.3000, "longitude": 80.4350, "population_served": 1800000},
        {"id": "kurnool_general_hosp",         "name": "Kurnool General Hospital",                  "type": "hospital", "capacity": 500.0,  "latitude": 15.8200, "longitude": 78.0400, "population_served": 1200000},

        # ----- Telecom (8) -----
        {"id": "hyderabad_telecom_main",       "name": "Hyderabad Telecom Exchange Main",           "type": "telecom", "capacity": 5000.0, "latitude": 17.4380, "longitude": 78.4982, "population_served": 10000000},
        {"id": "visakhapatnam_telecom",        "name": "Visakhapatnam Telecom Exchange",            "type": "telecom", "capacity": 2500.0, "latitude": 17.7215, "longitude": 83.2540, "population_served": 3000000},
        {"id": "vijayawada_telecom",           "name": "Vijayawada Telecom Exchange",               "type": "telecom", "capacity": 2000.0, "latitude": 16.5100, "longitude": 80.6350, "population_served": 2500000},
        {"id": "fiber_backbone_route_1",       "name": "Fiber Backbone Route 1 (Hyd-Vij)",          "type": "telecom", "capacity": 10000.0, "latitude": 16.9500, "longitude": 79.5700, "population_served": 5000000},
        {"id": "fiber_backbone_route_2",       "name": "Fiber Backbone Route 2 (Hyd-Vizag)",        "type": "telecom", "capacity": 8000.0,  "latitude": 17.5600, "longitude": 80.8500, "population_served": 4000000},
        {"id": "tirupati_telecom",             "name": "Tirupati Telecom Exchange",                 "type": "telecom", "capacity": 1500.0, "latitude": 13.6300, "longitude": 79.4200, "population_served": 1500000},
        {"id": "guntur_telecom",               "name": "Guntur Telecom Exchange",                   "type": "telecom", "capacity": 1200.0, "latitude": 16.3050, "longitude": 80.4370, "population_served": 1200000},
        {"id": "kurnool_telecom",              "name": "Kurnool Telecom Exchange",                  "type": "telecom", "capacity": 1000.0, "latitude": 15.8250, "longitude": 78.0450, "population_served": 900000},

        # ----- Agriculture (10) -----
        {"id": "krishna_delta_irrigation",     "name": "Krishna Delta Irrigation Pumps",            "type": "agri", "capacity": 800.0,  "latitude": 16.0300, "longitude": 80.8200, "population_served": 3000000},
        {"id": "godavari_delta_irrigation",    "name": "Godavari Delta Irrigation Pumps",           "type": "agri", "capacity": 750.0,  "latitude": 16.7400, "longitude": 81.6900, "population_served": 2800000},
        {"id": "rayalaseema_irrigation",       "name": "Rayalaseema Irrigation Pump Station",       "type": "agri", "capacity": 600.0,  "latitude": 15.3500, "longitude": 78.4800, "population_served": 2000000},
        {"id": "agri_processing_krishna",      "name": "Krishna Agri Processing Center",            "type": "agri", "capacity": 400.0,  "latitude": 16.1500, "longitude": 80.5000, "population_served": 1500000},
        {"id": "agri_processing_godavari",     "name": "Godavari Agri Processing Center",           "type": "agri", "capacity": 350.0,  "latitude": 16.8500, "longitude": 81.5000, "population_served": 1300000},
        {"id": "agri_cooperative_guntur",      "name": "Guntur Agricultural Cooperative",           "type": "agri", "capacity": 300.0,  "latitude": 16.2700, "longitude": 80.4500, "population_served": 1000000},
        {"id": "agri_cooperative_kurnool",     "name": "Kurnool Agricultural Cooperative",          "type": "agri", "capacity": 250.0,  "latitude": 15.8000, "longitude": 78.0600, "population_served": 800000},
        {"id": "cold_storage_hyderabad",       "name": "Hyderabad Cold Storage Hub",                "type": "agri", "capacity": 500.0,  "latitude": 17.3500, "longitude": 78.5500, "population_served": 2000000},
        {"id": "anantapur_irrigation",         "name": "Anantapur Irrigation Pump Station",         "type": "agri", "capacity": 450.0,  "latitude": 14.6819, "longitude": 77.6006, "population_served": 1500000},
        {"id": "nellore_aquaculture",          "name": "Nellore Aquaculture Processing",            "type": "agri", "capacity": 350.0,  "latitude": 14.4426, "longitude": 79.9865, "population_served": 1200000},

        # ----- Emergency / Datacenter (3) -----
        {"id": "hyd_emergency_datacenter",     "name": "Hyderabad Data Center Emergency Power",     "type": "datacenter", "capacity": 500.0,  "latitude": 17.4435, "longitude": 78.3772, "population_served": 5000000},
        {"id": "vizag_disaster_recovery",      "name": "Visakhapatnam Disaster Recovery Center",    "type": "datacenter", "capacity": 300.0,  "latitude": 17.7300, "longitude": 83.2400, "population_served": 3000000},
        {"id": "amaravati_gov_datacenter",     "name": "Amaravati Government Data Center",          "type": "datacenter", "capacity": 400.0,  "latitude": 16.5410, "longitude": 80.5150, "population_served": 4000000},
    ]

    # Add all 50 nodes
    for node in nodes:
        G.add_node(
            node["id"],
            name=node["name"],
            type=node["type"],
            capacity=node["capacity"],
            current_load=node["capacity"] * 0.82,  # 60% initial load
            latitude=node["latitude"],
            longitude=node["longitude"],
            population_served=node["population_served"],
            status="healthy",
        )

    # ================================================================
    # EDGE DEFINITIONS — ~150 edges
    # Direction: SUPPLIER → DEPENDENT
    # Weight: dependency strength [0, 1]
    # ================================================================

    edges = [
        # ----- Power Generation → Substations -----
        ("nagarjuna_sagar_dam",     "hyderabad_main_substation",    0.7, "Nagarjuna Sagar → Hyderabad grid"),
        ("nagarjuna_sagar_dam",     "vijayawada_substation",        0.5, "Nagarjuna Sagar → Vijayawada grid"),
        ("nagarjuna_sagar_dam",     "guntur_substation",            0.4, "Nagarjuna Sagar → Guntur grid"),
        ("srisailam_hydro",         "hyderabad_main_substation",    0.6, "Srisailam → Hyderabad grid"),
        ("srisailam_hydro",         "tirupati_substation",          0.4, "Srisailam → Tirupati grid"),
        ("srisailam_hydro",         "guntur_substation",            0.3, "Srisailam → Guntur grid"),
        ("ramagundam_thermal",      "hyderabad_main_substation",    0.8, "Ramagundam → Hyderabad grid"),
        ("ramagundam_thermal",      "visakhapatnam_substation",     0.5, "Ramagundam → Vizag grid"),
        ("simhadri_thermal",        "visakhapatnam_substation",     0.9, "Simhadri → Vizag grid"),
        ("krishnapatnam_thermal",   "tirupati_substation",          0.7, "Krishnapatnam → Tirupati grid"),
        ("krishnapatnam_thermal",   "vijayawada_substation",        0.4, "Krishnapatnam → Vijayawada grid"),
        ("mylavaram_hydro",         "vijayawada_substation",        0.6, "Mylavaram → Vijayawada grid"),
        ("mylavaram_hydro",         "guntur_substation",            0.5, "Mylavaram → Guntur grid"),
        ("kurnool_solar_park",      "hyderabad_main_substation",    0.3, "Kurnool Solar → Hyderabad grid"),
        ("kurnool_solar_park",      "tirupati_substation",          0.3, "Kurnool Solar → Tirupati grid"),

        # ----- Power Generation → Warangal Substation -----
        ("ramagundam_thermal",      "warangal_substation",          0.6, "Ramagundam → Warangal grid"),
        ("nagarjuna_sagar_dam",     "warangal_substation",          0.4, "Nagarjuna Sagar → Warangal grid"),

        # ----- Warangal Substation → Regional Infrastructure -----
        ("warangal_substation",     "irrigation_command_godavari",  0.4, "Warangal grid → Godavari irrigation"),
        ("hyderabad_main_substation", "warangal_substation",        0.3, "Hyderabad grid → Warangal grid"),

        # ----- Substations → Water Systems -----
        ("hyderabad_main_substation",   "hyderabad_water_main",       0.9, "Hyderabad grid → Hyd water treatment"),
        ("visakhapatnam_substation",    "visakhapatnam_water",        0.8, "Vizag grid → Vizag water"),
        ("vijayawada_substation",       "vijayawada_water",           0.8, "Vijayawada grid → Vijayawada water"),
        ("vijayawada_substation",       "irrigation_command_krishna", 0.7, "Vijayawada grid → Krishna irrigation"),
        ("visakhapatnam_substation",    "irrigation_command_godavari",0.6, "Vizag grid → Godavari irrigation"),
        ("tirupati_substation",         "tirupati_water",             0.8, "Tirupati grid → Tirupati water"),
        ("guntur_substation",           "guntur_water",               0.8, "Guntur grid → Guntur water"),
        ("hyderabad_main_substation",   "kurnool_water",              0.4, "Hyderabad grid → Kurnool water"),

        # ----- Substations → Hospitals -----
        ("hyderabad_main_substation",   "gandhi_medical_college",     0.9, "Hyderabad grid → Gandhi Hospital"),
        ("hyderabad_main_substation",   "osmania_general",            0.9, "Hyderabad grid → Osmania Hospital"),
        ("hyderabad_main_substation",   "nizam_institute",            0.8, "Hyderabad grid → NIMS"),
        ("visakhapatnam_substation",    "kgh_visakhapatnam",          0.9, "Vizag grid → KGH"),
        ("vijayawada_substation",       "vijayawada_government_hosp", 0.9, "Vijayawada grid → Vijayawada GGH"),
        ("tirupati_substation",         "tirupati_svims",             0.8, "Tirupati grid → SVIMS"),
        ("guntur_substation",           "guntur_government_hosp",     0.8, "Guntur grid → Guntur GGH"),
        ("hyderabad_main_substation",   "kurnool_general_hosp",       0.5, "Hyderabad grid → Kurnool hospital"),

        # ----- Substations → Telecom -----
        ("hyderabad_main_substation",   "hyderabad_telecom_main",     0.9, "Hyderabad grid → Hyd telecom"),
        ("visakhapatnam_substation",    "visakhapatnam_telecom",      0.8, "Vizag grid → Vizag telecom"),
        ("vijayawada_substation",       "vijayawada_telecom",         0.8, "Vijayawada grid → Vijayawada telecom"),
        ("hyderabad_main_substation",   "fiber_backbone_route_1",     0.7, "Hyderabad grid → Fiber route 1"),
        ("hyderabad_main_substation",   "fiber_backbone_route_2",     0.6, "Hyderabad grid → Fiber route 2"),
        ("tirupati_substation",         "tirupati_telecom",           0.7, "Tirupati grid → Tirupati telecom"),
        ("guntur_substation",           "guntur_telecom",             0.7, "Guntur grid → Guntur telecom"),
        ("hyderabad_main_substation",   "kurnool_telecom",            0.4, "Hyderabad grid → Kurnool telecom"),

        # ----- Substations → Agriculture -----
        ("vijayawada_substation",       "krishna_delta_irrigation",   0.7, "Vijayawada grid → Krishna delta pumps"),
        ("visakhapatnam_substation",    "godavari_delta_irrigation",  0.6, "Vizag grid → Godavari delta pumps"),
        ("tirupati_substation",         "rayalaseema_irrigation",     0.5, "Tirupati grid → Rayalaseema pumps"),
        ("guntur_substation",           "agri_cooperative_guntur",    0.6, "Guntur grid → Guntur agri coop"),
        ("hyderabad_main_substation",   "cold_storage_hyderabad",     0.5, "Hyderabad grid → Cold storage"),
        ("tirupati_substation",         "anantapur_irrigation",       0.4, "Tirupati grid → Anantapur pumps"),
        ("tirupati_substation",         "nellore_aquaculture",        0.5, "Tirupati grid → Nellore aquaculture"),
        ("hyderabad_main_substation",   "agri_cooperative_kurnool",   0.3, "Hyderabad grid → Kurnool agri coop"),

        # ----- Substations → Datacenters -----
        ("hyderabad_main_substation",   "hyd_emergency_datacenter",   0.8, "Hyderabad grid → Hyd datacenter"),
        ("visakhapatnam_substation",    "vizag_disaster_recovery",    0.7, "Vizag grid → Vizag DC"),
        ("vijayawada_substation",       "amaravati_gov_datacenter",   0.7, "Vijayawada grid → Amaravati DC"),

        # ----- Water → Hospitals -----
        ("hyderabad_water_main",        "gandhi_medical_college",     0.4, "Hyd water → Gandhi Hospital"),
        ("hyderabad_water_main",        "osmania_general",            0.7, "Hyd water → Osmania Hospital"),
        ("hyderabad_water_main",        "nizam_institute",            0.6, "Hyd water → NIMS"),
        ("visakhapatnam_water",         "kgh_visakhapatnam",          0.7, "Vizag water → KGH"),
        ("vijayawada_water",            "vijayawada_government_hosp", 0.6, "Vijayawada water → Vijayawada GGH"),
        ("tirupati_water",              "tirupati_svims",             0.6, "Tirupati water → SVIMS"),
        ("guntur_water",                "guntur_government_hosp",     0.5, "Guntur water → Guntur GGH"),
        ("kurnool_water",               "kurnool_general_hosp",       0.5, "Kurnool water → Kurnool hospital"),

        # ----- Water → Agriculture -----
        ("irrigation_command_krishna",  "krishna_delta_irrigation",   0.9, "Krishna command → Krishna delta"),
        ("irrigation_command_krishna",  "agri_processing_krishna",    0.7, "Krishna command → Krishna agri proc"),
        ("irrigation_command_godavari", "godavari_delta_irrigation",  0.9, "Godavari command → Godavari delta"),
        ("irrigation_command_godavari", "agri_processing_godavari",   0.7, "Godavari command → Godavari agri proc"),
        ("irrigation_command_krishna",  "agri_cooperative_guntur",    0.5, "Krishna command → Guntur agri coop"),
        ("kurnool_water",               "agri_cooperative_kurnool",   0.6, "Kurnool water → Kurnool agri coop"),
        ("kurnool_water",               "rayalaseema_irrigation",     0.5, "Kurnool water → Rayalaseema pumps"),
        ("tirupati_water",              "nellore_aquaculture",        0.4, "Tirupati water → Nellore aquaculture"),
        ("guntur_water",                "agri_cooperative_guntur",    0.4, "Guntur water → Guntur agri coop"),

        # ----- Telecom → Hospitals -----
        ("hyderabad_telecom_main",      "gandhi_medical_college",     0.2, "Hyd telecom → Gandhi Hospital"),
        ("hyderabad_telecom_main",      "osmania_general",            0.5, "Hyd telecom → Osmania Hospital"),
        ("hyderabad_telecom_main",      "nizam_institute",            0.4, "Hyd telecom → NIMS"),
        ("visakhapatnam_telecom",       "kgh_visakhapatnam",          0.5, "Vizag telecom → KGH"),
        ("vijayawada_telecom",          "vijayawada_government_hosp", 0.4, "Vijayawada telecom → Vijayawada GGH"),
        ("tirupati_telecom",            "tirupati_svims",             0.4, "Tirupati telecom → SVIMS"),
        ("guntur_telecom",              "guntur_government_hosp",     0.3, "Guntur telecom → Guntur GGH"),
        ("kurnool_telecom",             "kurnool_general_hosp",       0.3, "Kurnool telecom → Kurnool hospital"),

        # ----- Datacenter → Power (emergency backup) -----
        ("hyd_emergency_datacenter",    "hyderabad_main_substation",  0.3, "Hyd DC → Hyderabad grid (backup)"),
        ("vizag_disaster_recovery",     "visakhapatnam_substation",   0.2, "Vizag DC → Vizag grid (backup)"),
        ("amaravati_gov_datacenter",    "vijayawada_substation",      0.2, "Amaravati DC → Vijayawada grid (backup)"),

        # ----- Datacenter → Hospitals -----
        ("hyd_emergency_datacenter",    "gandhi_medical_college",     0.3, "Hyd DC → Gandhi Hospital (records)"),
        ("hyd_emergency_datacenter",    "osmania_general",            0.3, "Hyd DC → Osmania Hospital (records)"),
        ("vizag_disaster_recovery",     "kgh_visakhapatnam",          0.3, "Vizag DC → KGH (records)"),
        ("amaravati_gov_datacenter",    "vijayawada_government_hosp", 0.3, "Amaravati DC → Vijayawada GGH (records)"),

        # ----- Datacenter → Telecom -----
        ("hyd_emergency_datacenter",    "hyderabad_telecom_main",     0.4, "Hyd DC → Hyd telecom (data)"),
        ("vizag_disaster_recovery",     "visakhapatnam_telecom",      0.3, "Vizag DC → Vizag telecom (data)"),
        ("amaravati_gov_datacenter",    "vijayawada_telecom",         0.3, "Amaravati DC → Vijayawada telecom (data)"),

        # ----- Fiber Backbone → Regional Telecom -----
        ("fiber_backbone_route_1",      "vijayawada_telecom",         0.6, "Fiber route 1 → Vijayawada telecom"),
        ("fiber_backbone_route_1",      "guntur_telecom",             0.4, "Fiber route 1 → Guntur telecom"),
        ("fiber_backbone_route_2",      "visakhapatnam_telecom",      0.6, "Fiber route 2 → Vizag telecom"),
        ("fiber_backbone_route_2",      "kurnool_telecom",            0.3, "Fiber route 2 → Kurnool telecom"),

        # ----- Cross-regional power interconnections -----
        ("hyderabad_main_substation",   "vijayawada_substation",      0.4, "Hyderabad grid → Vijayawada grid"),
        ("vijayawada_substation",       "visakhapatnam_substation",   0.3, "Vijayawada grid → Vizag grid"),
        ("vijayawada_substation",       "guntur_substation",          0.5, "Vijayawada grid → Guntur grid"),
        ("hyderabad_main_substation",   "tirupati_substation",        0.3, "Hyderabad grid → Tirupati grid"),

        # ----- Water system interconnections -----
        ("hyderabad_water_main",        "kurnool_water",              0.3, "Hyd water → Kurnool water backup"),
        ("irrigation_command_krishna",  "guntur_water",               0.3, "Krishna command → Guntur water"),

        # ----- Agriculture processing chains -----
        ("agri_processing_krishna",     "cold_storage_hyderabad",     0.4, "Krishna agri proc → Hyd cold storage"),
        ("agri_processing_godavari",    "cold_storage_hyderabad",     0.3, "Godavari agri proc → Hyd cold storage"),

        # ----- Telecom backbone interconnection -----
        ("hyderabad_telecom_main",      "fiber_backbone_route_1",     0.5, "Hyd telecom → Fiber route 1"),
        ("hyderabad_telecom_main",      "fiber_backbone_route_2",     0.5, "Hyd telecom → Fiber route 2"),

        # ----- Additional water → agri links -----
        ("irrigation_command_krishna",  "nellore_aquaculture",        0.3, "Krishna command → Nellore aquaculture"),
        ("irrigation_command_godavari", "cold_storage_hyderabad",     0.2, "Godavari command → Hyd cold storage"),

        # ----- Additional power → agri direct -----
        ("vijayawada_substation",       "agri_processing_krishna",    0.4, "Vijayawada grid → Krishna agri proc"),
        ("visakhapatnam_substation",    "agri_processing_godavari",   0.4, "Vizag grid → Godavari agri proc"),
        ("hyderabad_main_substation",   "anantapur_irrigation",       0.3, "Hyderabad grid → Anantapur pumps"),
        ("guntur_substation",           "krishna_delta_irrigation",   0.4, "Guntur grid → Krishna delta pumps"),
        ("guntur_substation",           "agri_processing_krishna",    0.3, "Guntur grid → Krishna agri proc"),

        # ----- Additional telecom → fiber -----
        ("vijayawada_telecom",          "fiber_backbone_route_1",     0.3, "Vijayawada telecom → Fiber route 1"),
        ("visakhapatnam_telecom",       "fiber_backbone_route_2",     0.3, "Vizag telecom → Fiber route 2"),

        # ----- Irrigation → agri processing -----
        ("krishna_delta_irrigation",    "agri_processing_krishna",    0.5, "Krishna delta → Krishna agri proc"),
        ("godavari_delta_irrigation",   "agri_processing_godavari",   0.5, "Godavari delta → Godavari agri proc"),
        ("rayalaseema_irrigation",      "anantapur_irrigation",       0.4, "Rayalaseema → Anantapur pumps"),
        ("rayalaseema_irrigation",      "agri_cooperative_kurnool",   0.3, "Rayalaseema → Kurnool agri coop"),

        # ----- Emergency datacenter cross-links -----
        ("hyd_emergency_datacenter",    "nizam_institute",            0.2, "Hyd DC → NIMS (records)"),
        ("amaravati_gov_datacenter",    "guntur_government_hosp",     0.2, "Amaravati DC → Guntur GGH (records)"),

        # ----- Additional power → water -----
        ("guntur_substation",           "irrigation_command_krishna", 0.4, "Guntur grid → Krishna irrigation"),
        ("visakhapatnam_substation",    "visakhapatnam_water",        0.3, "Vizag grid → Vizag water (backup)"),

        # ----- Additional cross-regional -----
        ("tirupati_substation",         "guntur_substation",          0.2, "Tirupati grid → Guntur grid"),
        ("guntur_substation",           "vijayawada_substation",      0.3, "Guntur grid → Vijayawada grid"),
         
    ]    

    for source, target, weight, desc in edges:
        G.add_edge(source, target, weight=weight, description=desc)

    # Validate before returning
    is_valid, errors = validate_graph(G)
    if not is_valid:
        raise GraphValidationException(errors)

    return G


def validate_edge_direction(graph: nx.MultiDiGraph) -> list:
    """
    FIX 2 — Enforce SUPPLIER → DEPENDENT direction rule.

    Valid supplier → dependent relationships:
      power      → [water, hospital, telecom, agri, datacenter, power(substation)]
      water      → [hospital, agri]
      telecom    → [hospital]
      datacenter → [power, hospital, telecom]

    Returns list of violations (empty = valid).
    """
    violations = []
    for u, v, _ in graph.edges(data=True):
        source_type = graph.nodes[u]["type"]
        target_type = graph.nodes[v]["type"]
        allowed_targets = VALID_DIRECTIONS.get(source_type, set())
        if target_type not in allowed_targets:
            violations.append(
                f"Invalid edge direction: {u} ({source_type}) → {v} ({target_type})"
            )
    return violations


def validate_graph(graph: nx.MultiDiGraph) -> tuple:
    """
    Validate graph integrity. Returns (is_valid, list_of_errors).

    Checks:
      - All nodes have required attributes
      - Capacity > 0 for all nodes
      - Current_load >= 0
      - All edge weights in [0, 1]
      - No self-loops
      - No orphaned nodes
      - Valid geographic coordinates
      - Edge direction contract (FIX 2)
    """
    errors = []

    required_attrs = {"name", "type", "capacity", "current_load", "latitude", "longitude", "population_served", "status"}

    for node_id in graph.nodes:
        node_data = graph.nodes[node_id]

        # Required attributes
        missing = required_attrs - set(node_data.keys())
        if missing:
            errors.append(f"Node {node_id} missing attributes: {missing}")
            continue

        # Validate type
        if not validate_node_type(node_data["type"]):
            errors.append(f"Node {node_id} has invalid type: {node_data['type']}")

        # Validate capacity
        if not validate_capacity(node_data["capacity"]):
            errors.append(f"Node {node_id} has invalid capacity: {node_data['capacity']}")

        # Validate load
        if node_data["current_load"] < 0:
            errors.append(f"Node {node_id} has negative load: {node_data['current_load']}")

        # Validate coordinates
        if not validate_coordinates(node_data["latitude"], node_data["longitude"]):
            errors.append(f"Node {node_id} has invalid coordinates")

    # Self-loops
    for u, v, _ in graph.edges(data=True):
        if u == v:
            errors.append(f"Self-loop detected: {u} → {v}")

    # Edge weights
    for u, v, data in graph.edges(data=True):
        if not validate_edge_weight(data.get("weight", -1)):
            errors.append(f"Edge {u} → {v} has invalid weight: {data.get('weight')}")

    # Orphaned nodes
    for node_id in graph.nodes:
        if graph.degree(node_id) == 0:
            errors.append(f"Orphaned node: {node_id}")

    # Edge direction contract (FIX 2)
    direction_violations = validate_edge_direction(graph)
    errors.extend(direction_violations)

    return (len(errors) == 0, errors)


def serialize_graph(graph: nx.MultiDiGraph) -> dict:
    """Convert graph to JSON-serializable dict. Returns deepcopy-safe dict."""
    nodes = []
    for node_id in sorted(graph.nodes):
        node_data = dict(graph.nodes[node_id])
        node_data["id"] = node_id
        nodes.append(node_data)

    edges = []
    for u, v, data in graph.edges(data=True):
        edge = {"source": u, "target": v, **data}
        edges.append(edge)

    return {"nodes": nodes, "edges": edges}


def deserialize_graph(data: dict) -> nx.MultiDiGraph:
    """Reconstruct graph from serialized dict. Validates after reconstruction."""
    try:
        G = nx.MultiDiGraph()

        for node in data["nodes"]:
            node_id = node.pop("id")
            G.add_node(node_id, **node)

        for edge in data["edges"]:
            source = edge.pop("source")
            target = edge.pop("target")
            G.add_edge(source, target, **edge)

        is_valid, errors = validate_graph(G)
        if not is_valid:
            raise GraphValidationException(errors)

        return G
    except (KeyError, TypeError) as e:
        raise GraphSerializationException(f"Failed to deserialize graph: {e}")


def get_graph_metrics(graph: nx.MultiDiGraph) -> dict:
    """Returns structural metrics: counts, density, capacity totals."""
    total_capacity = sum(graph.nodes[n]["capacity"] for n in graph.nodes)
    total_load = sum(graph.nodes[n]["current_load"] for n in graph.nodes)
    total_population = sum(graph.nodes[n]["population_served"] for n in graph.nodes)

    return {
        "total_nodes": graph.number_of_nodes(),
        "total_edges": graph.number_of_edges(),
        "density": nx.density(graph),
        "total_capacity_mw": total_capacity,
        "total_current_load_mw": total_load,
        "total_population_served": total_population,
    }


def get_node_by_id(graph: nx.MultiDiGraph, node_id: str) -> dict:
    """Safely retrieve node. Raises NodeNotFoundException if not found."""
    if node_id not in graph.nodes:
        raise NodeNotFoundException(node_id)
    data = dict(graph.nodes[node_id])
    data["id"] = node_id
    return data
