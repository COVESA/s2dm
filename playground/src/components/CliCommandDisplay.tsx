import { CopyButton } from "@shared-ui/components/copy-button";
import { ExternalLink } from "lucide-react";
import { selectExporterByEndpoint } from "@/store/capabilities/capabilitiesSlice";
import { selectHasComposedDependenciesSchema } from "@/store/deps/compose/composeSlice";
import {
	selectExportFormat,
	selectExportResult,
} from "@/store/export/exportSlice";
import { useAppSelector } from "@/store/hooks";
import {
	selectIncludeBuiltDependencies,
	selectSourceFiles,
} from "@/store/schema/schemaSlice";
import { selectAppliedSelectionQuery } from "@/store/selection/selectionSlice";
import { buildCliCommand, buildComposeCommand } from "@/utils/buildCliCommand";

type CliCommandDisplayProps =
	| { type: "export"; selectedExporterEndpoint: string }
	| { type: "compose" };

export function CliCommandDisplay(props: CliCommandDisplayProps) {
	const schemas = useAppSelector(selectSourceFiles);
	const includeBuiltDependencies = useAppSelector(
		selectIncludeBuiltDependencies,
	);
	const hasComposedDependenciesSchema = useAppSelector(
		selectHasComposedDependenciesSchema,
	);
	const appliedSelectionQuery = useAppSelector(selectAppliedSelectionQuery);
	const exporter = useAppSelector((state) =>
		props.type === "export"
			? selectExporterByEndpoint(state, props.selectedExporterEndpoint)
			: null,
	);
	const exportResult = useAppSelector((state) => {
		if (!exporter) {
			return "";
		}

		return selectExportResult(state, exporter.endpoint);
	});
	const exportFormat = useAppSelector((state) => {
		if (!exporter) {
			return "text";
		}

		return selectExportFormat(state, exporter.endpoint);
	});

	let command: string | null = null;
	const hasBuiltDependenciesSchema =
		includeBuiltDependencies && hasComposedDependenciesSchema;

	if (props.type === "export") {
		if (!exporter) {
			return null;
		}
		const outputFormat = exportResult ? exportFormat : undefined;
		command = buildCliCommand(
			exporter,
			schemas,
			appliedSelectionQuery,
			outputFormat,
			hasBuiltDependenciesSchema,
		);
	} else if (props.type === "compose") {
		command = buildComposeCommand(schemas, hasBuiltDependenciesSchema);
	}

	return (
		<div className="space-y-2">
			{command && (
				<div className="flex gap-2 items-center">
					<pre className="font-mono text-sm bg-muted p-3 rounded-md overflow-x-auto flex-1">
						{command}
					</pre>
					<CopyButton text={command} label={"Copy command"} />
				</div>
			)}
			<a
				href="https://covesa.github.io/s2dm/docs/tools/command-line-interface-cli/"
				target="_blank"
				rel="noopener noreferrer"
				className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
			>
				<span>Learn more about CLI commands</span>
				<ExternalLink className="h-3.5 w-3.5" />
			</a>
		</div>
	);
}
