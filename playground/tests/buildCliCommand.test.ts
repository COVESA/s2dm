import { describe, expect, it } from "vitest";
import type { ImportedFile } from "@/types/importedFile";
import { buildComposeCommand } from "@/utils/buildCliCommand";

describe("buildComposeCommand", () => {
	it("adds the merge shared definitions flag when the option is on", () => {
		const schemas: ImportedFile[] = [
			{ name: "a.graphql", path: "spec/a.graphql", type: "file", content: "" },
		];

		const command = buildComposeCommand(schemas, false, true);

		expect(command).toBe(
			"s2dm compose --schema a.graphql --merge-shared-definitions",
		);
	});

	it("leaves out the merge shared definitions flag when the option is off", () => {
		const schemas: ImportedFile[] = [
			{ name: "a.graphql", path: "spec/a.graphql", type: "file", content: "" },
		];

		const command = buildComposeCommand(schemas, false, false);

		expect(command).toBe("s2dm compose --schema a.graphql");
	});
});
