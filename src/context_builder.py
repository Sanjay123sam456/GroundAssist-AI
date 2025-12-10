# src/context_builder.py

import pandas as pd
import re

# Load CSV files
customers = pd.read_csv("data/customers.csv")
stores = pd.read_csv("data/stores.csv")
inventory = pd.read_csv("data/inventory.csv")
orders = pd.read_csv("data/orders.csv")

def get_customer(customer_id):
    """Return customer details as dictionary"""
    row = customers[customers["customer_id"] == customer_id].iloc[0]
    return row.to_dict()
import math
from datetime import datetime

def haversine(lat1, lon1, lat2, lon2):
    """Rough distance in km between two lat/lon points."""
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) *
         math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def find_nearest_store(user_lat, user_lon):
    """Return the closest store to the given user location."""
    def dist(row):
        return haversine(user_lat, user_lon, row["lat"], row["lon"])

    stores_copy = stores.copy()
    stores_copy["distance_km"] = stores_copy.apply(dist, axis=1)
    return stores_copy.sort_values("distance_km").iloc[0].to_dict()

def is_store_open(store, current_hour=None):
    """Check if store is open at the given hour (or now)."""
    if current_hour is None:
        current_hour = datetime.now().hour
    return store["open_hour"] <= current_hour < store["close_hour"]
def get_last_order(customer_id):
    """Return the last order of a customer as a dict, or None if no orders."""
    customer_orders = orders[orders["customer_id"] == customer_id]
    if customer_orders.empty:
        return None
    row = customer_orders.iloc[-1]
    return row.to_dict()


def build_context(user_message, customer_id, user_lat, user_lon):
    """
    Build a context dict that combines:
    - customer profile
    - nearest store + distance
    - whether store is open now
    - last order
    - raw user message
    """
    customer = get_customer(customer_id)
    store = find_nearest_store(user_lat, user_lon)
    open_now = is_store_open(store)
    last_order = get_last_order(customer_id)

    ctx = {
        "customer": customer,
        "nearest_store": store,
        "store_open_now": open_now,
        "last_order": last_order,
        "raw_user_message": user_message,
    }
    return ctx
def _infer_product_from_message(message: str) -> str | None:
    """
    Very simple product name detection from user message.
    You can extend this later.
    """
    msg = message.lower()
    if "cocoa" in msg or "hot chocolate" in msg:
        return "Hot Cocoa"
    if "sneaker" in msg or "shoe" in msg:
        return "Sneakers"
    return None


def _infer_size_from_message(message: str) -> str | None:
    """
    Try to detect a size number in the message (like 'size 10').
    Returns size as string or None.
    """
    msg = message.lower()
    # look for 'size 10', 'size 9', etc.
    m = re.search(r"size\s+(\d{1,2})", msg)
    if m:
        return m.group(1)
    # fallback: any standalone 1–2 digit number
    m2 = re.search(r"\b(\d{1,2})\b", msg)
    if m2:
        return m2.group(1)
    return None


def check_inventory_for_message(store_id: int, user_message: str) -> dict:
    """
    Check inventory for the nearest store based on what the user asked.

    Returns a dict like:
    {
      "product": "Sneakers",
      "size": "10",
      "matches": <DataFrame with matching rows>,
      "available": True/False,
      "reason": "human readable explanation"
    }
    """
    prod = _infer_product_from_message(user_message)
    size = _infer_size_from_message(user_message)

    store_items = inventory[inventory["store_id"] == store_id]

    if prod is None:
        # No clear product mentioned – just show what's in stock
        in_stock = store_items[store_items["in_stock"] == True]
        return {
            "product": None,
            "size": None,
            "matches": in_stock,
            "available": not in_stock.empty,
            "reason": "No specific product detected; listing all in-stock items."
        }

    # Filter by product
    matches = store_items[store_items["product_name"] == prod]

    # If size detected and product uses sizes, filter further
    if size is not None:
        matches = matches[matches["size"].astype(str) == str(size)]

    available_df = matches[matches["in_stock"] == True]

    available = not available_df.empty

    reason = ""
    if matches.empty:
        reason = f"No records found for {prod} at this store."
    elif available:
        reason = "Requested item is in stock."
    else:
        reason = "Requested item exists but is currently out of stock."

    return {
        "product": prod,
        "size": size,
        "matches": matches,
        "available": available,
        "reason": reason,
    }


