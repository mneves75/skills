import { afterEach, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { CheckContext } from "../../check-registry.js";
import { sharedChecks } from "../../checks/shared.js";
import { parsePyProject } from "./pyproject.js";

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
	const directory = await mkdtemp(join(tmpdir(), "readiness-pyproject-"));
	directories.push(directory);
	const filepath = join(directory, "pyproject.toml");
	await Bun.write(filepath, content);
	return parsePyProject(filepath);
}

for (const path of ["__proto__", "constructor.prototype", "constructor", "prototype"]) {
	for (const content of [
		`[${path}]\n${marker} = "polluted"`,
		`${path}.${marker} = "polluted"`,
		`[tool.poetry.dependencies]\npackage = { ${path} = "polluted" }`,
	]) {
		test(`rejects unsafe pyproject path in ${content.split("\n")[0]}`, async () => {
			const result = await parse(content);
			expect(Reflect.get({}, marker)).toBeUndefined();
			expect(Reflect.get(Object, marker)).toBeUndefined();
			expect(result).toBeNull();
		});
	}
}

test("preserves Poetry dotted keys, nested dependencies and inline tables", async () => {
	const result = await parse(`
tool.poetry.name = "safe-project"
tool.poetry.version = "1.0.0"
[tool.poetry.dependencies]
python = "^3.10"
requests = "^2.0"
rich = { version = "^13.0", optional = true }
[tool.poetry.dependencies.httpx]
version = "^0.27"
[tool.poetry.group.dev.dependencies]
pytest = "^8.0"
`);
	expect(result).toMatchObject({
		type: "python-poetry",
		name: "safe-project",
		version: "1.0.0",
		dependencies: [
			{ name: "requests", version: "^2.0" },
			{ name: "rich", version: "^13.0", optional: true },
			{ name: "httpx", version: "^0.27" },
		],
		devDependencies: [{ name: "pytest", version: "^8.0", type: "development" }],
	});
	expect(Reflect.get({}, marker)).toBeUndefined();
});

test("preserves PEP 621 dependencies and optional development dependencies", async () => {
	const result = await parse(`
[project]
name = "safe-project"
dependencies = ["requests>=2.0"]
[project.optional-dependencies]
test = ["pytest>=8.0"]
`);
	expect(result).toMatchObject({
		type: "python-pyproject",
		name: "safe-project",
		dependencies: [{ name: "requests", version: ">=2.0" }],
		devDependencies: [{ name: "pytest", version: ">=8.0", type: "development" }],
	});
});

test("a long run of brackets in a section header parses in linear time", async () => {
	// The header pattern's inner class overlapped `\[+`, so this input backtracked quadratically.
	const started = performance.now();
	await parse(`${"[".repeat(100_000)}x\n[project]\nname = "a"\n`);
	expect(performance.now() - started).toBeLessThan(1000);
});

test("parses multiline PEP 621 arrays with extras, comments, commas, dotted names, and inline table markers", async () => {
	const result = await parse(`
[project]
name = "complex-python"
dependencies = [
	"numpy[all]>=1.24", # extras contain ]
	"requests>=2.28,<3.0",
	"zope.interface>=6.0",
]
[tool.poetry.dependencies]
python = "^3.11"
tomli = { version = "^2.0", markers = "python_version < '3.11', sys_platform != 'win32'", optional = true }
`);
	expect(result).toMatchObject({
		name: "complex-python",
		dependencies: [
			{ name: "numpy", version: ">=1.24" },
			{ name: "requests", version: ">=2.28,<3.0" },
			{ name: "zope-interface", version: ">=6.0" },
			{ name: "tomli", version: "^2.0", optional: true },
		],
	});
});

test("parses multiline Poetry inline tables without inventing bogus dependencies", async () => {
	const result = await parse(`
[tool.poetry.dependencies]
python = "^3.11"
foo = { extras = [
  "x", "y"
], version = "^1.0" }
`);
	expect(result?.dependencies).toEqual([{ name: "foo", version: "^1.0", type: "production", optional: undefined }]);
});

test("preserves dependencies after multiline triple-quoted strings, full extras version ranges, and satisfies sharedChecks", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-py-multi-"));
	directories.push(directory);
	const filepath = join(directory, "pyproject.toml");
	await Bun.write(
		filepath,
		`
[tool.example]
notes = ["""
line
"""]

[project]
name = "app"
version = "0.1.0"
dependencies = ["structlog", "sentry-sdk", "zope.interface[docs]>=6.0,<7"]
`,
	);
	const result = await parsePyProject(filepath);
	expect(result).toMatchObject({
		name: "app",
		version: "0.1.0",
		dependencies: [
			{ name: "structlog", version: "*" },
			{ name: "sentry-sdk", version: "*" },
			{ name: "zope-interface", version: ">=6.0,<7" },
		],
	});
	const ctx: CheckContext = {
		app: {
			id: "app",
			name: "app",
			path: directory,
			relativePath: ".",
			type: "app",
			language: "python",
			manifest: "pyproject.toml",
			manifestPath: filepath,
			isRoot: true,
		},
		repoRoot: directory,
		options: {},
	};
	expect((await sharedChecks["structured-logging"]?.(ctx))?.pass).toBe(true);
	expect((await sharedChecks["error-tracking"]?.(ctx))?.pass).toBe(true);
});

test("parsePyProject parses adversarial long PEP 508 operator runs in linear time", async () => {
	const hostile = `${"=".repeat(80000)}pkg`;
	const start = Date.now();
	const parsed = await parse(`[project]\nname = "fast"\ndependencies = ["${hostile}"]\n`);
	expect(parsed?.name).toBe("fast");
	expect(Date.now() - start).toBeLessThan(500);
});
