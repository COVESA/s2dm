import type { ConceptsResponse } from "@insights-ui/types/concepts";
import type { CoverageResponse } from "@insights-ui/types/coverage";
import type { QualityResponse } from "@insights-ui/types/quality";
import type { RelationshipsResponse } from "@insights-ui/types/relationships";
import { ApiError, apiClient, GENERIC_ERROR_MESSAGE } from "@/api/client";
import type {
	DependenciesIdentities,
	DependenciesStatusResponse,
	EmbeddingsBuildResponse,
	EmbeddingsRequest,
	EmbeddingsSearchHit,
	EmbeddingsSearchRequest,
	ExportResponse,
	FilterSchemaRequest,
	GetDependenciesConfigResponse,
	InstanceTagsResponse,
	LoadReleaseRequest,
	LoadReleaseResponse,
	QueryInput,
	ReleasePage,
	SaveDependenciesConfigRequest,
	SchemaInput,
	SchemasRequest,
	ValidateSchemaRequest,
	ValidateSchemaResponse,
} from "@/api/types";
import { NO_TIMEOUT } from "@/config/api";

type DependenciesWarningsResponse = {
	warnings: string[];
};

export class ApiValidationError extends Error {
	public errors: string[];

	constructor(message: string, errors: string[]) {
		super(message);
		this.name = "ApiValidationError";
		this.errors = errors;
	}
}

const RELEASE_ARTIFACT_ERROR_CODE = "DependencyArtifactError";

/** A release asset that does not hold the expected schema and metadata files. */
export class ReleaseArtifactError extends Error {
	constructor(message: string) {
		super(message);
		this.name = "ReleaseArtifactError";
	}
}

function handleApiError(error: unknown): never {
	if (error instanceof Error && error.message.trim().length > 0) {
		throw new Error(error.message);
	}

	throw new Error(GENERIC_ERROR_MESSAGE);
}

function isNotFoundError(error: unknown): boolean {
	return error instanceof ApiError && error.status === 404;
}

