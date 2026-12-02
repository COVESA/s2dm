from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel

PydanticModel = TypeVar("PydanticModel", bound=BaseModel)


def read_json_model(path: Path, model_type: type[PydanticModel]) -> PydanticModel:
    """Read a JSON file and validate its contents into a pydantic model.

    Args:
        path: The JSON file.
        model_type: The pydantic model describing the file's contents.

    Returns:
        The validated contents.

    Raises:
        OSError: When the file cannot be read.
        ValidationError: When the file is not valid JSON or does not match ``model_type``.
    """
    text = path.read_text()
    return model_type.model_validate_json(text)


def read_yaml_model(
    path: Path,
    model_type: type[PydanticModel],
    context: dict[str, Any] | None = None,
) -> PydanticModel:
    """Read a YAML file and validate its contents into a pydantic model.

    Args:
        path: The YAML file.
        model_type: The pydantic model describing the file's contents.
        context: The validation context passed to the model's validators.

    Returns:
        The validated contents.

    Raises:
        OSError: When the file cannot be read.
        ValueError: When the file is not valid YAML or does not match ``model_type``.
    """
    text = path.read_text(encoding="utf-8")
    try:
        content = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{path} is not valid YAML: {error}") from error
    return model_type.model_validate(content, context=context)
