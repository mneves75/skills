import { expect, test } from "bun:test";
import { generateHelp, parseArgs } from "./cli.js";

test("parseArgs handles flags, options with =, combined short flags, -- separator, and invalid inputs", () => {
	const empty = parseArgs(["a", "--flag"]);
	expect(empty.positional).toEqual(["a", "--flag"]);

	const parsed = parseArgs(
		[
			"-vf",
			"--output=a=b=c",
			"-m=strict",
			"--lang",
			"go",
			"pos1",
			"--empty=",
			"-m=",
			"--lang",
			"",
			"--lang",
			"--verbose",
			"-vz",
			"--unknown",
			"--",
			"--verbose",
			"pos2",
		],
		{
			flags: ["verbose", "v", "f"],
			options: ["output", "m", "lang", "empty"],
		},
	);

	expect([...parsed.flags].sort()).toEqual(["f", "v", "verbose"]);
	expect(parsed.options.get("output")).toBe("a=b=c");
	expect(parsed.options.get("m")).toBe("strict");
	expect(parsed.options.get("lang")).toBe("go");
	expect(parsed.options.has("empty")).toBe(false);
	expect(parsed.positional).toEqual(["pos1", "--verbose", "pos2"]);
	expect(parsed.unknown).toEqual(["--empty=", "-m=", "--lang", "--lang", "-vz", "--unknown"]);
});

test("generateHelp aligns options and falls back to default usage when omitted", () => {
	const defaultHelp = generateHelp({
		name: "demo",
		description: "Runs checks",
		options: [
			{ long: "verbose", short: "v", description: "Verbose mode" },
			{ long: "output", arg: "FILE", description: "Output file" },
		],
		examples: [{ command: "demo -v", description: "Run verbosely" }],
	});
	expect(defaultHelp).toContain("  bun tools/demo.ts [options]");
	expect(defaultHelp).toContain("  -v, --verbose");
	expect(defaultHelp).toContain("      --output FILE");
	expect(defaultHelp).toContain("  demo -v\n      Run verbosely");

	const customHelp = generateHelp({
		name: "demo",
		description: "Runs checks",
		usage: ["demo [flags]"],
	});
	expect(customHelp).toContain("  demo [flags]");
	expect(customHelp).not.toContain("Options:");
});
