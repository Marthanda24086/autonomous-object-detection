"""
Class Ontology and Category Mapping System for ForensiRoad.
Unifies categories across COCO, Cityscapes, BDD100K, RDD2022, and ForensiRoad Internal Schema.
"""

from typing import Dict, Any, Optional, List, Tuple
from enum import Enum

class SuperCategory(str, Enum):
    ROAD_USER = "road_user"
    TRAFFIC_INFRASTRUCTURE = "traffic_infrastructure"
    ROAD_HAZARD = "road_hazard"
    ROAD_SURFACE = "road_surface"
    ENVIRONMENT = "environment"

# Central ForensiRoad Standard Ontology (Canonical IDs and Standard Names)
CANONICAL_CLASSES = {
    # 1. Road Users
    1: {"name": "car", "super": SuperCategory.ROAD_USER, "desc": "Passenger automobiles, sedans, hatchbacks, coupes"},
    2: {"name": "suv", "super": SuperCategory.ROAD_USER, "desc": "Sport utility vehicles, crossovers"},
    3: {"name": "van", "super": SuperCategory.ROAD_USER, "desc": "Passenger and cargo vans, minivans"},
    4: {"name": "truck", "super": SuperCategory.ROAD_USER, "desc": "Medium to heavy commercial freight trucks"},
    5: {"name": "bus", "super": SuperCategory.ROAD_USER, "desc": "Transit, intercity, and school buses"},
    6: {"name": "motorcycle", "super": SuperCategory.ROAD_USER, "desc": "Motorcycles, scooters, mopeds"},
    7: {"name": "bicycle", "super": SuperCategory.ROAD_USER, "desc": "Bicycles and human-powered or e-bikes"},
    8: {"name": "pedestrian", "super": SuperCategory.ROAD_USER, "desc": "Persons on foot, standing, walking, jogging"},
    9: {"name": "rider", "super": SuperCategory.ROAD_USER, "desc": "Persons actively mounted on bicycles or motorcycles"},
    10: {"name": "animal", "super": SuperCategory.ROAD_USER, "desc": "Domestic or wild animals entering road corridor"},

    # 2. Traffic Infrastructure
    20: {"name": "traffic_light", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "Overhead or pole-mounted signal lights"},
    21: {"name": "traffic_sign", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "General regulatory or informational road sign"},
    22: {"name": "stop_sign", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "Octagonal red STOP regulatory sign"},
    23: {"name": "speed_limit_sign", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "Speed restriction regulatory sign"},
    24: {"name": "traffic_cone", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "Temporary orange cones channelizing traffic"},
    25: {"name": "guardrail", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "W-beam metal barriers along road shoulder"},
    26: {"name": "central_median", "super": SuperCategory.TRAFFIC_INFRASTRUCTURE, "desc": "Concrete or jersey barriers dividing directions"},

    # 3. Road Hazards (RDD2022 taxonomy compliant)
    40: {"name": "pothole", "code": "D40", "super": SuperCategory.ROAD_HAZARD, "desc": "Potholes and structural pavement cavities (>25mm deep)"},
    41: {"name": "longitudinal_crack", "code": "D00", "super": SuperCategory.ROAD_HAZARD, "desc": "Linear cracks parallel to travel direction"},
    42: {"name": "transverse_crack", "code": "D10", "super": SuperCategory.ROAD_HAZARD, "desc": "Thermal shrinkage cracks perpendicular to road"},
    43: {"name": "alligator_crack", "code": "D20", "super": SuperCategory.ROAD_HAZARD, "desc": "Fatigue cracking network showing sub-base failure"},
    44: {"name": "road_debris", "super": SuperCategory.ROAD_HAZARD, "desc": "Fallen objects, tire treads, or foreign obstacles"},

    # 4. Road Surfaces & Markings
    60: {"name": "drivable_road", "super": SuperCategory.ROAD_SURFACE, "desc": "Asphalt or concrete road surface available for travel"},
    61: {"name": "lane_marking", "super": SuperCategory.ROAD_SURFACE, "desc": "Solid, dashed, white, or yellow painted lane stripes"},
    62: {"name": "sidewalk", "super": SuperCategory.ROAD_SURFACE, "desc": "Paved pedestrian walkway separated by curb"},
    63: {"name": "crosswalk", "super": SuperCategory.ROAD_SURFACE, "desc": "Zebra or ladder pedestrian crossing markings"}
}

# Cross-Dataset Source Mapping Registries
COCO_TO_CANONICAL = {
    0: 8,   # person -> pedestrian
    1: 7,   # bicycle -> bicycle
    2: 1,   # car -> car
    3: 6,   # motorcycle -> motorcycle
    5: 5,   # bus -> bus
    7: 4,   # truck -> truck
    9: 20,  # traffic light -> traffic_light
    11: 22, # stop sign -> stop_sign
    14: 10, # bird -> animal
    15: 10, # cat -> animal
    16: 10, # dog -> animal
    17: 10, # horse -> animal
    18: 10, # sheep -> animal
    19: 10, # cow -> animal
}

BDD100K_TO_CANONICAL = {
    "pedestrian": 8,
    "rider": 9,
    "car": 1,
    "truck": 4,
    "bus": 5,
    "train": None,
    "motorcycle": 6,
    "bicycle": 7,
    "traffic light": 20,
    "traffic sign": 21
}

RDD2022_TO_CANONICAL = {
    "D00": 41, # Longitudinal crack
    "D10": 42, # Transverse crack
    "D20": 43, # Alligator crack
    "D40": 40  # Pothole
}

CITYSCAPES_TO_CANONICAL = {
    0: 60,  # road -> drivable_road
    1: 62,  # sidewalk -> sidewalk
    2: None,# building
    3: 26,  # wall / barrier
    4: 25,  # fence / guardrail
    5: None,# pole
    6: 20,  # traffic light
    7: 21,  # traffic sign
    8: None,# vegetation
    9: None,# terrain
    10: None,# sky
    11: 8,  # person -> pedestrian
    12: 9,  # rider -> rider
    13: 1,  # car -> car
    14: 4,  # truck -> truck
    15: 5,  # bus -> bus
    16: None,# train
    17: 6,  # motorcycle
    18: 7   # bicycle
}

def resolve_to_canonical(source_name: str, raw_class: Any) -> Optional[Dict[str, Any]]:
    """
    Translates a raw class ID or string from a specific source dataset into ForensiRoad canonical ontology.
    """
    canonical_id = None
    if source_name.lower() == "coco":
        canonical_id = COCO_TO_CANONICAL.get(int(raw_class))
    elif source_name.lower() == "bdd100k":
        canonical_id = BDD100K_TO_CANONICAL.get(str(raw_class).lower())
    elif source_name.lower() == "rdd2022":
        canonical_id = RDD2022_TO_CANONICAL.get(str(raw_class).upper())
    elif source_name.lower() == "cityscapes":
        canonical_id = CITYSCAPES_TO_CANONICAL.get(int(raw_class))
        
    if canonical_id is not None and canonical_id in CANONICAL_CLASSES:
        res = dict(CANONICAL_CLASSES[canonical_id])
        res["canonical_id"] = canonical_id
        res["source_dataset"] = source_name
        res["source_raw_class"] = raw_class
        return res
    return None
