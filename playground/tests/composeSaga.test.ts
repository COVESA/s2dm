import { configureStore } from "@reduxjs/toolkit";
import createSagaMiddleware from "redux-saga";
import { describe, expect, it, vi } from "vitest";
import { depsComposeSaga } from "@/store/deps/compose/composeSaga";
import composeReducer, {
	composeDependencies,
	setDependenciesMergeSharedDefinitions,
} from "@/store/deps/compose/composeSlice";

const fakeCompose = vi.hoisted(() => ({
	composeDependencies: vi.fn(() => Promise.resolve("")),
}));

vi.mock("@/api/s2dm", async (importOriginal) => {
	const originalModule = await importOriginal<typeof import("@/api/s2dm")>();
	return {
		...originalModule,
		composeDependencies: fakeCompose.composeDependencies,
	};
});

describe("depsComposeSaga", () => {
	it("builds with the stored merge shared definitions setting", () => {
		const sagaMiddleware = createSagaMiddleware();
		const store = configureStore({
			reducer: { depsCompose: composeReducer },
			middleware: (getDefaultMiddleware) =>
				getDefaultMiddleware().concat(sagaMiddleware),
		});
		sagaMiddleware.run(depsComposeSaga);
		const mergeAction = setDependenciesMergeSharedDefinitions(true);
		const composeAction = composeDependencies();

		store.dispatch(mergeAction);
		store.dispatch(composeAction);

		expect(fakeCompose.composeDependencies).toHaveBeenCalledWith(
			false,
			false,
			true,
		);
	});
});
