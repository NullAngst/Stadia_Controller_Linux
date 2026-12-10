"""The one error type core steps raise. Its message is already translated and shown as-is."""


class StepError(Exception):
    """A step failed. str(error) is a full sentence for the user."""
