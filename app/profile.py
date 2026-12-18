"""C15 Profile service: personal details, photo and how complete the profile is."""
from app import data
from app.errors import RuleError
from app.validation import DEGREES, check_photo, validate_profile

# Marks out of 100 for each item. Students add study details; staff do not have those.
STUDENT_MARKS = (("Name", 10), ("Degree", 15), ("Programme", 20), ("Semester", 15),
                 ("Student number", 15), ("Phone number", 10), ("Photo", 15))
STAFF_MARKS = (("Name", 40), ("Phone number", 30), ("Photo", 30))


def get_profile(user):
    """Return the saved profile with its completion score and the items still missing."""
    saved = data.fetch_profile(user["user_id"])
    present = {"Name": bool(user["full_name"]), "Degree": bool(saved["degree"]),
               "Programme": bool(saved["programme"]), "Semester": bool(saved["semester"]),
               "Student number": bool(saved["student_number"]),
               "Phone number": bool(saved["phone"]), "Photo": saved["has_photo"]}
    marks = STUDENT_MARKS if user["role"] == "student" else STAFF_MARKS
    score = sum(points for label, points in marks if present[label])
    missing = [label for label, _ in marks if not present[label]]
    return {**saved, "score": score, "missing": missing}


def update_profile(user, form, photo=None):
    """Validate and save the profile form; ``photo`` is the uploaded file content or None.

    Staff keep only a name, phone number and photo; study details are ignored for them.
    """
    clean = {name: (form.get(name, "") or "").replace("\x00", "").strip()
             for name in ("full_name", "degree", "programme", "semester", "student_number", "phone")}
    errors = validate_profile(**clean)
    kind = None
    if photo:
        try:
            kind = check_photo(photo)
        except ValueError as problem:
            errors.append(str(problem))
    if errors:
        raise RuleError(*errors)
    student = user["role"] == "student"
    fields = {"degree": clean["degree"] or None if student else None,
              "programme": clean["programme"] or None if student else None,
              "semester": int(clean["semester"]) if student and clean["semester"] else None,
              "student_number": clean["student_number"] or None if student else None,
              "phone": clean["phone"] or None}
    data.save_profile(user["user_id"], clean["full_name"], fields, photo=photo or None,
                      photo_type=kind, remove_photo=bool(form.get("remove_photo")))


def get_photo(user):
    """Return (bytes, type) for the signed-in user's own photo, or None."""
    return data.fetch_photo(user["user_id"])


def degrees():
    """Return the degrees offered on the profile form."""
    return DEGREES
