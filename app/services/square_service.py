import datetime

import requests
from flask import current_app

from app.errors import ServiceError
from app.utils import local_now, local_timezone, ttl_cache

SEARCH_URL = "https://connect.squareup.com/v2/orders/search"


def _yesterday_range():
    """Yesterday from local midnight to midnight, as RFC 3339 timestamps."""
    tz = local_timezone()
    today = local_now().date()
    yesterday = today - datetime.timedelta(days=1)
    start = datetime.datetime.combine(yesterday, datetime.time.min, tz)
    end = datetime.datetime.combine(yesterday, datetime.time(23, 59, 59, 999000), tz)
    return start.isoformat(timespec="milliseconds"), end.isoformat(timespec="milliseconds")


def _fetch_orders(start_at, end_at):
    headers = {
        "Authorization": f"Bearer {current_app.config['SQUARE_ACCESS_TOKEN']}",
        "Content-Type": "application/json"
    }
    body = {
        "location_ids": [current_app.config["SQUARE_LOCATION_ID"]],
        "limit": 500,
        "query": {
            "filter": {
                "date_time_filter": {"created_at": {"start_at": start_at, "end_at": end_at}},
                "state_filter": {"states": ["COMPLETED"]}
            },
            "sort": {"sort_field": "CREATED_AT", "sort_order": "DESC"}
        }
    }

    orders = []
    while True:
        response = requests.post(SEARCH_URL, headers=headers, json=body, timeout=20)
        response.raise_for_status()
        data = response.json()
        orders.extend(data.get("orders", []))
        cursor = data.get("cursor")
        if not cursor:
            return orders
        body["cursor"] = cursor


@ttl_cache(ttl_seconds=600)
def get_top_dishes():
    try:
        item_counter = {}
        for order in _fetch_orders(*_yesterday_range()):
            for line_item in order.get("line_items", []):
                name = line_item.get("name", "Unnamed Item")
                quantity = int(float(line_item.get("quantity", "1")))
                item_counter[name] = item_counter.get(name, 0) + quantity
    except Exception as e:
        print(f"❌ Error fetching Square orders: {type(e).__name__}: {e}")
        raise ServiceError("Could not load sales data from Square.") from e

    top_items = sorted(item_counter.items(), key=lambda x: x[1], reverse=True)[:5]
    return [{"name": name, "sold": count} for name, count in top_items]
