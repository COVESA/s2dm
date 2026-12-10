import type { CheckedState } from "@radix-ui/react-checkbox";
import type { Dispatch, PayloadAction } from "@reduxjs/toolkit";

/**
 * Creates a checkbox change handler that dispatches the checkbox value as an
 * action. An indeterminate checkbox counts as unchecked.
 *
 * @param dispatch - The store's dispatch function.
 * @param createAction - The action creator that receives the checkbox value.
 * @returns The handler for the checkbox change.
 */
export function createCheckedChangeHandler(
	dispatch: Dispatch,
	createAction: (isChecked: boolean) => PayloadAction<boolean>,
): (checked: CheckedState) => void {
	return (checked) => {
		const action = createAction(checked === true);
		dispatch(action);
	};
}
