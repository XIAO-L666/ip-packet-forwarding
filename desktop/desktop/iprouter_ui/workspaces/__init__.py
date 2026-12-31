"""Offline, clearly-labelled UI samples for the A05–A08 workspaces.

These modules exercise the desktop interaction design.  They do not import an
engine, run protocol algorithms, or persist results as if they were backend
outputs.  Real sessions, events and grading arrive through the D05/D06/D07
contracts.
"""

from .exercise import ExercisePage
from .protocol import ProtocolPage
from .timeline import TimelinePage

__all__ = ["ExercisePage", "ProtocolPage", "TimelinePage"]
