import os

if os.getenv("LOCAL_DEV") == "1":
    from db import local_repositories as repos
else:
    from db import repositories as repos


def update_delivery_status(delivery_id: str, new_status: str, updated_by: str) -> dict:
    if new_status not in ("DISPATCHED", "DELIVERED"):
        raise ValueError(f"Unsupported delivery status: {new_status}")

    delivery = repos.get_delivery(delivery_id)
    if not delivery:
        raise ValueError(f"Delivery {delivery_id} not found")

    if new_status == "DISPATCHED" and delivery["status"] == "READY_FOR_DISPATCH":
        return repos.dispatch_delivery(delivery_id, updated_by)

    if new_status == "DELIVERED" and delivery["status"] == "DISPATCHED":
        return repos.mark_delivery_delivered(delivery_id, updated_by)

    return delivery
