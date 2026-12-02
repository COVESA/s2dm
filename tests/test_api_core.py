"""Core API tests for health, capabilities, and error handling."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import requests
from fastapi.testclient import TestClient
from graphql import GraphQLError, GraphQLSyntaxError, Source
from rdflib.plugin import PluginException

from s2dm import __version__
from s2dm.api.errors import ResponseError, format_error_list
from s2dm.api.main import app
from s2dm.api.services.response_service import execute_and_respond


class TestCoreEndpoints:
    """Test health and metadata endpoints."""

    def test_health_check_returns_200_with_version(self, test_client: TestClient) -> None:
        """Health endpoint returns 200 with status and version."""
        response = test_client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == __version__

    def test_capabilities_returns_openapi_schema(self, test_client: TestClient) -> None:
        """Capabilities endpoint returns valid OpenAPI schema."""
        response = test_client.get("/api/v1/capabilities")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert data["info"]["title"] == "S2DM Export API"
        assert "paths" in data


class TestErrorHandling:
    """Test global error handling."""

    def test_missing_required_field_returns_400(self, test_client: TestClient) -> None:
        """Missing required fields return 400 with validation errors."""
        response = test_client.post(
            "/api/v1/export/avro/schema",
            json={},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "BadRequest"
        assert "validation_errors" in data["details"]

    def test_schema_validation_error_returns_422(self, test_client: TestClient) -> None:
        """Schema validation errors return 422."""
        response = test_client.post(
            "/api/v1/export/avro/schema",
            json={
                "schemas": [{"type": "content", "content": "type Query { test: NonExistentType }"}],
                "selection_query": {"type": "content", "content": "query { test }"},
                "namespace": "com.test",
            },
        )

        assert response.status_code == 422
        data = response.json()
        assert data["error"] in ["ValidationError", "GraphQLError"]

    def test_missing_selection_query_returns_400(self, test_client: TestClient) -> None:
        """Returns 400 when selection_query is required but missing."""
        response = test_client.post(
            "/api/v1/export/avro/schema",
            json={
                "schemas": [{"type": "content", "content": "type Query { test: String }"}],
                "namespace": "com.test",
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "BadRequest"

    def test_cors_allows_localhost(self, test_client: TestClient) -> None:
        """CORS middleware allows localhost requests."""
        response = test_client.get(
            "/api/v1/health",
            headers={"Origin": "http://localhost:3000"},
        )

        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers


class TestResponseServiceErrorTranslation:
    """Test shared translation of domain/library errors."""

    def test_format_error_list_preserves_multiline_output(self) -> None:
        """Validation errors are formatted as multiline messages."""
        message = format_error_list("Schema validation failed", ["  - first", "  - second"])

        assert message == "Schema validation failed:\n  - first\n  - second"

    def test_execute_and_respond_translates_plugin_exception(self) -> None:
        """Exporter/library exceptions are normalized into ResponseError."""

        def executor() -> list[str]:
            raise PluginException("unsupported format")

        try:
            execute_and_respond(executor=executor, result_format="ttl")
            raise AssertionError("Expected ResponseError to be raised")
        except ResponseError as exc:
            assert str(exc) == "unsupported format"


class TestExceptionHandlers:
    """Test specific exception handlers in API app."""

    @staticmethod
    def _valid_avro_request() -> dict[str, object]:
        return {
            "schemas": [{"type": "content", "content": "type Query { test: String }"}],
            "selection_query": {"type": "content", "content": "query Selection { test }"},
            "namespace": "com.test",
        }

    def test_file_not_found_error_returns_400(self, test_client: TestClient) -> None:
        """FileNotFoundError is mapped to 400."""
        with patch("s2dm.api.routes.avro.load_validated_schema", side_effect=FileNotFoundError("missing")):
            response = test_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "FileNotFound"

    def test_runtime_error_returns_500(self) -> None:
        """RuntimeError is mapped to 500."""
        with (
            patch("s2dm.api.routes.avro.load_validated_schema", side_effect=RuntimeError("server failure")),
            TestClient(app, raise_server_exceptions=False) as non_raising_client,
        ):
            response = non_raising_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 500
        data = response.json()
        assert data["error"] == "ServerError"

    def test_schema_url_access_failure_returns_422(self, test_client: TestClient) -> None:
        """A schema URL that the server rejects is mapped to 422 DownloadSourceError."""
        failed_response = MagicMock()
        failed_response.raise_for_status = MagicMock(
            side_effect=requests.HTTPError(response=MagicMock(status_code=404))
        )
        request_payload = {
            **self._valid_avro_request(),
            "schemas": [{"type": "url", "url": "https://example.com/schema.graphql"}],
        }

        with patch("s2dm.utils.download.requests.get", return_value=failed_response):
            response = test_client.post("/api/v1/export/avro/schema", json=request_payload)

        assert response.status_code == 422
        assert response.json()["error"] == "DownloadSourceError"

    def test_schema_url_network_failure_returns_502(self, test_client: TestClient) -> None:
        """A schema URL download that fails in the network is mapped to 502 DownloadUpstreamError."""
        request_payload = {
            **self._valid_avro_request(),
            "schemas": [{"type": "url", "url": "https://example.com/schema.graphql"}],
        }

        with patch("s2dm.utils.download.requests.get", side_effect=requests.ConnectionError("unreachable")):
            response = test_client.post("/api/v1/export/avro/schema", json=request_payload)

        assert response.status_code == 502
        assert response.json()["error"] == "DownloadUpstreamError"

    def test_type_error_returns_422(self, test_client: TestClient) -> None:
        """TypeError is mapped to 422 ValidationError."""
        annotated_schema = SimpleNamespace(schema=object())
        with (
            patch("s2dm.api.routes.avro.load_validated_schema", return_value=(annotated_schema, object())),
            patch("s2dm.api.services.schema_service.check_correct_schema", return_value=[]),
            patch("s2dm.api.routes.avro.translate_to_avro_schema", side_effect=TypeError("bad type")),
        ):
            response = test_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 422
        data = response.json()
        assert data["error"] == "ValidationError"
        assert data["message"] == "bad type"

    def test_graphql_syntax_error_returns_422(self, test_client: TestClient) -> None:
        """GraphQLSyntaxError is mapped to 422."""
        syntax_error = GraphQLSyntaxError(Source("query Selection {"), 18, "Syntax Error")
        with patch("s2dm.api.routes.avro.load_validated_schema", side_effect=syntax_error):
            response = test_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 422
        data = response.json()
        assert data["error"] == "ValidationError"
        assert "Syntax Error" in data["message"]

    def test_graphql_error_returns_422(self, test_client: TestClient) -> None:
        """GraphQLError is mapped to 422."""
        with patch("s2dm.api.routes.avro.load_validated_schema", side_effect=GraphQLError("validation failed")):
            response = test_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 422
        data = response.json()
        assert data["error"] == "ValidationError"
        assert "validation failed" in data["message"]

    def test_unhandled_exception_returns_500(self) -> None:
        """Unexpected exceptions are mapped to 500."""
        with (
            patch("s2dm.api.routes.avro.load_validated_schema", side_effect=Exception("unexpected")),
            TestClient(app, raise_server_exceptions=False) as non_raising_client,
        ):
            response = non_raising_client.post("/api/v1/export/avro/schema", json=self._valid_avro_request())

        assert response.status_code == 500
        data = response.json()
        assert data["error"] == "ServerError"

    def test_unhandled_exception_reply_carries_cors_headers(self) -> None:
        """The 500 reply carries the CORS headers for an allowed origin."""
        origin = "http://localhost:5173"
        with (
            patch("s2dm.api.routes.avro.load_validated_schema", side_effect=Exception("unexpected")),
            TestClient(app, raise_server_exceptions=False) as non_raising_client,
        ):
            response = non_raising_client.post(
                "/api/v1/export/avro/schema",
                json=self._valid_avro_request(),
                headers={"Origin": origin},
            )

        assert response.status_code == 500
        assert response.headers["access-control-allow-origin"] == origin
