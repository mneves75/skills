import { afterEach, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { CheckContext } from "../../check-registry.js";
import { sharedChecks } from "../../checks/shared.js";
import { parseCargoToml } from "./cargo-toml.js";
import { parseSafeToml } from "./toml.js";

const directories: string[] = [];
const marker = "readinessPollutionMarker";

afterEach(async () => {
	Reflect.deleteProperty(Object.prototype, marker);
	Reflect.deleteProperty(Object, marker);
	for (const directory of directories.splice(0)) {
		await rm(directory, { recursive: true, force: true });
	}
});

async function parse(content: string) {
	const directory = await mkdtemp(join(tmpdir(), "readiness-cargo-"));
	directories.push(directory);
	const filepath = join(directory, "Cargo.toml");
	await Bun.write(filepath, content);
	return parseCargoToml(filepath);
}

for (const path of [
	"__proto__",
	"constructor.prototype",
	"constructor",
	"prototype",
]) {
	for (const content of [
		`[${path}]\n${marker} = "polluted"`,
		`${path}.${marker} = "polluted"`,
		`[[${path}.${marker}]]\nvalue = "polluted"`,
		`[dependencies]\npackage = { ${path} = "polluted" }`,
	]) {
		test(`rejects unsafe Cargo path in ${content.split("\n")[0]}`, async () => {
			const result = await parse(content);
			expect(Reflect.get({}, marker)).toBeUndefined();
			expect(Reflect.get(Object, marker)).toBeUndefined();
			expect(result).toBeNull();
		});
	}
}

test("preserves Cargo dotted keys, nested dependencies and inline tables", async () => {
	const result = await parse(`
package.name = "safe-project"
package.version = "1.0.0"
[dependencies]
serde = { version = "1.0", features = ["derive"] }
toString = "2.0"
[dependencies.tokio]
version = "1.0"
optional = true
[dev-dependencies]
proptest = "1.0"
[[bin]]
name = "safe-project"
`);
	expect(result).toMatchObject({
		name: "safe-project",
		version: "1.0.0",
		dependencies: [
			{ name: "serde", version: "1.0" },
			{ name: "toString", version: "2.0" },
			{ name: "tokio", version: "1.0", optional: true },
		],
		devDependencies: [
			{ name: "proptest", version: "1.0", type: "development" },
		],
	});
	expect(Reflect.get({}, marker)).toBeUndefined();
});

test("handles trailing comments on single-line and multiline arrays and inline tables", async () => {
	const result = await parse(`
[package]
name = "commented"
version = "0.2.0" # inline comment
[dependencies]
serde = { version = "1.0", features = [
	"derive", # macro feature
] } # closing table with comment
axum = { version = "0.7", features = ["json"] } # single-line with comment
anyhow = "1.0"
`);
	expect(result).toMatchObject({
		name: "commented",
		version: "0.2.0",
		dependencies: [
			{ name: "serde", version: "1.0" },
			{ name: "axum", version: "0.7" },
			{ name: "anyhow", version: "1.0" },
		],
	});
});

test("preserves dependencies after multiline triple-quoted strings inside arrays and satisfies sharedChecks", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-cargo-multi-"));
	directories.push(directory);
	const filepath = join(directory, "Cargo.toml");
	await Bun.write(
		filepath,
		`
[package.metadata]
notes = ["""
line
"""]

[package]
name = "app"
version = "0.1.0"

[dependencies]
tracing = "0.1"
sentry = "0.34"
`,
	);
	const result = await parseCargoToml(filepath);
	expect(result).toMatchObject({
		name: "app",
		version: "0.1.0",
		dependencies: [
			{ name: "tracing", version: "0.1" },
			{ name: "sentry", version: "0.34" },
		],
	});
	const ctx: CheckContext = {
		app: {
			id: "app",
			name: "app",
			path: directory,
			relativePath: ".",
			type: "app",
			language: "rust",
			manifest: "Cargo.toml",
			manifestPath: filepath,
			isRoot: true,
		},
		repoRoot: directory,
		options: {},
	};
	expect((await sharedChecks["structured-logging"]?.(ctx))?.pass).toBe(true);
	expect((await sharedChecks["error-tracking"]?.(ctx))?.pass).toBe(true);
});

test("parseSafeToml preserves native TOML Temporal date and time scalars", () => {
	const parsed = parseSafeToml(
		"d = 1979-05-27\nt = 07:32:00\ndt = 1979-05-27T07:32:00\ni = 1979-05-27T07:32:00Z\n",
	);
	expect(parsed).not.toBeNull();
	expect(String(parsed?.["d"])).toBe("1979-05-27");
	expect(String(parsed?.["t"])).toBe("07:32:00");
	expect(String(parsed?.["dt"])).toBe("1979-05-27T07:32:00");
	expect(String(parsed?.["i"])).toBe("1979-05-27T07:32:00Z");
});
