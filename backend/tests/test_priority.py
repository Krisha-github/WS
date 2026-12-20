from allocation.priority import calculate_shortage_score, calculate_priority_score
from weather.open_meteo import score_weather_for_resources


def test_shortage_and_priority():
    s = calculate_shortage_score(requested_quantity=200, available_quantity=50)
    assert s == 0.75

    p = calculate_priority_score(requested_quantity=200, available_quantity=50, weather_severity=0.90)
    assert p == 0.795

    assert calculate_shortage_score(100, 120) == 0.0
    assert calculate_shortage_score(100, 0) == 1.0


def test_weather_scoring():
    cold_dry = score_weather_for_resources(min_temp_c=5.0, total_rain_mm=0.0)
    assert cold_dry["blankets"] == 1.0
    assert cold_dry["warm_clothes"] == 1.0
    assert cold_dry["tarpaulin_sheets"] == 0.0

    warm_rainy = score_weather_for_resources(min_temp_c=22.0, total_rain_mm=50.0)
    assert warm_rainy["blankets"] == 0.0
    assert warm_rainy["warm_clothes"] == 0.0
    assert warm_rainy["tarpaulin_sheets"] == 1.0


if __name__ == "__main__":
    test_shortage_and_priority()
    test_weather_scoring()
    print("All priority and weather tests passed.")
