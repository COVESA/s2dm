"""Models for schema validate endpoint."""

from pydantic import Field

from s2dm.api.models.base import ApiResponse, SchemasRequest


class ValidateSchemaRequest(SchemasRequest):
    """Request model for composing and validating schemas."""

    merge_shared_definitions: bool = Field(
        default=False,
        description="Whether to merge compatible shared definitions by selecting the most complete declaration",
    )


class ValidateSchemaResponse(ApiResponse):
    """Response model for composing and validating schemas."""

    schema_id: str = Field(
        description="Id of the stored composed schema; send it as a `schema_id` schema input to reuse it"
    )
