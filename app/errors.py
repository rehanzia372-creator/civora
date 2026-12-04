"""Errors raised by the application services."""


class RuleError(Exception):
    """A request broke a business rule; ``messages`` can be shown to the user."""

    def __init__(self, *messages):
        """Keep each message so the page can list them."""
        super().__init__(" ".join(messages))
        self.messages = list(messages)


class NotAllowed(Exception):
    """The user may not see or change this record."""


class NotFound(Exception):
    """The record does not exist."""
