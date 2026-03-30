"""Shared types and enums."""

from enum import Enum


class Mode(str, Enum):
    """Generation mode for the mold."""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    BOTH = "both"
