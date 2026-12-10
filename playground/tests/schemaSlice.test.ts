import { describe, expect, it } from "vitest";
import schemaReducer, {
	setImportError,
	setMergeSharedDefinitions,
} from "@/store/schema/schemaSlice";

describe("schemaSlice", () => {
	it("keeps the import error until it is cleared", () => {
		const importError = "No GraphQL files found.";
		const errorAction = setImportError(importError);
		const clearAction = setImportError(null);

		const failedState = schemaReducer(undefined, errorAction);
		const clearedState = schemaReducer(failedState, clearAction);

		expect(failedState.importError).toBe(importError);
		expect(clearedState.importError).toBeNull();
	});

	it("merges shared definitions only after it is turned on", () => {
		const mergeAction = setMergeSharedDefinitions(true);

		const initialState = schemaReducer(undefined, { type: "init" });
		const mergingState = schemaReducer(initialState, mergeAction);

		expect(initialState.mergeSharedDefinitions).toBe(false);
		expect(mergingState.mergeSharedDefinitions).toBe(true);
	});
});
