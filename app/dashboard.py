"""C8 Dashboard service: workload counts and the health check."""
from app import data
from app.validation import PRIORITIES, STATUSES


def get_status_counts():
    """Return the number of complaints for every status, including zeros."""
    found = data.count_by("status")
    return {status: found.get(status, 0) for status in STATUSES}


def get_priority_counts():
    """Return the number of complaints per priority; 'Not set' covers new ones."""
    found = data.count_by("priority")
    counts = {priority: found.get(priority, 0) for priority in PRIORITIES}
    counts["Not set"] = found.get(None, 0)
    return counts


def is_healthy():
    """Return True when the database answers."""
    return data.check_connection()
