from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import requests
from fastapi.testclient import TestClient
from pytest import MonkeyPatch

import s2dm.api.routes.deps as deps_route
from s2dm.deps import DEPENDENCY_LOCK_FILENAME
from s2dm.deps.helpers import get_dependency_identity_path
from s2dm.deps.resolve.common import METADATA_FILENAME, VENDOR_DIRECTORY
from tests.deps.helpers import create_archive

DependenciesConfigPayloadFactory = Callable[..., dict[str, object]]
DependencySourceFactory = Callable[..., Path]
ResolvePayloadFactory = Callable[..., dict[str, bool]]


class TestDepsResolveRoute:
    """Test /api/v1/deps/resolve route behavior."""

    def test_resolve_dependencies_missing_config_returns_404(
        self,
        test_client: TestClient,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "NotFound"

    def test_resolve_dependencies_success_without_warnings_returns_204(
        self,
        test_client: TestClient,
        dependency_source_factory: DependencySourceFactory,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        source_directory = dependency_source_factory(
            "source",
            name="DemoDependency",
            version="1.0.0",
            schema="type Query { ping: String }\n",
            metadata_id="urn:test:demo",
            preferred_prefix="demo",
        )
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [source_directory.resolve()],
                names=["DemoDependency"],
                versions=["1.0.0"],
            ),
        )

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 204
        assert response.content == b""

    def test_resolve_dependencies_success_with_warnings_returns_200(
        self,
        test_client: TestClient,
        dependency_source_factory: DependencySourceFactory,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        body_source_directory = dependency_source_factory(
            "body-source",
            name="BodyDependency",
            version="1.0.0",
            schema="type Query { body: String }\n",
            metadata_id="urn:test:body",
            preferred_prefix="demo",
        )
        powertrain_source_directory = dependency_source_factory(
            "powertrain-source",
            name="PowertrainDependency",
            version="1.0.0",
            schema="type Query { powertrain: String }\n",
            metadata_id="urn:test:powertrain",
            preferred_prefix="demo",
        )
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [body_source_directory.resolve(), powertrain_source_directory.resolve()],
                names=["BodyDependency", "PowertrainDependency"],
                versions=["1.0.0", "1.0.0"],
            ),
        )

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 200
        data = response.json()
        assert len(data["warnings"]) == 2
        assert all("resolves prefix 'demo'" in warning for warning in data["warnings"])

    def test_resolve_dependencies_invalid_dependency_returns_422(
        self,
        test_client: TestClient,
        tmp_path: Path,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        missing_source_directory = tmp_path / "missing-source"
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [missing_source_directory.resolve()],
                names=["MissingDependency"],
                versions=["1.0.0"],
            ),
        )

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        data = response.json()
        assert data["error"] == "DependencySourceError"
        assert "Dependency source directory does not exist" in data["message"]

    @pytest.mark.parametrize(
        "metadata_text",
        ["name: DemoDependency\nid: urn:test:demo\n", "name: [DemoDependency\n", "- DemoDependency\n"],
        ids=["missing-version", "invalid-yaml", "list-root"],
    )
    def test_resolve_dependencies_invalid_source_metadata_returns_source_error(
        self,
        test_client: TestClient,
        dependency_source_factory: DependencySourceFactory,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
        metadata_text: str,
    ) -> None:
        source_directory = dependency_source_factory(
            "source",
            name="DemoDependency",
            version="1.0.0",
            schema="type Query { ping: String }\n",
            metadata_id="urn:test:demo",
        )
        source_metadata_path = source_directory / METADATA_FILENAME
        source_metadata_path.write_text(metadata_text, encoding="utf-8")
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [source_directory.resolve()],
                names=["DemoDependency"],
                versions=["1.0.0"],
            ),
        )

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        assert response.json()["error"] == "DependencySourceError"

    def test_resolve_dependencies_invalid_cached_metadata_returns_source_error(
        self,
        test_client: TestClient,
        api_workspace: Path,
        dependency_source_factory: DependencySourceFactory,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        source_directory = dependency_source_factory(
            "source",
            name="DemoDependency",
            version="1.0.0",
            schema="type Query { ping: String }\n",
            metadata_id="urn:test:demo",
        )
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [source_directory.resolve()],
                names=["DemoDependency"],
                versions=["1.0.0"],
            ),
        )
        test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())
        cached_metadata_path = api_workspace / VENDOR_DIRECTORY / "DemoDependency" / "1.0.0" / METADATA_FILENAME
        cached_metadata_path.write_text("name: DemoDependency\nid: urn:test:demo\n", encoding="utf-8")

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        assert response.json()["error"] == "DependencySourceError"

    def test_resolve_dependencies_invalid_lock_file_returns_validation_error(
        self,
        test_client: TestClient,
        api_workspace: Path,
        dependency_source_factory: DependencySourceFactory,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        source_directory = dependency_source_factory(
            "source",
            name="DemoDependency",
            version="1.0.0",
            schema="type Query { ping: String }\n",
            metadata_id="urn:test:demo",
        )
        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                [source_directory.resolve()],
                names=["DemoDependency"],
                versions=["1.0.0"],
            ),
        )
        test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())
        lock_path = api_workspace / DEPENDENCY_LOCK_FILENAME
        lock_path.write_text("dependencies: invalid\n", encoding="utf-8")

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        assert response.json()["error"] == "ValidationError"

    def test_resolve_dependencies_invalid_identities_file_returns_validation_error(
        self,
        test_client: TestClient,
        api_workspace: Path,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        identity_path = get_dependency_identity_path(api_workspace)
        identity_path.parent.mkdir(parents=True, exist_ok=True)
        identity_path.write_text("identities: invalid\n", encoding="utf-8")

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        assert response.json()["error"] == "ValidationError"

    def test_resolve_dependencies_archive_without_metadata_returns_artifact_error(
        self,
        test_client: TestClient,
        tmp_path: Path,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        source_directory = tmp_path / "source"
        source_directory.mkdir()
        archive_path = source_directory / "bundle.tar.gz"
        create_archive(archive_path, include_metadata=False)
        dependency_payload = {
            "name": "B",
            "version": "5.1.0",
            "source": str(source_directory.resolve()),
            "artifact": archive_path.name,
        }
        test_client.post("/api/v1/deps/config", json={"dependencies": [dependency_payload]})

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 422
        data = response.json()
        assert data["error"] == "DependencyArtifactError"

    def test_resolve_dependencies_upstream_failure_returns_502(
        self,
        test_client: TestClient,
        monkeypatch: MonkeyPatch,
        dependencies_config_payload_factory: DependenciesConfigPayloadFactory,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        def fail_download(*args: Any, **kwargs: Any) -> None:
            raise requests.ConnectionError("upstream unavailable")

        test_client.post(
            "/api/v1/deps/config",
            json=dependencies_config_payload_factory(
                ["https://github.com/example/repository"],
                names=["RemoteDependency"],
                versions=["1.0.0"],
            ),
        )
        monkeypatch.setattr("s2dm.utils.download.requests.get", fail_download)

        response = test_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 502
        data = response.json()
        assert data["error"] == "DependencyUpstreamError"
        assert "Failed to download dependency asset 'metadata.yaml'" in data["message"]

    def test_resolve_dependencies_unexpected_failure_returns_500(
        self,
        crash_client: TestClient,
        monkeypatch: MonkeyPatch,
        resolve_payload_factory: ResolvePayloadFactory,
    ) -> None:
        def fail_unexpectedly(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("boom")

        monkeypatch.setattr(deps_route, "resolve_api_dependencies", fail_unexpectedly)

        response = crash_client.post("/api/v1/deps/resolve", json=resolve_payload_factory())

        assert response.status_code == 500
        data = response.json()
        assert data["error"] == "ServerError"
