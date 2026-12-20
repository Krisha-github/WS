import os
import boto3

dynamodb = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "ap-south-1"))


def get_table(env_var: str, default_name: str):
    return dynamodb.Table(os.environ.get(env_var, default_name))


users_table = get_table("USERS_TABLE", "Users")
warehouses_table = get_table("WAREHOUSES_TABLE", "Warehouses")
ngos_table = get_table("NGOS_TABLE", "NGOs")
donations_table = get_table("DONATIONS_TABLE", "Donations")
requests_table = get_table("REQUESTS_TABLE", "NGORequests")
weather_table = get_table("WEATHER_TABLE", "WeatherRecords")
distance_cache_table = get_table("DISTANCE_CACHE_TABLE", "DistanceCache")
batches_table = get_table("BATCHES_TABLE", "AllocationBatches")
deliveries_table = get_table("DELIVERIES_TABLE", "Deliveries")
