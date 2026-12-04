"""C7 Assignment and status: priority, technician, status rules and history."""
from app import data
from app.errors import NotAllowed, NotFound, RuleError
from app.validation import validate_priority, validate_status

# Which statuses may follow each status.
TRANSITIONS = {
    "Pending": ("In Progress",),
    "In Progress": ("In Progress", "Resolved"),
    "Resolved": (),
}


def _open_complaint(connection, complaint_id):
    """Lock a complaint and refuse changes once it is resolved."""
    complaint = data.lock_complaint(connection, complaint_id)
    if complaint is None:
        raise NotFound()
    if complaint["status"] == "Resolved":
        raise RuleError("This complaint is resolved and can no longer be changed.")
    return complaint


def set_priority(connection, user, complaint_id, priority):
    """Set Low, Medium or High priority (administrators only)."""
    if user["role"] != "admin":
        raise NotAllowed()
    errors = validate_priority(priority)
    if errors:
        raise RuleError(*errors)
    _open_complaint(connection, complaint_id)
    data.save_priority(connection, complaint_id, priority)


def assign_technician(connection, user, complaint_id, technician_id):
    """Assign an existing technician to a complaint (administrators only)."""
    if user["role"] != "admin":
        raise NotAllowed()
    valid = str(technician_id).isdigit() and len(str(technician_id)) < 10
    technician = data.fetch_user(user_id=int(technician_id)) if valid else None
    if not technician or technician["role"] != "technician":
        raise RuleError("Choose a valid technician.")
    _open_complaint(connection, complaint_id)
    data.save_assignment(connection, complaint_id, technician["user_id"])


def prioritise_and_assign(user, complaint_id, priority, technician_id):
    """Apply priority and technician together: both are saved or neither is."""
    with data.get_connection() as connection:
        set_priority(connection, user, complaint_id, priority)
        assign_technician(connection, user, complaint_id, technician_id)


def next_statuses(status):
    """Return the statuses that may follow ``status``."""
    return TRANSITIONS.get(status, ())


def update_status(user, complaint_id, new_status, comment=""):
    """Change the status and record history in one transaction.

    Allowed for administrators and for the assigned technician. A technician
    must already be assigned.
    """
    if user["role"] not in ("admin", "technician"):
        raise NotAllowed()
    errors = validate_status(new_status, comment)
    if errors:
        raise RuleError(*errors)
    with data.get_connection() as connection:
        complaint = data.lock_complaint(connection, complaint_id)
        if complaint is None:
            raise NotFound()
        if user["role"] == "technician" and complaint["assigned_to"] != user["user_id"]:
            raise NotAllowed()
        if complaint["assigned_to"] is None:
            raise RuleError("Assign a technician before changing the status.")
        if new_status not in next_statuses(complaint["status"]):
            raise RuleError(f"A {complaint['status']} complaint cannot change to {new_status}.")
        data.save_status_change(connection, complaint_id, new_status, user["user_id"],
                                (comment or "").replace("\x00", "").replace("\r\n", "\n").strip())


def list_technicians(user):
    """Return the technicians an administrator can choose from."""
    if user["role"] != "admin":
        raise NotAllowed()
    return data.fetch_technicians()
