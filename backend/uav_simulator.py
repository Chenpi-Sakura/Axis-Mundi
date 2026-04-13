from __future__ import annotations

import argparse
import json
import math
import time
from copy import deepcopy
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = PROJECT_ROOT / "public" / "data" / "uav-feed.json"

BASE_STATIONS = [
    {
        "station_id": "ST-001",
        "coordinates": [104.018, 30.582],
        "total_hangars": 12,
        "available_hangars": 5,
        "charging_hangars": 3,
        "wind_speed": 3.2,
        "visibility": 7.4,
        "is_flyable": True,
    },
    {
        "station_id": "ST-002",
        "coordinates": [104.077, 30.548],
        "total_hangars": 8,
        "available_hangars": 2,
        "charging_hangars": 2,
        "wind_speed": 4.1,
        "visibility": 6.8,
        "is_flyable": True,
    },
]

ROUTES = [
    {
        "route_id": "route-airport-ring",
        "route_name": "机场净空巡航线",
        "waypoints": [
            [104.002, 30.570, 120],
            [104.024, 30.578, 128],
            [104.018, 30.598, 122],
            [103.994, 30.589, 118],
        ],
        "route_type": "常规",
        "corridor_width": 0.8,
    },
    {
        "route_id": "route-city-emergency",
        "route_name": "城区应急快反线",
        "waypoints": [
            [104.056, 30.533, 92],
            [104.082, 30.548, 96],
            [104.091, 30.570, 102],
            [104.061, 30.582, 94],
        ],
        "route_type": "紧急",
    },
    {
        "route_id": "route-highway-watch",
        "route_name": "机场高速监测线",
        "waypoints": [
            [104.028, 30.607, 108],
            [104.047, 30.612, 111],
            [104.061, 30.598, 106],
            [104.039, 30.592, 102],
        ],
        "route_type": "常规",
    },
    {
        "route_id": "route-logistics-base",
        "route_name": "物流园待命线",
        "waypoints": [
            [104.052, 30.524, 24],
            [104.058, 30.529, 18],
            [104.064, 30.525, 22],
            [104.057, 30.519, 16],
        ],
        "route_type": "返航",
    },
]

UAV_PROFILES = [
    {
        "uav_id": "UAV-001",
        "uav_model": "Matrice 350 RTK",
        "route_index": 0,
        "progress": 0.05,
        "progress_delta": 0.018,
        "battery_percent": 84,
        "link_quality": 96,
        "current_mission_state": "mission",
        "ai_modle": "vision-guard-v2.4",
        "stream_url": "https://example.com/streams/uav-001",
    },
    {
        "uav_id": "UAV-002",
        "uav_model": "Mavic 3E",
        "route_index": 1,
        "progress": 0.28,
        "progress_delta": 0.021,
        "battery_percent": 61,
        "link_quality": 89,
        "current_mission_state": "mission",
        "ai_modle": "vision-guard-v2.4",
        "stream_url": "https://example.com/streams/uav-002",
    },
    {
        "uav_id": "UAV-003",
        "uav_model": "FlyCart 30",
        "route_index": 2,
        "progress": 0.62,
        "progress_delta": 0.014,
        "battery_percent": 42,
        "link_quality": 83,
        "current_mission_state": "returning",
        "ai_modle": "vision-guard-v2.4",
        "stream_url": "https://example.com/streams/uav-003",
    },
    {
        "uav_id": "UAV-004",
        "uav_model": "Matrice 30T",
        "route_index": 3,
        "progress": 0.82,
        "progress_delta": 0.009,
        "battery_percent": 95,
        "link_quality": 98,
        "current_mission_state": "standby",
        "ai_modle": "vision-guard-v2.4",
        "stream_url": "https://example.com/streams/uav-004",
    },
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate mock UAV telemetry for the frontend polling feed.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON path.")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between updates.")
    parser.add_argument("--once", action="store_true", help="Generate a single snapshot and exit.")
    return parser.parse_args()


def interpolate_waypoints(waypoints: list[list[float]], progress: float) -> tuple[float, float, float, float]:
    segment_count = len(waypoints)
    scaled = progress * segment_count
    index = int(scaled) % segment_count
    next_index = (index + 1) % segment_count
    local_progress = scaled - int(scaled)

    start = waypoints[index]
    end = waypoints[next_index]

    lng = start[0] + (end[0] - start[0]) * local_progress
    lat = start[1] + (end[1] - start[1]) * local_progress
    alt = start[2] + (end[2] - start[2]) * local_progress
    heading = calculate_heading(start[0], start[1], end[0], end[1])
    return lng, lat, alt, heading


def calculate_heading(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    delta_lng = math.radians(lng2 - lng1)
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)

    x = math.sin(delta_lng) * math.cos(lat2_rad)
    y = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(delta_lng)
    bearing = math.degrees(math.atan2(x, y))
    return round((bearing + 360) % 360, 1)


