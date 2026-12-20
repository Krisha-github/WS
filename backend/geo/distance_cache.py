import time
from datetime import datetime, timezone

TTL_SECONDS = 30 * 24 * 60 * 60  # 30 days


def make_route_key(
    origin_id: str,
    origin_version: int,
    dest_id: str,
    dest_version: int,
    travel_mode: str = "driving",
    provider: str = "ors",
) -> str:
    return f"{origin_id}_v{origin_version}#{dest_id}_v{dest_version}#{travel_mode}#{provider}"


class InMemoryDistanceCache:
    """Drop-in local cache for testing; swap with DynamoDBDistanceCache in AWS."""

    def __init__(self):
        self._store: dict[str, dict] = {}

    def get(self, route_key: str) -> dict | None:
        rec = self._store.get(route_key)
        if not rec or rec["expires_at"] < int(time.time()):
            return None
        return rec

    def put(
        self,
        route_key: str,
        origin_id: str,
        dest_id: str,
        distance_meters: int | None,
        duration_seconds: int | None,
        status: str = "SUCCESS",
    ) -> dict:
        now = int(time.time())
        item = {
            "route_key": route_key,
            "origin_id": origin_id,
            "destination_id": dest_id,
            "distance_meters": distance_meters,
            "duration_seconds": duration_seconds,
            "status": status,
            "calculated_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": now + TTL_SECONDS,
        }
        self._store[route_key] = item
        return item
