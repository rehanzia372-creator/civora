"""C14 Support service: the contact page and the administrator's message list."""
from app import data
from app.errors import NotAllowed, NotFound, RuleError
from app.validation import CONTACT_TOPICS, validate_contact

MAX_PER_HOUR = 5
STATUS_FILTERS = ("Open", "Closed")


def send_message(user, name, email, topic, message):
    """Validate and store a contact message; return its number.

    Visitors and signed-in users may write. The sender is linked when signed in.
    At most five messages per email address are accepted in one hour.

    :raises RuleError: if a field is invalid or the hourly limit is reached.
    """
    errors = validate_contact(name, email, topic, message)
    if errors:
        raise RuleError(*errors)
    email = email.strip().lower()
    if data.count_recent_messages(email) >= MAX_PER_HOUR:
        raise RuleError("You have sent several messages recently. Please wait before sending another.")
    return data.insert_contact_message(
        user["user_id"] if user else None, name.replace("\x00", "").strip(), email, topic,
        message.replace("\x00", "").replace("\r\n", "\n").strip(),
    )


def list_messages(user, status=""):
    """Return contact messages for an administrator, optionally by status."""
    if user["role"] != "admin":
        raise NotAllowed()
    if status and status not in STATUS_FILTERS:
        raise RuleError("Unknown status filter.")
    return data.fetch_contact_messages(status or None)


def set_status(user, message_id, status):
    """Let an administrator open or close one message."""
    if user["role"] != "admin":
        raise NotAllowed()
    if status not in STATUS_FILTERS:
        raise RuleError("Unknown status.")
    if not data.set_message_status(message_id, status):
        raise NotFound()


def topics():
    """Return the topics offered on the contact form."""
    return CONTACT_TOPICS
