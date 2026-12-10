from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from s2dm.deps.models.common import (
    DependencyName,
    DependencyVersion,
    RequiredString,
    create_absolute_path_validator,
    validate_required_string,
)
from s2dm.utils.pydantic_file import read_yaml_model

LocalDependencySource = Annotated[Path, create_absolute_path_validator("`source`")]
RemoteDependencySource = str
DependencySource = LocalDependencySource | RemoteDependencySource
DependencySelection = Path
GRAPHQL_FILE_EXTENSIONS = frozenset({".graphql", ".gql"})


def is_dependency_source_url(value: str) -> bool:
    """Check whether a value is a supported dependency source URL."""
    try:
        parsed = urlparse(value)
    except Exception:
        return False

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    if parsed.query or parsed.fragment:
        return False

    path_segments = [path_segment for path_segment in parsed.path.split("/") if path_segment]
    if len(path_segments) != 2:
        return False

    repository_name = path_segments[1]
    return not repository_name.endswith(".git")


def parse_dependency_source(value: object) -> object:
    """Route dependency source strings to the correct typed union member."""
    if not isinstance(value, str):
        return value
    validate_required_string(value)
    source_path = Path(value)
    if source_path.is_absolute():
        return source_path
    if is_dependency_source_url(value):
        return value
    raise ValueError("Dependency source must be an absolute path or a valid repository URL")


class DependencyEntry(BaseModel):
    """Single dependency entry from the dependency configuration file."""

    model_config = ConfigDict(extra="forbid")

    name: DependencyName
    version: DependencyVersion
    source: DependencySource
    artifact: RequiredString
    selection: DependencySelection | None = None

    @field_validator("source", mode="before")
    @classmethod
    def validate_source(cls, value: object) -> object:
        """Route dependency source strings to the correct typed union member."""
        return parse_dependency_source(value)

    @field_validator("selection")
    @classmethod
    def validate_selection(cls, value: Path | None, info: ValidationInfo) -> Path | None:
        """Require dependency selection files to be existing GraphQL files."""
        if value is None:
            return None
        config_directory = info.context.get("config_directory") if info.context else None
        selection_path = value if value.is_absolute() or config_directory is None else config_directory / value
        if value.suffix.lower() not in GRAPHQL_FILE_EXTENSIONS:
            raise ValueError("Dependency selection must be a .graphql or .gql file")
        if not selection_path.is_file():
            raise ValueError(f"Dependency selection file does not exist: {selection_path}")
        return selection_path.resolve()


class DependencyConfig(BaseModel):
    """Root structure of the dependencies file."""

    model_config = ConfigDict(extra="forbid")

    dependencies: list[DependencyEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unique_dependency_targets(self) -> "DependencyConfig":
        """Reject duplicate dependency name/version targets."""
        seen_dependency_targets: set[tuple[str, str]] = set()
        for dependency in self.dependencies:
            dependency_target = (dependency.name, dependency.version)
            if dependency_target in seen_dependency_targets:
                raise ValueError(f"Duplicate dependency target '{dependency.name}/{dependency.version}' is not allowed")
            seen_dependency_targets.add(dependency_target)
        return self

    @classmethod
    def load(cls, path: Path) -> "DependencyConfig":
        """Load dependency configuration from a YAML file."""
        config_directory = path.parent.resolve()
        return read_yaml_model(path, cls, context={"config_directory": config_directory})
