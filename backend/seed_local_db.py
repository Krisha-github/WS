"""Seed D:/WS/backend/local_db.json with expanded Assam, Meghalaya & Arunachal Pradesh data.

7 regional warehouses, 20 NGOs, 28 OPEN resource requests, and 14 multi-resource pledged donations.

Usage:
    python seed_local_db.py              # Reset and seed core records
    python seed_local_db.py --with-cache # Also pre-warm distance_cache for regional routes
"""

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("LOCAL_DEV", "1")

BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from db import local_repositories as repos
from geo.distance_cache import make_route_key
from geo.h3_index import latlng_to_h3
from geo.haversine import haversine_km


WAREHOUSES = [
    {
        "warehouse_id": "WH-GOALPARA",
        "name": "Goalpara Western Relief Hub",
        "address": "Agia Road, Goalpara, Assam 783101",
        "city": "Goalpara",
        "state": "Assam",
        "region": "Western Meghalaya & Lower Assam",
        "latitude": 26.1641,
        "longitude": 90.6252,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 140, "reserved": 0},
            "warm_clothes": {"physical_stock": 110, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 130, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-GUWAHATI",
        "name": "Guwahati Central Relief Hub",
        "address": "GS Road, Bhangagarh, Guwahati, Assam 781005",
        "city": "Guwahati",
        "state": "Assam",
        "region": "Central Meghalaya & Kamrup",
        "latitude": 26.1445,
        "longitude": 91.7362,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 220, "reserved": 0},
            "warm_clothes": {"physical_stock": 190, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 160, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-HAFLONG",
        "name": "Haflong Hill & Barak Hub",
        "address": "Sarkari Bagan, Haflong, Assam 788819",
        "city": "Haflong",
        "state": "Assam",
        "region": "Southern Assam & Barak Valley",
        "latitude": 25.1647,
        "longitude": 93.0168,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 150, "reserved": 0},
            "warm_clothes": {"physical_stock": 130, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 180, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-TEZPUR",
        "name": "Tezpur Central Assam Depot",
        "address": "Mission Chariali, Tezpur, Assam 784001",
        "city": "Tezpur",
        "state": "Assam",
        "region": "Central Assam & Western Arunachal",
        "latitude": 26.6528,
        "longitude": 92.7926,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 160, "reserved": 0},
            "warm_clothes": {"physical_stock": 140, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 120, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-ITANAGAR",
        "name": "Itanagar Capital Relief Depot",
        "address": "Bank Tinali, Itanagar, Arunachal Pradesh 791111",
        "city": "Itanagar",
        "state": "Arunachal Pradesh",
        "region": "North-Central Assam & Central Arunachal",
        "latitude": 27.0844,
        "longitude": 93.6053,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 180, "reserved": 0},
            "warm_clothes": {"physical_stock": 170, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 100, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-DIBRUGARH",
        "name": "Dibrugarh Upper Assam Hub",
        "address": "Mancotta Road, Dibrugarh, Assam 786001",
        "city": "Dibrugarh",
        "state": "Assam",
        "region": "Upper Assam & SE Arunachal",
        "latitude": 27.4728,
        "longitude": 94.9120,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 170, "reserved": 0},
            "warm_clothes": {"physical_stock": 150, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 140, "reserved": 0},
        },
    },
    {
        "warehouse_id": "WH-ROING",
        "name": "Roing Eastern Frontier Depot",
        "address": "Main Market, Roing, Arunachal Pradesh 792110",
        "city": "Roing",
        "state": "Arunachal Pradesh",
        "region": "Far-Eastern & Northern Arunachal",
        "latitude": 28.1460,
        "longitude": 95.8442,
        "location_version": 1,
        "active": True,
        "accepted_resources": ["blankets", "warm_clothes", "tarpaulin_sheets"],
        "inventory": {
            "blankets": {"physical_stock": 130, "reserved": 0},
            "warm_clothes": {"physical_stock": 125, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 110, "reserved": 0},
        },
    },
]

