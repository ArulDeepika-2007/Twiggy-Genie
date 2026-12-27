"""Distance discovery using only separately verified restaurant locations."""
import json
import math
from pathlib import Path

REGISTRY = Path(__file__).resolve().parent / "dataset" / "verified_locations.json"


def coordinates(lat, lng):
    if type(lat) not in (float, int) or type(lng) not in (float, int):
        raise ValueError("Latitude and longitude must be numbers")
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lng


def verified_locations(path=REGISTRY):
    records = json.loads(path.read_text(encoding="utf-8-sig"))
    result = {}
    for record in records:
        if not isinstance(record, dict) or not all(
            isinstance(record.get(key), str) and record[key].strip()
            for key in ("restaurant_id", "source", "verified_at")
        ):
            raise ValueError("Verified locations require an ID, source and verification date")
        lat, lng = coordinates(record.get("lat"), record.get("lng"))
        if record["restaurant_id"] in result:
            raise ValueError("Duplicate verified restaurant location")
        result[record["restaurant_id"]] = (lat, lng)
    return result


def distance_km(first, second):
    a, b = map(math.radians, (first[0], second[0]))
    dlat = b - a
    dlng = math.radians(second[1] - first[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(dlng / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def nearby_restaurants(restaurants, lat, lng, city=None, registry=None):
    point = coordinates(lat, lng)
    locations = verified_locations() if registry is None else registry
    result = []
    for restaurant in restaurants:
        if city and restaurant["city"].casefold() != city.casefold():
            continue
        if restaurant["id"] in locations:
            result.append({"restaurant": restaurant,
                           "distance_km": distance_km(point, locations[restaurant["id"]])})
    return sorted(result, key=lambda item: (item["distance_km"], item["restaurant"]["id"]))
