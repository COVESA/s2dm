"""S2DM Export REST API application."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from graphql import GraphQLError, GraphQLSyntaxError

from s2dm import __version__, log
from s2dm.api.errors import ResourceNotFoundError, ResponseError
from s2dm.api.models.base import ErrorResponse
from s2dm.api.routes import (
    avro,
    deps,
    embeddings,
    filter,
    insights,
    instance_tags,
    jsonschema,
    linkml,
    protobuf,
    query_validate,
    shacl,
    validate,
    vspec,
)
from s2dm.deps.resolve.errors import (
    DependencyArtifactError,
    DependencyConfigError,
    DependencySourceError,
    DependencyUpstreamError,
)
from s2dm.utils.download import DownloadSourceError, DownloadUpstreamError

app = FastAPI(
    title="S2DM Export API",
    description="REST API for exporting GraphQL schemas to various formats and validating schemas and queries.",
    version=__version__,
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/capabilities",
)


@app.middleware("http")
async def unexpected_error_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Handle unexpected errors.

    The middleware is registered before the CORS middleware. The CORS middleware wraps it.
    The 500 reply therefore carries the CORS headers.

    Args:
        request: The incoming request.
        call_next: The next handler in the stack.

    Returns:
        The reply of the next handler, or a 500 reply when that handler raises.
    """
    try:
        return await call_next(request)
    except Exception as exc:
        error_response = ErrorResponse(error="ServerError", message="An internal server error occurred", details=None)
        log.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(status_code=500, content=error_response.model_dump())


