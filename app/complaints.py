"""C6 Complaint service: create, list, search and view complaints."""
from app import data
from app.errors import NotAllowed, NotFound, RuleError
from app.validation import CATEGORIES, PRIORITIES, STATUSES, validate_complaint


def create_complaint(user, category, location, description, other_detail=""):
    """Validate and store a new complaint for a student; return its number."""
    if user["role"] != "student":
        raise NotAllowed()
    errors = validate_complaint(category, location, description, other_detail)
    if errors:
        raise RuleError(*errors)
    return data.insert_complaint(
        user["user_id"], category, location.replace("\x00", "").strip(),
        description.replace("\x00", "").replace("\r\n", "\n").strip(),
        other_detail.replace("\x00", "").strip() if category == "Other" else None,
    )


def list_student_complaints(user):
    """Return only the complaints submitted by this student."""
    return data.fetch_complaints(student_id=user["user_id"])


def list_assigned_complaints(user):
    """Return only the complaints assigned to this technician."""
    return data.fetch_complaints(assigned_to=user["user_id"])


def search_complaints(user, keyword="", category="", status="", priority=""):
    """Search all complaints (administrators only).

    Empty filters are ignored; a value outside the allowed list is rejected.
    """
    if user["role"] != "admin":
        raise NotAllowed()
    for value, allowed, label in ((category, CATEGORIES, "category"),
                                  (status, STATUSES, "status"),
                                  (priority, PRIORITIES, "priority")):
        if value and value not in allowed:
            raise RuleError(f"Unknown {label} filter.")
    keyword = (keyword or "").replace("\x00", "").strip()
    if len(keyword) > 100:
        raise RuleError("Keyword must be 100 characters or fewer.")
    return data.fetch_complaints(keyword=keyword or None, category=category or None,
                                 status=status or None, priority=priority or None)


def get_complaint(user, complaint_id):
    """Return a complaint with its history if this user may see it.

    Students see their own, technicians see assigned ones, administrators see all.
    """
    rows = data.fetch_complaints(complaint_id=complaint_id)
    if not rows:
        raise NotFound()
    complaint = rows[0]
    allowed = (user["role"] == "admin"
               or (user["role"] == "student" and complaint["student_id"] == user["user_id"])
               or (user["role"] == "technician" and complaint["assigned_to"] == user["user_id"]))
    if not allowed:
        raise NotAllowed()
    return complaint, data.fetch_history(complaint_id)
