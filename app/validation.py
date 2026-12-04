"""C9 Validation: rules for every value that comes from a user."""
import re

CATEGORIES = (
    "IT and Wi-Fi",
    "Classroom equipment",
    "Furniture",
    "Electrical and lighting",
    "Washroom facilities",
    "General maintenance",
)
STATUSES = ("Pending", "In Progress", "Resolved")
PRIORITIES = ("Low", "Medium", "High")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean(value):
    """Turn any input into a trimmed string without NUL characters."""
    return (value or "").replace("\x00", "").strip()


def validate_complaint(category, location, description):
    """Return a list of error messages; an empty list means the input is valid."""
    errors = []
    if category not in CATEGORIES:
        errors.append("Choose a valid category.")
    if not 1 <= len(_clean(location)) <= 120:
        errors.append("Location must be 1 to 120 characters.")
    if not 1 <= len(_clean(description).replace("\r\n", "\n")) <= 1000:
        errors.append("Description must be 1 to 1000 characters.")
    return errors


def validate_status(status, comment=""):
    """Check a status value and the optional staff comment (up to 500 characters)."""
    errors = []
    if status not in STATUSES:
        errors.append("Choose a valid status.")
    if len(_clean(comment).replace("\r\n", "\n")) > 500:
        errors.append("Comment must be 500 characters or fewer.")
    return errors


def validate_priority(priority):
    """Check that the priority is Low, Medium or High."""
    return [] if priority in PRIORITIES else ["Choose Low, Medium or High priority."]


def validate_registration(full_name, email, password, confirm):
    """Check the details of a new student account."""
    errors = []
    if not 2 <= len(_clean(full_name)) <= 100:
        errors.append("Full name must be 2 to 100 characters.")
    address = _clean(email)
    if len(address) > 254 or not EMAIL_PATTERN.match(address):
        errors.append("Enter a valid email address.")
    password = password or ""
    if (len(password) < 8 or len(password.encode()) > 72
            or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password)):
        errors.append("Password needs 8 to 72 characters with at least one letter and one number.")
    if password != confirm:
        errors.append("The two passwords do not match.")
    return errors
