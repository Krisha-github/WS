from weather.open_meteo import fetch_48h_weather
from geo.geocoding import geocode_address
from geo.routing import fetch_distance_matrix

print("1. Weather (Open-Meteo, Shillong):")
print(fetch_48h_weather(25.5788, 91.8933))

print("\n2. Geocoding (Geoapify, Guwahati):")
geo = geocode_address({"city": "Guwahati", "state": "Assam", "country": "India"})
print(geo)

print("\n3. Routing (ORS, Guwahati -> Shillong):")
dist_m, dur_s = fetch_distance_matrix([(26.1445, 91.7362)], [(25.5788, 91.8933)])
print("Distance (m):", dist_m, "Duration (s):", dur_s)
