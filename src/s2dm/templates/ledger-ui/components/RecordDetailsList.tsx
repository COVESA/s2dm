import { EvidenceRow } from "@insights-ui/components/EvidenceRow";
import { dimensionsOf, formatDimension } from "@ledger-ui/data/instances";
import { ABSENT_VALUE, formatValue } from "@ledger-ui/data/recordLabel";
import type { LedgerCell, LedgerValue } from "@ledger-ui/data/types";
import { CopyButton } from "@shared-ui/components/copy-button";

type RecordDetailsListProps = {
	cells: LedgerCell[];
};

/**
 * Writes a value as the text that the record details show: one line per
 * dimension for a value with the shape of `instances` or `instance_tags`, the
 * absent value when it holds no dimensions, otherwise the formatted value.
 *
 * @param value - The value to write.
 * @returns The text, with a line break between two dimensions.
 */
function formatCellText(value: LedgerValue): string {
	const dimensions = dimensionsOf(value);
	if (dimensions === null) {
		return formatValue(value);
	}
	if (dimensions.length === 0) {
		return ABSENT_VALUE;
	}
	return dimensions.map(formatDimension).join("\n");
}

export function RecordDetailsList({ cells }: RecordDetailsListProps) {
	return (
		<dl className="m-0 flex flex-col gap-2 p-0">
			{cells.map((cell, index) => {
				const cellText = formatCellText(cell.value);
				const isAbsent = cellText === ABSENT_VALUE;
				return (
					<EvidenceRow
						key={`${index}:${cell.column}`}
						className="flex items-baseline justify-between gap-3 overflow-hidden"
					>
						<dt className="max-w-full shrink-0 truncate font-mono text-muted-foreground text-sm">
							{cell.column}
						</dt>
						{/* The copy button sits in the dd, because dl allows only dt and dd in a group. */}
						<dd className="m-0 flex min-w-0 items-center gap-2 rounded-md bg-sky-500/10 px-2 py-1">
							<span
								className="min-w-0 wrap-break-word whitespace-pre-line font-mono text-card-foreground text-sm"
								title={cellText}
							>
								{cellText}
							</span>
							{!isAbsent && <CopyButton text={cellText} label={"Copy value"} />}
						</dd>
					</EvidenceRow>
				);
			})}
		</dl>
	);
}
