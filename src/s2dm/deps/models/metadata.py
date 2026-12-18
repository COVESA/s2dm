from pathlib import Path

from pydantic import BaseModel, ConfigDict, field_validator

from s2dm.deps.models.common import DependencyName, DependencyVersion, RequiredString
from s2dm.utils.pydantic_file import read_yaml_model


class DependencyMetadata(BaseModel):
    """Metadata bundled with a dependency."""

    model_config = ConfigDict(extra="forbid")

    name: DependencyName
    id: RequiredString
    version: DependencyVersion
    preferred_prefix: str | None = None

    @property
    def label(self) -> str:
        """Human-readable ``name@version`` identity used in conflict messages and assertions."""
        return f"{self.name}@{self.version}"

    @field_validator("preferred_prefix")
    @classmethod
    def validate_preferred_prefix(cls, value: str | None) -> str | None:
        """Reject empty optional prefixes when the key is explicitly provided."""
        if value is None:
            return None
        if not value:
            raise ValueError("preferred_prefix cannot be empty")
        if value != value.strip():
            raise ValueError("preferred_prefix must not contain leading or trailing whitespace")
        return value

    @classmethod
    def load(cls, path: Path) -> "DependencyMetadata":
        """Load dependency metadata from the metadata file."""
        return read_yaml_model(path, cls)
