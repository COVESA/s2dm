import {
	type ChainGroup,
	type ChainNode,
	chainNodeKey,
	selectedAncestry,
} from "@ledger-ui/data/chainSpec";
import { singleIdentityColumnFor } from "@ledger-ui/data/identity";
import {
	recordLabel,
	recordTypeName,
	shortenIdentity,
} from "@ledger-ui/data/recordLabel";
import type { LedgerRecord } from "@ledger-ui/data/types";
import { useLedgerSelector } from "@ledger-ui/state/hooks";
import { selectLedgerTables } from "@ledger-ui/state/ledgerSlice";
import { cn } from "@shared-ui/utils/cn";
import { ChevronDown, ChevronRight } from "lucide-react";
import pluralize from "pluralize";
import { useState } from "react";

// Rows shown before "See N more".
const CHAIN_GROUP_RENDER_LIMIT = 5;

// Levels opened automatically below the selected record. Three reaches bindings
// from a concept, which is the full chain.
const CHAIN_AUTO_EXPAND_DEPTH = 3;

type SelectedRef = { table: string; identity: string };

type ChainViewProps = {
	selected: SelectedRef;
	// Every node on the path to the selection, so neither test re-walks the tree.
	ancestry: Set<string>;
	depth: number;
	autoOpenRemaining: number;
	onSelect: (table: string, record: LedgerRecord) => void;
};

function GroupView({
	group,
	selected,
	ancestry,
	depth,
	autoOpenRemaining,
	onSelect,
}: ChainViewProps & { group: ChainGroup }) {
	const [isExpanded, setIsExpanded] = useState(false);

	// Order is never changed; the group opens instead of hoisting the selection.
	const selectedIndex = group.nodes.findIndex((node) =>
		ancestry.has(chainNodeKey(node)),
	);
	const showAll = isExpanded || selectedIndex >= CHAIN_GROUP_RENDER_LIMIT;
	const visible = showAll
		? group.nodes
		: group.nodes.slice(0, CHAIN_GROUP_RENDER_LIMIT);

	// Only the fetched rows can be revealed; the rest are reported separately.
	const hidden = group.nodes.length - visible.length;
	const notFetched = group.total - group.nodes.length;
	const typeName = recordTypeName(group.table).toLowerCase();
	const moreLabel = pluralize(typeName, hidden);

	return (
		<div className="flex flex-col gap-1">
			{visible.map((node, index) => (
				<NodeView
					// Identity can be empty when its column is null, which would
					// collapse siblings onto one key.
					key={`${node.table}-${node.identity || index}`}
					node={node}
					selected={selected}
					ancestry={ancestry}
					depth={depth}
					autoOpenRemaining={autoOpenRemaining}
					onSelect={onSelect}
				/>
			))}

			{hidden > 0 && !showAll && (
				<button
					type="button"
					onClick={() => setIsExpanded(true)}
					style={{ marginLeft: `${depth * 12}px` }}
					className="cursor-pointer rounded-md px-2 py-1 text-left font-mono text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
				>
					See {hidden} more {moreLabel}
				</button>
			)}

			{showAll && notFetched > 0 && (
				<p
					style={{ marginLeft: `${depth * 12}px` }}
					className="px-2 py-1 font-mono text-sm text-muted-foreground"
				>
					{notFetched} more not loaded
				</p>
			)}
		</div>
	);
}

function NodeView({
	node,
	selected,
	ancestry,
	depth,
	autoOpenRemaining,
	onSelect,
}: ChainViewProps & { node: ChainNode }) {
	// null until the user decides for themselves, so the automatic state can
	// change with the selection without discarding an explicit choice.
	const [override, setOverride] = useState<boolean | null>(null);
	const tables = useLedgerSelector(selectLedgerTables);

	const isSelected =
		node.table === selected.table && node.identity === selected.identity;
	const typeName = recordTypeName(node.table);
	const identityColumn = singleIdentityColumnFor(tables, node.table);
	let displayName = recordLabel(node.record);
	if (!displayName && identityColumn) {
		displayName = shortenIdentity(node.record[identityColumn] ?? "");
	}
	const groups = node.groups;
	const hasChildren = groups.length > 0;

	// Ancestors open by default so the selection is reachable. The user can
	// still close them.
	const holdsSelectionBelow = ancestry.has(chainNodeKey(node)) && !isSelected;
	const budget = isSelected ? CHAIN_AUTO_EXPAND_DEPTH : autoOpenRemaining;
	const openByDefault = holdsSelectionBelow || budget > 0;
	const isOpen = hasChildren && (override ?? openByDefault);

	const handleToggle = () => {
		setOverride((previousOverride) => !(previousOverride ?? openByDefault));
	};

	const handleSelect = () => {
		if (!isSelected) {
			onSelect(node.table, node.record);
			return;
		}
		if (!hasChildren) {
			return;
		}
		handleToggle();
	};

	let toggle: React.ReactNode = <span className="h-5 w-5 shrink-0" />;
	if (hasChildren) {
		let Chevron = ChevronRight;
		let toggleLabel = "Expand";
		if (isOpen) {
			Chevron = ChevronDown;
			toggleLabel = "Collapse";
		}
		toggle = (
			<button
				type="button"
				onClick={handleToggle}
				className="flex shrink-0 cursor-pointer items-center justify-center rounded-sm p-1 text-muted-foreground hover:text-foreground"
				aria-expanded={isOpen}
				aria-label={toggleLabel}
				title={toggleLabel}
			>
				<Chevron className="h-3 w-3" />
			</button>
		);
	}

	return (
		<div className="flex flex-col gap-1">
			<div
				style={{ marginLeft: `${depth * 12}px` }}
				className={cn(
					"flex items-center gap-1 rounded-md border pr-2 pl-1 transition-colors",
					isSelected
						? "border-primary bg-sky-500/10"
						: "border-transparent hover:bg-muted",
				)}
			>
				{toggle}
				<button
					type="button"
					onClick={handleSelect}
					className="flex min-w-0 flex-1 cursor-pointer items-center gap-2 py-1.5 text-left"
					aria-current={isSelected ? "true" : undefined}
					title={`${typeName} ${displayName}`}
				>
					<span className="min-w-0 truncate font-mono text-sm text-muted-foreground">
						{typeName}
					</span>
					<span className="min-w-0 flex-1 truncate font-mono text-sm">
						{displayName}
					</span>
				</button>
			</div>

			{isOpen &&
				groups.map((group) => (
					<GroupView
						key={`${node.identity}-${group.table}-${group.label}`}
						group={group}
						selected={selected}
						ancestry={ancestry}
						depth={depth + 1}
						autoOpenRemaining={budget - 1}
						onSelect={onSelect}
					/>
				))}
		</div>
	);
}

type LedgerChainViewProps = {
	node: ChainNode;
	selected: SelectedRef;
	onSelect: (table: string, record: LedgerRecord) => void;
};

export function LedgerChainView({
	node,
	selected,
	onSelect,
}: LedgerChainViewProps) {
	const ancestry = selectedAncestry(node, selected);
	return (
		<NodeView
			// Remounts on a new selection so automatic expansion applies afresh.
			key={`${selected.table}:${selected.identity}`}
			node={node}
			selected={selected}
			ancestry={ancestry}
			depth={0}
			autoOpenRemaining={0}
			onSelect={onSelect}
		/>
	);
}
