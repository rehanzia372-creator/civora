"""Application tier: validation rules for complaint input."""

CATEGORIES = (
    "IT and Wi-Fi",
    "Classroom equipment",
    "Furniture",
    "Electrical and lighting",
    "Washroom facilities",
    "General maintenance",
)


def validate_complaint(category, location, description):
    """Return a list of error messages; an empty list means the input is valid."""
    errors = []
    if category not in CATEGORIES:
        errors.append("Choose a valid category.")
    if not 1 <= len(location.strip()) <= 120:
        errors.append("Location must be 1 to 120 characters.")
    if not 1 <= len(description.strip()) <= 1000:
        errors.append("Description must be 1 to 1000 characters.")
    return errors