NGOS = [
    # Kamrup / Guwahati cluster
    {
        "ngo_id": "NGO-GUWAHATI-DISPUR",
        "name": "Dispur Shelter Trust",
        "address": "Dispur Last Gate, Guwahati, Assam 781006",
        "city": "Guwahati",
        "state": "Assam",
        "latitude": 26.1433,
        "longitude": 91.7898,
        "location_version": 1,
        "contact": "+91-98640-10001",
        "active": True,
    },
    {
        "ngo_id": "NGO-GUWAHATI-JALUKBARI",
        "name": "Kamrup Flood Relief Society",
        "address": "Jalukbari Chariali, Guwahati, Assam 781014",
        "city": "Guwahati",
        "state": "Assam",
        "latitude": 26.1538,
        "longitude": 91.6626,
        "location_version": 1,
        "contact": "+91-98640-10002",
        "active": True,
    },
    {
        "ngo_id": "NGO-GUWAHATI-BELTOLA",
        "name": "Beltola Community Care",
        "address": "Beltola Tiniali, Guwahati, Assam 781028",
        "city": "Guwahati",
        "state": "Assam",
        "latitude": 26.1260,
        "longitude": 91.7970,
        "location_version": 1,
        "contact": "+91-98640-10003",
        "active": True,
    },
    # Lower Assam & Western Meghalaya
    {
        "ngo_id": "NGO-GOALPARA-TOWN",
        "name": "Goalpara Riverbank Aid",
        "address": "Boro Bazar, Goalpara, Assam 783101",
        "city": "Goalpara",
        "state": "Assam",
        "latitude": 26.1710,
        "longitude": 90.6180,
        "location_version": 1,
        "contact": "+91-98640-10004",
        "active": True,
    },
    {
        "ngo_id": "NGO-DHUBRI-BRAHMAPUTRA",
        "name": "Dhubri Char Relief Mission",
        "address": "Station Road, Dhubri, Assam 783301",
        "city": "Dhubri",
        "state": "Assam",
        "latitude": 26.0207,
        "longitude": 89.9743,
        "location_version": 1,
        "contact": "+91-98640-10005",
        "active": True,
    },
    {
        "ngo_id": "NGO-TURA-GAROHILLS",
        "name": "Garo Hills Humanitarian Aid",
        "address": "Rongkhon, Tura, Meghalaya 794002",
        "city": "Tura",
        "state": "Meghalaya",
        "latitude": 25.5141,
        "longitude": 90.2032,
        "location_version": 1,
        "contact": "+91-94363-40006",
        "active": True,
    },
    # Central & Eastern Meghalaya
    {
        "ngo_id": "NGO-SHILLONG-POLICEBAZAR",
        "name": "Khasi Hills Winter Care",
        "address": "Police Bazar, Shillong, Meghalaya 793001",
        "city": "Shillong",
        "state": "Meghalaya",
        "latitude": 25.5744,
        "longitude": 91.8832,
        "location_version": 1,
        "contact": "+91-94361-20007",
        "active": True,
    },
    {
        "ngo_id": "NGO-NONGSTOIN-WKH",
        "name": "West Khasi Warmth Collective",
        "address": "New Nongstoin, Meghalaya 793119",
        "city": "Nongstoin",
        "state": "Meghalaya",
        "latitude": 25.5194,
        "longitude": 91.2654,
        "location_version": 1,
        "contact": "+91-94361-20008",
        "active": True,
    },
    {
        "ngo_id": "NGO-JOWAI-JAINTIA",
        "name": "Jaintia Hills Shelter Network",
        "address": "Iawmusiang, Jowai, Meghalaya 793150",
        "city": "Jowai",
        "state": "Meghalaya",
        "latitude": 25.4480,
        "longitude": 92.2089,
        "location_version": 1,
        "contact": "+91-94361-20009",
        "active": True,
    },
    # Southern Assam & Barak Valley
    {
        "ngo_id": "NGO-HAFLONG-DIMAHASAO",
        "name": "Dima Hasao Highland Relief",
        "address": "Lower Haflong, Assam 788819",
        "city": "Haflong",
        "state": "Assam",
        "latitude": 25.1702,
        "longitude": 93.0225,
        "location_version": 1,
        "contact": "+91-94350-30010",
        "active": True,
    },
    {
        "ngo_id": "NGO-SILCHAR-RONGPUR",
        "name": "Barak Tarpaulin & Relief Foundation",
        "address": "Rongpur, Silchar, Assam 788009",
        "city": "Silchar",
        "state": "Assam",
        "latitude": 24.8250,
        "longitude": 92.8020,
        "location_version": 1,
        "contact": "+91-94350-30011",
        "active": True,
    },
    # Central Assam
    {
        "ngo_id": "NGO-TEZPUR-SONITPUR",
        "name": "Sonitpur Relief Forum",
        "address": "Kachari Gaon, Tezpur, Assam 784001",
        "city": "Tezpur",
        "state": "Assam",
        "latitude": 26.6480,
        "longitude": 92.7850,
        "location_version": 1,
        "contact": "+91-94350-40012",
        "active": True,
    },
    {
        "ngo_id": "NGO-NAGAON-CENTRAL",
        "name": "Nagaon Brahmaputra Hope",
        "address": "Haibargaon, Nagaon, Assam 782002",
        "city": "Nagaon",
        "state": "Assam",
        "latitude": 26.3464,
        "longitude": 92.6840,
        "location_version": 1,
        "contact": "+91-94350-40013",
        "active": True,
    },
    {
        "ngo_id": "NGO-JORHAT-TEA",
        "name": "Jorhat Tea-Belt Care Trust",
        "address": "Gar-Ali, Jorhat, Assam 785001",
        "city": "Jorhat",
        "state": "Assam",
        "latitude": 26.7509,
        "longitude": 94.2037,
        "location_version": 1,
        "contact": "+91-94350-40014",
        "active": True,
    },
    # Upper Assam
    {
        "ngo_id": "NGO-DIBRUGARH-SE",
        "name": "Upper Assam Winter Aid",
        "address": "Graham Bazar, Dibrugarh, Assam 786001",
        "city": "Dibrugarh",
        "state": "Assam",
        "latitude": 27.4790,
        "longitude": 94.9185,
        "location_version": 1,
        "contact": "+91-94350-50015",
        "active": True,
    },
    {
        "ngo_id": "NGO-TINSUKIA-DOOMDOOMA",
        "name": "Tinsukia Solidarity Foundation",
        "address": "Thana Chariali, Tinsukia, Assam 786125",
        "city": "Tinsukia",
        "state": "Assam",
        "latitude": 27.4922,
        "longitude": 95.3468,
        "location_version": 1,
        "contact": "+91-94350-50016",
        "active": True,
    },
    # Arunachal Pradesh
    {
        "ngo_id": "NGO-ITANAGAR-NAHARLAGUN",
        "name": "Papum Pare Winter Relief",
        "address": "Naharlagun Main Market, Itanagar, Arunachal Pradesh 791110",
        "city": "Itanagar",
        "state": "Arunachal Pradesh",
        "latitude": 27.1041,
        "longitude": 93.6951,
        "location_version": 1,
        "contact": "+91-94360-60017",
        "active": True,
    },
    {
        "ngo_id": "NGO-BOMDILA-WESTKAMENG",
        "name": "West Kameng Warm Shelter",
        "address": "Main Bazar, Bomdila, Arunachal Pradesh 790001",
        "city": "Bomdila",
        "state": "Arunachal Pradesh",
        "latitude": 27.2645,
        "longitude": 92.4159,
        "location_version": 1,
        "contact": "+91-94360-60018",
        "active": True,
    },
    {
        "ngo_id": "NGO-DIRANG-KAMENG",
        "name": "Dirang Valley Alpine Care",
        "address": "Dirang Main Bazar, West Kameng, Arunachal Pradesh 790101",
        "city": "Dirang",
        "state": "Arunachal Pradesh",
        "latitude": 27.3596,
        "longitude": 92.2409,
        "location_version": 1,
        "contact": "+91-94360-60019",
        "active": True,
    },
    {
        "ngo_id": "NGO-PASIGHAT-SIANG",
        "name": "East Siang Flood & Cold Aid",
        "address": "Gandhi Chowk, Pasighat, Arunachal Pradesh 791102",
        "city": "Pasighat",
        "state": "Arunachal Pradesh",
        "latitude": 28.0667,
        "longitude": 95.3333,
        "location_version": 1,
        "contact": "+91-94360-60020",
        "active": True,
    },
]

