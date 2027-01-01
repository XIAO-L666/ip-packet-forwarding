"""JSON-backed topology editing components (A02/A03)."""

from .model import (
    DEVICE_SPECS,
    SCHEMA_VERSION,
    Device,
    Interface,
    Link,
    Project,
    ProjectError,
    ProjectFileError,
    RouteEntry,
    ValidationIssue,
    load_project_file,
    sample_project,
    save_project_file,
    validate_project,
)

__all__ = [
    "DEVICE_SPECS",
    "SCHEMA_VERSION",
    "Device",
    "Interface",
    "Link",
    "Project",
    "ProjectError",
    "ProjectFileError",
    "RouteEntry",
    "ValidationIssue",
    "load_project_file",
    "sample_project",
    "save_project_file",
    "validate_project",
]
