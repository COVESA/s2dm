import { Button } from "@shared-ui/components/button";
import { Check, Copy } from "lucide-react";
import type * as React from "react";
import { useState } from "react";

// How long the check mark shows after a copy.
const COPIED_INDICATOR_DURATION_MS = 2000;

type CopyButtonProps = {
	text: string;
	label: string;
};

/**
 * Writes text to the clipboard. A hidden textarea and the copy command take
 * over when the clipboard API is unavailable.
 *
 * @param text - The text to copy.
 * @returns A promise that settles when the text is copied.
 */
async function writeToClipboard(text: string): Promise<void> {
	try {
		await navigator.clipboard.writeText(text);
	} catch {
		const textarea = document.createElement("textarea");
		textarea.value = text;
		textarea.style.position = "fixed";
		textarea.style.opacity = "0";
		document.body.appendChild(textarea);
		textarea.select();
		document.execCommand("copy");
		document.body.removeChild(textarea);
	}
}

export function CopyButton({ text, label }: CopyButtonProps) {
	const [copied, setCopied] = useState(false);

	const handleCopy = async () => {
		await writeToClipboard(text);
		setCopied(true);
		setTimeout(() => setCopied(false), COPIED_INDICATOR_DURATION_MS);
	};

	let buttonIcon: React.ReactNode = <Copy className="size-3.5" />;
	let title = label;
	if (copied) {
		buttonIcon = <Check className="size-3.5 text-green-600" />;
		title = "Copied!";
	}

	return (
		<Button
			type={"button"}
			variant={"ghost"}
			size={"icon-xs"}
			onClick={handleCopy}
			title={title}
		>
			{buttonIcon}
		</Button>
	);
}