# 28 OPEN resource requests across all 20 NGOs (current_stock = 0)
REQUESTS = [
    {"request_id": "REQ-SEED-001", "ngo_id": "NGO-GUWAHATI-DISPUR", "resource": "blankets", "requested_quantity": 75, "current_stock": 0},
    {"request_id": "REQ-SEED-002", "ngo_id": "NGO-GUWAHATI-DISPUR", "resource": "warm_clothes", "requested_quantity": 55, "current_stock": 0},
    {"request_id": "REQ-SEED-003", "ngo_id": "NGO-GUWAHATI-JALUKBARI", "resource": "blankets", "requested_quantity": 60, "current_stock": 0},
    {"request_id": "REQ-SEED-004", "ngo_id": "NGO-GUWAHATI-JALUKBARI", "resource": "tarpaulin_sheets", "requested_quantity": 45, "current_stock": 0},
    {"request_id": "REQ-SEED-005", "ngo_id": "NGO-GUWAHATI-BELTOLA", "resource": "warm_clothes", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-006", "ngo_id": "NGO-GOALPARA-TOWN", "resource": "tarpaulin_sheets", "requested_quantity": 65, "current_stock": 0},
    {"request_id": "REQ-SEED-007", "ngo_id": "NGO-GOALPARA-TOWN", "resource": "blankets", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-008", "ngo_id": "NGO-DHUBRI-BRAHMAPUTRA", "resource": "tarpaulin_sheets", "requested_quantity": 55, "current_stock": 0},
    {"request_id": "REQ-SEED-009", "ngo_id": "NGO-TURA-GAROHILLS", "resource": "blankets", "requested_quantity": 45, "current_stock": 0},
    {"request_id": "REQ-SEED-010", "ngo_id": "NGO-TURA-GAROHILLS", "resource": "tarpaulin_sheets", "requested_quantity": 40, "current_stock": 0},
    {"request_id": "REQ-SEED-011", "ngo_id": "NGO-SHILLONG-POLICEBAZAR", "resource": "blankets", "requested_quantity": 70, "current_stock": 0},
    {"request_id": "REQ-SEED-012", "ngo_id": "NGO-SHILLONG-POLICEBAZAR", "resource": "warm_clothes", "requested_quantity": 60, "current_stock": 0},
    {"request_id": "REQ-SEED-013", "ngo_id": "NGO-NONGSTOIN-WKH", "resource": "warm_clothes", "requested_quantity": 8, "current_stock": 0},
    {"request_id": "REQ-SEED-014", "ngo_id": "NGO-JOWAI-JAINTIA", "resource": "tarpaulin_sheets", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-015", "ngo_id": "NGO-HAFLONG-DIMAHASAO", "resource": "blankets", "requested_quantity": 55, "current_stock": 0},
    {"request_id": "REQ-SEED-016", "ngo_id": "NGO-HAFLONG-DIMAHASAO", "resource": "warm_clothes", "requested_quantity": 45, "current_stock": 0},
    {"request_id": "REQ-SEED-017", "ngo_id": "NGO-SILCHAR-RONGPUR", "resource": "tarpaulin_sheets", "requested_quantity": 80, "current_stock": 0},
    {"request_id": "REQ-SEED-018", "ngo_id": "NGO-TEZPUR-SONITPUR", "resource": "blankets", "requested_quantity": 60, "current_stock": 0},
    {"request_id": "REQ-SEED-019", "ngo_id": "NGO-TEZPUR-SONITPUR", "resource": "tarpaulin_sheets", "requested_quantity": 40, "current_stock": 0},
    {"request_id": "REQ-SEED-020", "ngo_id": "NGO-NAGAON-CENTRAL", "resource": "warm_clothes", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-021", "ngo_id": "NGO-JORHAT-TEA", "resource": "blankets", "requested_quantity": 45, "current_stock": 0},
    {"request_id": "REQ-SEED-022", "ngo_id": "NGO-DIBRUGARH-SE", "resource": "blankets", "requested_quantity": 65, "current_stock": 0},
    {"request_id": "REQ-SEED-023", "ngo_id": "NGO-DIBRUGARH-SE", "resource": "warm_clothes", "requested_quantity": 55, "current_stock": 0},
    {"request_id": "REQ-SEED-024", "ngo_id": "NGO-TINSUKIA-DOOMDOOMA", "resource": "tarpaulin_sheets", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-025", "ngo_id": "NGO-ITANAGAR-NAHARLAGUN", "resource": "blankets", "requested_quantity": 70, "current_stock": 0},
    {"request_id": "REQ-SEED-026", "ngo_id": "NGO-ITANAGAR-NAHARLAGUN", "resource": "warm_clothes", "requested_quantity": 60, "current_stock": 0},
    {"request_id": "REQ-SEED-027", "ngo_id": "NGO-BOMDILA-WESTKAMENG", "resource": "warm_clothes", "requested_quantity": 50, "current_stock": 0},
    {"request_id": "REQ-SEED-028", "ngo_id": "NGO-DIRANG-KAMENG", "resource": "blankets", "requested_quantity": 8, "current_stock": 0},
    {"request_id": "REQ-SEED-029", "ngo_id": "NGO-PASIGHAT-SIANG", "resource": "tarpaulin_sheets", "requested_quantity": 55, "current_stock": 0},
]

# 14 multi-resource pledged donations (unassigned initially to demonstrate Step 1 H3 depth)
DONATIONS = [
    {
        "donation_id": "DON-SEED-001",
        "donor_id": "local-donor-1",
        "resource": "multiple",
        "resources": {"blankets": 40, "warm_clothes": 20, "tarpaulin_sheets": 0},
        "pledged_quantity": 60,
        "collection_mode": "DROP_OFF",
        "donor_address": "Panbazar, Guwahati, Assam 781001",
        "latitude": 26.1856,
        "longitude": 91.7458,
    },
    {
        "donation_id": "DON-SEED-002",
        "donor_id": "local-donor-2",
        "resource": "multiple",
        "resources": {"blankets": 15, "warm_clothes": 40, "tarpaulin_sheets": 10},
        "pledged_quantity": 65,
        "collection_mode": "PICKUP",
        "donor_address": "Ganeshguri, Dispur, Guwahati, Assam 781006",
        "latitude": 26.1506,
        "longitude": 91.7810,
    },
    {
        "donation_id": "DON-SEED-003",
        "donor_id": "local-donor-3",
        "resource": "blankets",
        "resources": {"blankets": 35, "warm_clothes": 0, "tarpaulin_sheets": 0},
        "pledged_quantity": 35,
        "collection_mode": "DROP_OFF",
        "donor_address": "Bapujinagar, Goalpara, Assam 783101",
        "latitude": 26.1695,
        "longitude": 90.6312,
    },
    {
        "donation_id": "DON-SEED-004",
        "donor_id": "local-donor-4",
        "resource": "multiple",
        "resources": {"blankets": 20, "warm_clothes": 0, "tarpaulin_sheets": 30},
        "pledged_quantity": 50,
        "collection_mode": "PICKUP",
        "donor_address": "Dhubri Town, Dhubri, Assam 783301",
        "latitude": 26.0210,
        "longitude": 89.9780,
    },
    {
        "donation_id": "DON-SEED-005",
        "donor_id": "local-donor-5",
        "resource": "multiple",
        "resources": {"blankets": 30, "warm_clothes": 25, "tarpaulin_sheets": 0},
        "pledged_quantity": 55,
        "collection_mode": "DROP_OFF",
        "donor_address": "Laitumkhrah, Shillong, Meghalaya 793003",
        "latitude": 25.5736,
        "longitude": 91.8961,
    },
    {
        "donation_id": "DON-SEED-006",
        "donor_id": "local-donor-6",
        "resource": "tarpaulin_sheets",
        "resources": {"blankets": 0, "warm_clothes": 0, "tarpaulin_sheets": 40},
        "pledged_quantity": 40,
        "collection_mode": "PICKUP",
        "donor_address": "Iawmusiang, Jowai, Meghalaya 793150",
        "latitude": 25.4480,
        "longitude": 92.2089,
    },
    {
        "donation_id": "DON-SEED-007",
        "donor_id": "local-donor-7",
        "resource": "multiple",
        "resources": {"blankets": 25, "warm_clothes": 0, "tarpaulin_sheets": 35},
        "pledged_quantity": 60,
        "collection_mode": "DROP_OFF",
        "donor_address": "Sarkari Bagan, Haflong, Assam 788819",
        "latitude": 25.1680,
        "longitude": 93.0210,
    },
    {
        "donation_id": "DON-SEED-008",
        "donor_id": "local-donor-8",
        "resource": "tarpaulin_sheets",
        "resources": {"blankets": 0, "warm_clothes": 0, "tarpaulin_sheets": 45},
        "pledged_quantity": 45,
        "collection_mode": "PICKUP",
        "donor_address": "Hospital Road, Silchar, Assam 788014",
        "latitude": 24.8190,
        "longitude": 92.7905,
    },
    {
        "donation_id": "DON-SEED-009",
        "donor_id": "local-donor-9",
        "resource": "multiple",
        "resources": {"blankets": 30, "warm_clothes": 20, "tarpaulin_sheets": 0},
        "pledged_quantity": 50,
        "collection_mode": "DROP_OFF",
        "donor_address": "Mahabhairab, Tezpur, Assam 784001",
        "latitude": 26.6495,
        "longitude": 92.7960,
    },
    {
        "donation_id": "DON-SEED-010",
        "donor_id": "local-donor-10",
        "resource": "multiple",
        "resources": {"blankets": 25, "warm_clothes": 35, "tarpaulin_sheets": 0},
        "pledged_quantity": 60,
        "collection_mode": "PICKUP",
        "donor_address": "Naharlagun, Itanagar, Arunachal Pradesh 791110",
        "latitude": 27.1045,
        "longitude": 93.6940,
    },
    {
        "donation_id": "DON-SEED-011",
        "donor_id": "local-donor-11",
        "resource": "warm_clothes",
        "resources": {"blankets": 0, "warm_clothes": 40, "tarpaulin_sheets": 0},
        "pledged_quantity": 40,
        "collection_mode": "PICKUP",
        "donor_address": "Main Market, Bomdila, Arunachal Pradesh 790001",
        "latitude": 27.2650,
        "longitude": 92.4160,
    },
    {
        "donation_id": "DON-SEED-012",
        "donor_id": "local-donor-12",
        "resource": "multiple",
        "resources": {"blankets": 40, "warm_clothes": 30, "tarpaulin_sheets": 20},
        "pledged_quantity": 90,
        "collection_mode": "DROP_OFF",
        "donor_address": "Chowkidinghee, Dibrugarh, Assam 786001",
        "latitude": 27.4755,
        "longitude": 94.9090,
    },
    {
        "donation_id": "DON-SEED-013",
        "donor_id": "local-donor-13",
        "resource": "multiple",
        "resources": {"blankets": 25, "warm_clothes": 25, "tarpaulin_sheets": 15},
        "pledged_quantity": 65,
        "collection_mode": "DROP_OFF",
        "donor_address": "Deopani Road, Roing, Arunachal Pradesh 792110",
        "latitude": 28.1490,
        "longitude": 95.8400,
    },
    {
        "donation_id": "DON-SEED-014",
        "donor_id": "local-donor-14",
        "resource": "blankets",
        "resources": {"blankets": 30, "warm_clothes": 0, "tarpaulin_sheets": 0},
        "pledged_quantity": 30,
        "collection_mode": "PICKUP",
        "donor_address": "Dirang Main Market, West Kameng, Arunachal Pradesh 790101",
        "latitude": 27.3596,
        "longitude": 92.2409,
    },
]


def seed(reset: bool = True, with_cache: bool = False) -> None:
    if reset:
        db_path = repos._db_path()
        if db_path.exists():
            db_path.unlink()

    warehouses_seeded = []
    for wh in WAREHOUSES:
        rec = dict(wh)
        rec["h3_cell"] = latlng_to_h3(rec["latitude"], rec["longitude"])
        warehouses_seeded.append(repos.create_warehouse(rec))

    ngos_seeded = []
    for ngo in NGOS:
        rec = dict(ngo)
        rec["h3_cell"] = latlng_to_h3(rec["latitude"], rec["longitude"])
        ngos_seeded.append(repos.create_ngo(rec))

    for req in REQUESTS:
        rec = dict(req)
        rec.setdefault("approved_incoming_quantity", 0)
        repos.create_request(rec)

    donations_seeded = []
    for don in DONATIONS:
        rec = dict(don)
        rec["h3_cell"] = latlng_to_h3(rec["latitude"], rec["longitude"])
        rec["assigned_warehouse_id"] = None
        rec["assigned_warehouse_address"] = None
        rec["estimated_distance_meters"] = None
        donations_seeded.append(repos.create_donation(rec))

    cache_entries = 0
    if with_cache:
        cache = repos.LocalDistanceCache()
        # Pre-warm warehouse -> NGO routes up to 250 km straight-line
        for wh in warehouses_seeded:
            for ngo in ngos_seeded:
                straight_km = haversine_km(
                    wh["latitude"], wh["longitude"],
                    ngo["latitude"], ngo["longitude"],
                )
                if straight_km <= 250:
                    road_m = int(round(straight_km * 1000 * 1.32))
                    dur_s = int(round(road_m / 9.5))
                    key = make_route_key(
                        wh["warehouse_id"], wh["location_version"],
                        ngo["ngo_id"], ngo["location_version"],
                    )
                    cache.put(key, wh["warehouse_id"], ngo["ngo_id"], road_m, dur_s, status="SUCCESS")
                    cache_entries += 1

        # Pre-warm donor -> warehouse routes up to 250 km straight-line
        for don in donations_seeded:
            for wh in warehouses_seeded:
                straight_km = haversine_km(
                    don["latitude"], don["longitude"],
                    wh["latitude"], wh["longitude"],
                )
                if straight_km <= 250:
                    road_m = int(round(straight_km * 1000 * 1.32))
                    dur_s = int(round(road_m / 9.5))
                    key = make_route_key(
                        don["donation_id"], 1,
                        wh["warehouse_id"], wh["location_version"],
                    )
                    cache.put(key, don["donation_id"], wh["warehouse_id"], road_m, dur_s, status="SUCCESS")
                    cache_entries += 1

    print(
        f"Seeded {repos._db_path()} -> "
        f"{len(WAREHOUSES)} warehouses, {len(NGOS)} NGOs, "
        f"{len(REQUESTS)} requests, {len(DONATIONS)} pledged donations"
        + (f", {cache_entries} cached routes" if with_cache else "")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Warm Share local_db.json")
    parser.add_argument("--no-reset", action="store_true", help="Keep existing records and upsert")
    parser.add_argument("--with-cache", action="store_true", help="Pre-warm distance_cache with NE road estimates")
    args = parser.parse_args()
    seed(reset=not args.no_reset, with_cache=args.with_cache)
