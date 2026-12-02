import type { CheckedState } from "@radix-ui/react-checkbox";
import { useId } from "react";
import {
	type CheckboxOption,
	OptionsPopover,
} from "@/components/OptionsPopover";
import {
	selectAutoPrefix,
	selectDependenciesMergeSharedDefinitions,
	selectPreserveQueryType,
	setAutoPrefix,
	setDependenciesMergeSharedDefinitions,
	setPreserveQueryType,
} from "@/store/deps/compose/composeSlice";
import { useAppDispatch, useAppSelector } from "@/store/hooks";

type BuildOptionsPopoverProps = {
	disabled: boolean;
};

export function BuildOptionsPopover({ disabled }: BuildOptionsPopoverProps) {
	const dispatch = useAppDispatch();
	const autoPrefix = useAppSelector(selectAutoPrefix);
	const preserveQueryType = useAppSelector(selectPreserveQueryType);
	const mergeSharedDefinitions = useAppSelector(
		selectDependenciesMergeSharedDefinitions,
	);
	const idPrefix = useId();

	const handleAutoPrefixChange = (checked: CheckedState) => {
		const autoPrefixAction = setAutoPrefix(checked === true);
		dispatch(autoPrefixAction);
	};

	const handlePreserveQueryTypeChange = (checked: CheckedState) => {
		const preserveQueryTypeAction = setPreserveQueryType(checked === true);
		dispatch(preserveQueryTypeAction);
	};

	const handleMergeSharedDefinitionsChange = (checked: CheckedState) => {
		const mergeAction = setDependenciesMergeSharedDefinitions(checked === true);
		dispatch(mergeAction);
	};

	const buildOptions: CheckboxOption[] = [
		{
			id: `${idPrefix}-auto-prefix`,
			label: "Auto-prefix conflicting types",
			title: "Prefix conflicting dependency types using preferred_prefix",
			checked: autoPrefix,
			onCheckedChange: handleAutoPrefixChange,
		},
		{
			id: `${idPrefix}-preserve-query-type`,
			label: "Keep Query type",
			title: "Keep the composed Query type in the built schema",
			checked: preserveQueryType,
			onCheckedChange: handlePreserveQueryTypeChange,
		},
		{
			id: `${idPrefix}-merge-shared-definitions`,
			label: "Merge shared definitions",
			title:
				"Keep the most complete declaration of shared directives, scalars and enums",
			checked: mergeSharedDefinitions,
			onCheckedChange: handleMergeSharedDefinitionsChange,
		},
	];

	return (
		<OptionsPopover
			title={"Build options"}
			disabled={disabled}
			options={buildOptions}
		/>
	);
}
