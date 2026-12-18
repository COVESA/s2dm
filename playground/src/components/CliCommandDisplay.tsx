import { Button } from "@shared-ui/components/button";
import { Check, Copy, ExternalLink } from "lucide-react";
import { useState } from "react";
import { selectExporterByEndpoint } from "@/store/capabilities/capabilitiesSlice";
import { selectHasComposedDependenciesSchema } from "@/store/deps/compose/composeSlice";
import {
	selectExportFormat,
	selectExportResult,
} from "@/store/export/exportSlice";
import { useAppSelector } from "@/store/hooks";
import {
	selectIncludeBuiltDependencies,
	selectMergeSharedDefinitions,
	selectSourceFiles,
} from "@/store/schema/schemaSlice";
import { selectAppliedSelectionQuery } from "@/store/selection/selectionSlice";
import { buildCliCommand, buildComposeCommand } from "@/utils/buildCliCommand";

type CliCommandDisplayProps =
	| { type: "export"; selectedExporterEndpoint: string }
	| { type: "compose" };

export function CliCommandDisplay(props: CliCommandDisplayProps) {
	const [copied, setCopied] = useState(false);
	const schemas = useAppSelector(selectSourceFiles);
	const includeBuiltDependencies = useAppSelector(
		selectIncludeBuiltDependencies,
	);
	const mergeSharedDefinitions = useAppSelector(selectMergeSharedDefinitions);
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
		command = buildComposeCommand(
			schemas,
			hasBuiltDependenciesSchema,
			mergeSharedDefinitions,
		);
	}

	const handleCopy = async () => {
		try {
			await navigator.clipboard.writeText(command || "");
			setCopied(true);
			setTimeout(() => setCopied(false), 2000);
		} catch {
			const textarea = document.createElement("textarea");
			textarea.value = command || "";
			textarea.style.position = "fixed";
			textarea.style.opacity = "0";
			document.body.appendChild(textarea);
			textarea.select();
			document.execCommand("copy");
			document.body.removeChild(textarea);
			setCopied(true);
			setTimeout(() => setCopied(false), 2000);
		}
	};

	let buttonIcon: React.ReactNode;
	if (copied) {
		buttonIcon = <Check className="h-4 w-4 text-green-600" />;
	} else {
		buttonIcon = <Copy className="h-4 w-4" />;
	}

	return (
		<div className="space-y-2">
			{command && (
				<div className="flex gap-2 items-center">
					<pre className="font-mono text-sm bg-muted p-3 rounded-md overflow-x-auto flex-1">
						{command}
					</pre>
					<Button
						variant="ghost"
						size="icon"
						onClick={handleCopy}
						title={copied ? "Copied!" : "Copy command"}
					>
						{buttonIcon}
					</Button>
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
