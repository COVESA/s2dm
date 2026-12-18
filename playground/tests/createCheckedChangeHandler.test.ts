import type { CheckedState } from "@radix-ui/react-checkbox";
import { createAction } from "@reduxjs/toolkit";
import { describe, expect, it, vi } from "vitest";
import { createCheckedChangeHandler } from "@/utils/createCheckedChangeHandler";

describe("createCheckedChangeHandler", () => {
	it.each<[CheckedState, boolean]>([
		[true, true],
		[false, false],
		["indeterminate", false],
	])("dispatches the checkbox state %s as %s", (checked, expectedValue) => {
		const setOption = createAction<boolean>("test/setOption");
		const dispatch = vi.fn();
		const handleCheckedChange = createCheckedChangeHandler(dispatch, setOption);

		handleCheckedChange(checked);

		const expectedAction = setOption(expectedValue);
		expect(dispatch).toHaveBeenCalledWith(expectedAction);
	});
});