def build_detected_tags(state: dict, tick: int) -> list[str]:
    base_tags = {
        "mission": ["巡逻", "路况监测"],
        "standby": ["待命", "热成像待机"],
        "returning": ["返航准备"],
        "landing": ["降落窗口"],
    }

    tags = list(base_tags.get(state["current_mission_state"], ["巡逻"]))
    route_name = ROUTES[state["route_index"]]["route_name"]
    if "应急" in route_name:
        tags.append("快反巡查")
    if tick % 6 == 0 and state["current_mission_state"] == "mission":
        tags.append("路口拥堵")
    if state["battery_percent"] <= 30:
        tags.append("低电量")
    return tags


def update_state(profile: dict, tick: int) -> dict:
    route = ROUTES[profile["route_index"]]
    profile["progress"] = (profile["progress"] + profile["progress_delta"]) % 1.0
    lng, lat, alt, heading = interpolate_waypoints(route["waypoints"], profile["progress"])

    if profile["current_mission_state"] == "mission":
        profile["battery_percent"] = max(18, profile["battery_percent"] - 0.7)
    elif profile["current_mission_state"] == "returning":
        profile["battery_percent"] = max(18, profile["battery_percent"] - 0.4)
    else:
        profile["battery_percent"] = min(98, profile["battery_percent"] + 0.2)

    if profile["battery_percent"] <= 28:
        profile["current_mission_state"] = "returning"
    elif route["route_type"] == "返航":
        profile["current_mission_state"] = "standby" if tick % 8 < 4 else "landing"
    elif route["route_type"] == "紧急":
        profile["current_mission_state"] = "mission"
    elif tick % 10 == 0:
        profile["current_mission_state"] = "mission"

    ground_speed = {
        "mission": 12.0 + profile["route_index"] * 1.4,
        "returning": 9.5 + profile["route_index"],
        "landing": 2.0,
        "standby": 0.0,
    }[profile["current_mission_state"]]

    climb_rate = {
        "mission": math.sin((tick + profile["route_index"]) / 3) * 0.8,
        "returning": -0.4,
        "landing": -0.9,
        "standby": 0.0,
    }[profile["current_mission_state"]]

    profile["link_quality"] = int(max(72, min(99, 88 + math.sin((tick + profile["route_index"]) / 2) * 11)))
    profile["longitude"] = round(lng, 6)
    profile["latitude"] = round(lat, 6)
    profile["alt_relative"] = round(alt if profile["current_mission_state"] != "standby" else 16.0, 1)
    profile["heading"] = heading
    profile["ground_speed"] = round(ground_speed, 1)
    profile["climb_rate"] = round(climb_rate, 1)
    profile["estimated_endurance"] = round(profile["battery_percent"] * 0.32, 1)
    profile["detected_tags"] = build_detected_tags(profile, tick)
    return profile


def export_uav(profile: dict) -> dict:
    return {
        "uav_id": profile["uav_id"],
        "uav_model": profile["uav_model"],
        "longitude": profile["longitude"],
        "latitude": profile["latitude"],
        "ground_speed": profile["ground_speed"],
        "alt_relative": profile["alt_relative"],
        "battery_percent": int(round(profile["battery_percent"])),
        "heading": profile["heading"],
        "climb_rate": profile["climb_rate"],
        "link_quality": int(profile["link_quality"]),
        "estimated_endurance": profile["estimated_endurance"],
        "detected_tags": profile["detected_tags"],
        "current_mission_state": profile["current_mission_state"],
        "ai_modle": profile["ai_modle"],
        "stream_url": profile["stream_url"],
    }


def build_payload(fleet: list[dict], tick: int) -> dict:
    uavs = [export_uav(update_state(profile, tick)) for profile in fleet]
    routes = []
    for route in ROUTES:
        routes.append(
            {
                "route_id": route["route_id"],
                "route_name": route["route_name"],
                "waypoints": route["waypoints"],
                "route_type": route["route_type"],
                "corridor_width": round(0.6 + ROUTES.index(route) * 0.1, 1),
                "eta_timestamp": int(time.time()) + 600,
                "progress_rate": round((tick * 0.07 + ROUTES.index(route) * 0.19) % 1, 2),
            }
        )

    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00", time.localtime()),
        "tick": tick,
        "uavs": uavs,
        "base_stations": deepcopy(BASE_STATIONS),
        "routes": routes,
    }


def write_payload(output: Path, payload: dict) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    fleet = deepcopy(UAV_PROFILES)
    tick = 0

    while True:
        payload = build_payload(fleet, tick)
        write_payload(args.output, payload)
        print(f"[uav-simulator] wrote tick={tick} to {args.output}")

        if args.once:
            break

        tick += 1
        time.sleep(max(0.5, args.interval))


if __name__ == "__main__":
    main()
