"""C9 Validation: rules for every value that comes from a user."""
import re

CATEGORIES = (
    "IT and Wi-Fi",
    "Classroom equipment",
    "Furniture",
    "Electrical and lighting",
    "Washroom facilities",
    "General maintenance",
    "Other",
)
DEGREES = (
    "Foundation",
    "Bachelor's degree",
    "Master's degree",
    "Integrated master's",
    "Doctorate",
    "Other",
)
MAX_PHOTO_BYTES = 250 * 1024
PHOTO_SIGNATURES = ((b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpeg"))
CONTACT_TOPICS = (
    "A complaint I submitted",
    "Account or login",
    "A fault on this website",
    "Something else",
)
STATUSES = ("Pending", "In Progress", "Resolved")
PRIORITIES = ("Low", "Medium", "High")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean(value):
    """Turn any input into a trimmed string without NUL characters."""
    return (value or "").replace("\x00", "").strip()


def validate_complaint(category, location, description, other_detail=""):
    """Return a list of error messages; an empty list means the input is valid.

    ``other_detail`` names the problem type and is required only for the Other category.
    """
    errors = []
    if category not in CATEGORIES:
        errors.append("Choose a valid category.")
    elif category == "Other" and not 3 <= len(_clean(other_detail)) <= 60:
        errors.append("Say what kind of problem this is, in 3 to 60 characters.")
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


def validate_contact(name, email, topic, message):
    """Check a message sent through the contact page."""
    errors = []
    if not 2 <= len(_clean(name)) <= 100:
        errors.append("Name must be 2 to 100 characters.")
    address = _clean(email)
    if len(address) > 254 or not EMAIL_PATTERN.match(address):
        errors.append("Enter a valid email address.")
    if topic not in CONTACT_TOPICS:
        errors.append("Choose a topic.")
    if not 1 <= len(_clean(message).replace("\r\n", "\n")) <= 1000:
        errors.append("Message must be 1 to 1000 characters.")
    return errors


def validate_profile(full_name, degree, programme, semester, student_number, phone):
    """Check the profile form. Every field except the name may be left empty."""
    errors = []
    if not 2 <= len(_clean(full_name)) <= 100:
        errors.append("Name must be 2 to 100 characters.")
    if degree and degree not in DEGREES:
        errors.append("Choose a degree from the list.")
    if programme and not 2 <= len(_clean(programme)) <= 80:
        errors.append("Programme must be 2 to 80 characters.")
    if semester and not (semester.isdigit() and 1 <= int(semester) <= 12):
        errors.append("Semester must be a number from 1 to 12.")
    if student_number and not re.fullmatch(r"[A-Za-z0-9-]{4,20}", student_number.strip()):
        errors.append("Student number must be 4 to 20 letters, numbers or hyphens.")
    if phone and not re.fullmatch(r"[0-9+() -]{7,20}", phone.strip()):
        errors.append("Phone number must be 7 to 20 digits, spaces, + ( ) or -.")
    return errors


def check_photo(content):
    """Return 'jpeg' or 'png' for an acceptable photo; raise ValueError with the reason otherwise."""
    if len(content) > MAX_PHOTO_BYTES:
        raise ValueError("The photo must be 250 KB or smaller.")
    for signature, kind in PHOTO_SIGNATURES:
        if content.startswith(signature):
            return kind
    raise ValueError("The photo must be a JPEG or PNG image.")
