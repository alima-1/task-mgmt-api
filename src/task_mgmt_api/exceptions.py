class DuplicateTaskError(Exception):
    """Raised when a task with the same name and due date already exists."""

    pass


class InvalidDueDateError(Exception):
    """Raised when the due date is in the past."""

    pass
