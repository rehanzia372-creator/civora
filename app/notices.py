"""C16 Notifications: messages about a user's own complaints, shown inside Civora."""
from app import data


def list_for(user):
    """Return this user's newest notifications."""
    return data.fetch_notifications(user["user_id"])


def unread_count(user):
    """Return how many notifications this user has not opened yet."""
    return data.count_unread(user["user_id"])


def mark_all_read(user):
    """Mark every notification of this user as read."""
    data.mark_all_read(user["user_id"])
