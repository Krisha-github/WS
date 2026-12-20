import h3

DEFAULT_RESOLUTION = 5


def latlng_to_h3(lat: float, lon: float, resolution: int = DEFAULT_RESOLUTION) -> str:
    return h3.latlng_to_cell(lat, lon, resolution)


def nearby_cells(cell: str, k: int = 3) -> set[str]:
    return set(h3.grid_disk(cell, k))
