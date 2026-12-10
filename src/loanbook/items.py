"""The equipment that can be borrowed. Kept in step with terraform/items.yaml."""

ITEMS = [
    {"id": "CAM-01", "name": "Mirrorless camera", "lab": "COM1", "category": "camera"},
    {"id": "CAM-02", "name": "Compact video camera", "lab": "COM1", "category": "camera"},
    {"id": "TRI-01", "name": "Tripod", "lab": "COM1", "category": "accessory"},
    {"id": "LAP-01", "name": "13-inch laptop", "lab": "COM3", "category": "laptop"},
    {"id": "LAP-02", "name": "14-inch laptop", "lab": "COM3", "category": "laptop"},
    {"id": "VR-01", "name": "VR headset", "lab": "UTWN", "category": "vr"},
    {"id": "MIC-01", "name": "USB microphone", "lab": "UTWN", "category": "audio"},
]


def list_items(lab=None):
    """All items sorted by ID, or only the items of one lab."""
    items = [dict(i) for i in ITEMS if lab is None or i["lab"] == lab]
    return sorted(items, key=lambda i: i["id"])


def get_item(item_id):
    """The item with this ID, or None."""
    for item in ITEMS:
        if item["id"] == item_id:
            return dict(item)
    return None