# FIXME: In production, CORS should be configured more restrictively to allow only trusted origins.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ResponseError)
def response_error_handler(_request: Request, exc: ResponseError) -> JSONResponse:
    """Handle validation-like errors that are safe to expose to clients."""
    error_response = ErrorResponse(error="ValidationError", message=str(exc), details=None)
    log.warning(f"User-facing validation error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(RequestValidationError)
def request_validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle Pydantic request validation errors."""
    errors = exc.errors()
    validation_errors = [{"loc": err["loc"], "msg": err["msg"], "type": err["type"]} for err in errors]
    error_response = ErrorResponse(
        error="BadRequest",
        message="Request contains missing fields or incorrect types",
        details={"validation_errors": validation_errors},
    )
    log.warning(f"Request validation error: {exc}")
    return JSONResponse(status_code=400, content=error_response.model_dump())


@app.exception_handler(ResourceNotFoundError)
def resource_not_found_handler(_request: Request, exc: ResourceNotFoundError) -> JSONResponse:
    """Handle API-managed resources that are missing."""
    error_response = ErrorResponse(error="NotFound", message=str(exc), details=None)
    log.warning(f"API resource not found: {exc}")
    return JSONResponse(status_code=404, content=error_response.model_dump())


@app.exception_handler(FileNotFoundError)
def file_not_found_handler(request: Request, exc: FileNotFoundError) -> JSONResponse:
    """Handle file not found errors."""
    error_response = ErrorResponse(error="FileNotFound", message="Requested file not found", details=None)
    log.warning(f"File not found: {exc}")
    return JSONResponse(status_code=400, content=error_response.model_dump())


@app.exception_handler(RuntimeError)
def runtime_error_handler(request: Request, exc: RuntimeError) -> JSONResponse:
    """Handle runtime errors (e.g., URL download failures)."""
    error_response = ErrorResponse(error="RuntimeError", message="A runtime error occurred", details=None)
    log.warning(f"Runtime error: {exc}")
    return JSONResponse(status_code=400, content=error_response.model_dump())


@app.exception_handler(ValueError)
def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle validation errors."""
    error_response = ErrorResponse(error="ValidationError", message="Invalid input provided", details=None)
    log.warning(f"Validation error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(TypeError)
def type_error_handler(request: Request, exc: TypeError) -> JSONResponse:
    """Handle type errors (e.g., GraphQL directive errors)."""
    error_response = ErrorResponse(error="ValidationError", message="Invalid type provided", details=None)
    log.warning(f"Type error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(GraphQLSyntaxError)
def graphql_syntax_error_handler(request: Request, exc: GraphQLSyntaxError) -> JSONResponse:
    """Handle GraphQL syntax errors."""
    error_response = ErrorResponse(error="GraphQLSyntaxError", message=exc.message, details=None)
    log.warning(f"GraphQL syntax error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(GraphQLError)
def graphql_error_handler(request: Request, exc: GraphQLError) -> JSONResponse:
    """Handle GraphQL errors."""
    error_response = ErrorResponse(error="GraphQLError", message=exc.message, details=None)
    log.warning(f"GraphQL error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(DependencyConfigError)
def dependency_config_error_handler(_request: Request, exc: DependencyConfigError) -> JSONResponse:
    """Handle invalid dependency configuration errors."""
    error_response = ErrorResponse(error="ValidationError", message=str(exc), details=None)
    log.warning(f"Dependency config error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(DependencySourceError)
def dependency_source_error_handler(_request: Request, exc: DependencySourceError) -> JSONResponse:
    """Handle user-fixable dependency source errors."""
    error_response = ErrorResponse(error="DependencySourceError", message=str(exc), details=None)
    log.warning(f"Dependency source error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(DependencyArtifactError)
def dependency_artifact_error_handler(_request: Request, exc: DependencyArtifactError) -> JSONResponse:
    """Handle dependency artifacts that do not hold the expected files."""
    error_message = str(exc)
    error_response = ErrorResponse(error="DependencyArtifactError", message=error_message, details=None)
    log.warning(f"Dependency artifact error: {exc}")
    error_content = error_response.model_dump()
    return JSONResponse(status_code=422, content=error_content)


@app.exception_handler(DependencyUpstreamError)
def dependency_upstream_error_handler(_request: Request, exc: DependencyUpstreamError) -> JSONResponse:
    """Handle upstream dependency provider errors."""
    error_response = ErrorResponse(error="DependencyUpstreamError", message=str(exc), details=None)
    log.warning(f"Dependency upstream error: {exc}")
    return JSONResponse(status_code=502, content=error_response.model_dump())


@app.exception_handler(DownloadSourceError)
def download_source_error_handler(_request: Request, exc: DownloadSourceError) -> JSONResponse:
    """Handle user-fixable download errors."""
    error_response = ErrorResponse(error="DownloadSourceError", message=str(exc), details=None)
    log.warning(f"Download source error: {exc}")
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(DownloadUpstreamError)
def download_upstream_error_handler(_request: Request, exc: DownloadUpstreamError) -> JSONResponse:
    """Handle download errors caused by the server or the network."""
    error_response = ErrorResponse(error="DownloadUpstreamError", message=str(exc), details=None)
    log.warning(f"Download upstream error: {exc}")
    return JSONResponse(status_code=502, content=error_response.model_dump())


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "version": __version__}


app.include_router(shacl.router, prefix="/api/v1/export", tags=["export"])
app.include_router(vspec.router, prefix="/api/v1/export", tags=["export"])
app.include_router(jsonschema.router, prefix="/api/v1/export", tags=["export"])
app.include_router(linkml.router, prefix="/api/v1/export", tags=["export"])
app.include_router(avro.router, prefix="/api/v1/export", tags=["export"])
app.include_router(protobuf.router, prefix="/api/v1/export", tags=["export"])
app.include_router(deps.router, prefix="/api/v1/deps", tags=["deps"])
app.include_router(insights.router, prefix="/api/v1/insights", tags=["insights"])
app.include_router(embeddings.router, prefix="/api/v1/embeddings", tags=["embeddings"])
app.include_router(filter.router, prefix="/api/v1/schema", tags=["schema"])
app.include_router(validate.router, prefix="/api/v1/schema", tags=["schema"])
app.include_router(instance_tags.router, prefix="/api/v1/schema", tags=["schema"])
app.include_router(query_validate.router, prefix="/api/v1/query", tags=["query"])