export async function validateSchemas(
	schemas: SchemaInput[],
	mergeSharedDefinitions: boolean,
): Promise<ValidateSchemaResponse> {
	try {
		const request: ValidateSchemaRequest = {
			schemas,
			merge_shared_definitions: mergeSharedDefinitions,
		};
		return await apiClient.post<ValidateSchemaResponse>(
			"/api/v1/schema/validate",
			request,
		);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function filterSchema(
	schemas: SchemaInput[],
	selectionQuery: QueryInput,
): Promise<ExportResponse> {
	try {
		const request: FilterSchemaRequest = {
			schemas,
			selection_query: selectionQuery,
		};
		return await apiClient.post<ExportResponse>(
			"/api/v1/schema/filter",
			request,
		);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function getDependenciesConfig(): Promise<GetDependenciesConfigResponse> {
	try {
		return await apiClient.get<GetDependenciesConfigResponse>(
			"/api/v1/deps/config",
		);
	} catch (error) {
		if (isNotFoundError(error)) {
			return { dependencies: [] };
		}

		return handleApiError(error);
	}
}

export async function saveDependenciesConfig(
	config: SaveDependenciesConfigRequest,
): Promise<void> {
	try {
		await apiClient.post<void>("/api/v1/deps/config", config);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function getDependenciesIdentities(): Promise<DependenciesIdentities> {
	try {
		return await apiClient.get<DependenciesIdentities>(
			"/api/v1/deps/identities",
		);
	} catch (error) {
		if (isNotFoundError(error)) {
			return { identities: [] };
		}

		return handleApiError(error);
	}
}

export async function saveDependenciesIdentities(
	identities: DependenciesIdentities,
): Promise<void> {
	try {
		await apiClient.post<void>("/api/v1/deps/identities", identities);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function getDependenciesStatus(): Promise<DependenciesStatusResponse> {
	try {
		return await apiClient.get<DependenciesStatusResponse>(
			"/api/v1/deps/status",
		);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function resolveDependencies(clean: boolean): Promise<string[]> {
	try {
		const response = await apiClient.post<
			DependenciesWarningsResponse | undefined
		>("/api/v1/deps/resolve", { clean });

		if (
			response &&
			typeof response === "object" &&
			"warnings" in response &&
			Array.isArray(response.warnings)
		) {
			return response.warnings;
		}

		return [];
	} catch (error) {
		return handleApiError(error);
	}
}

export async function composeDependencies(
	autoPrefix: boolean,
	preserveQueryType: boolean,
	mergeSharedDefinitions: boolean,
): Promise<string> {
	try {
		const response = await apiClient.post<ExportResponse>(
			"/api/v1/deps/build",
			{
				auto_prefix: autoPrefix,
				preserve_query_type: preserveQueryType,
				merge_shared_definitions: mergeSharedDefinitions,
			},
		);
		return response.result[0] ?? "";
	} catch (error) {
		return handleApiError(error);
	}
}

export async function listReleases(
	repository: string,
	page: number,
): Promise<ReleasePage> {
	const pageNumber = String(page);
	const query = new URLSearchParams({ repository, page: pageNumber });
	try {
		return await apiClient.get<ReleasePage>(`/api/v1/deps/releases?${query}`);
	} catch (error) {
		return handleApiError(error);
	}
}

/**
 * Loads the schema and metadata of one release asset.
 *
 * @param request The repository, the release tag and the asset name.
 * @returns The schema text, its stored schema id and the release metadata.
 * @throws ReleaseArtifactError When the asset does not hold the expected files.
 */
export async function loadRelease(
	request: LoadReleaseRequest,
): Promise<LoadReleaseResponse> {
	try {
		return await apiClient.post<LoadReleaseResponse>(
			"/api/v1/deps/releases/load",
			request,
		);
	} catch (error) {
		const isArtifactError =
			error instanceof ApiError && error.code === RELEASE_ARTIFACT_ERROR_CODE;
		if (isArtifactError) {
			throw new ReleaseArtifactError(error.message);
		}

		return handleApiError(error);
	}
}

export async function getInstanceTags(
	schemas: SchemaInput[],
): Promise<InstanceTagsResponse> {
	return postSchemas<InstanceTagsResponse>(
		"/api/v1/schema/instance-tags",
		schemas,
	);
}

async function postSchemas<TResponse>(
	endpoint: string,
	schemas: SchemaInput[],
): Promise<TResponse> {
	try {
		const request: SchemasRequest = { schemas };
		return await apiClient.post<TResponse>(endpoint, request);
	} catch (error) {
		return handleApiError(error);
	}
}

export async function getSchemaConcepts(
	schemas: SchemaInput[],
): Promise<ConceptsResponse> {
	return postSchemas<ConceptsResponse>("/api/v1/insights/concepts", schemas);
}

export async function getSchemaRelationships(
	schemas: SchemaInput[],
): Promise<RelationshipsResponse> {
	return postSchemas<RelationshipsResponse>(
		"/api/v1/insights/relationships",
		schemas,
	);
}

export async function getSchemaCoverage(
	schemas: SchemaInput[],
): Promise<CoverageResponse> {
	return postSchemas<CoverageResponse>("/api/v1/insights/coverage", schemas);
}

export async function getSchemaQualityIssues(
	schemas: SchemaInput[],
): Promise<QualityResponse> {
	return postSchemas<QualityResponse>("/api/v1/insights/quality", schemas);
}

/**
 * Builds the embeddings of a schema. The request can take tens of seconds,
 * so it has no timeout.
 *
 * @param schemas The schema inputs to compose.
 * @returns The embeddings id, used to search them.
 */
export async function buildEmbeddings(schemas: SchemaInput[]): Promise<string> {
	try {
		const request: EmbeddingsRequest = { schemas };
		const response = await apiClient.post<EmbeddingsBuildResponse>(
			"/api/v1/embeddings/build",
			request,
			NO_TIMEOUT,
		);
		return response.embeddings_id;
	} catch (error) {
		return handleApiError(error);
	}
}

/**
 * Runs a semantic search over the embeddings of a schema.
 *
 * @param embeddingsId The id returned by `buildEmbeddings`.
 * @param query The free-text query.
 * @param limit The maximum number of results.
 * @returns The best-matching elements, best first.
 */
export async function searchEmbeddings(
	embeddingsId: string,
	query: string,
	limit: number,
): Promise<EmbeddingsSearchHit[]> {
	try {
		const request: EmbeddingsSearchRequest = {
			embeddings_id: embeddingsId,
			query,
			limit,
		};
		return await apiClient.post<EmbeddingsSearchHit[]>(
			"/api/v1/embeddings/search",
			request,
		);
	} catch (error) {
		return handleApiError(error);
	}
}
