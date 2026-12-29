import { expect, test } from "bun:test";
import { chmod, mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import type { CheckContext, LanguageAdapter } from "../check-registry.js";
import { goAdapter } from "./go.js";
import { javaAdapter } from "./java.js";
import { pythonAdapter } from "./python.js";
import { rustAdapter } from "./rust.js";
import { typescriptAdapter } from "./typescript.js";

const cases: {
	adapter: LanguageAdapter;
	check: string;
	file: string;
	line: string;
}[] = [
	{
		adapter: typescriptAdapter,
		check: "no-lint-ignores",
		file: "src/a.ts",
		line: "// eslint-disable-next-line no-console",
	},
	{
		adapter: typescriptAdapter,
		check: "no-lint-ignores",
		file: "src/b.tsx",
		line: "// biome-ignore lint/style: reason",
	},
	{
		adapter: goAdapter,
		check: "no-lint-ignores",
		file: "pkg/a.go",
		line: "x := 1 //nolint:errcheck",
	},
	{
		adapter: goAdapter,
		check: "no-unsafe-types",
		file: "pkg/a.go",
		line: "p := unsafe.Pointer(&x)",
	},
	{
		adapter: pythonAdapter,
		check: "no-lint-ignores",
		file: "app/a.py",
		line: "import os  # noqa: F401",
	},
	{
		adapter: pythonAdapter,
		check: "no-lint-ignores",
		file: "app/b.py",
		line: "x = f()  # type: ignore[attr-defined]",
	},
];

async function run(adapter: LanguageAdapter, check: string, files: Record<string, string>, unreadable: string[] = []) {
	const directory = await mkdtemp(join(tmpdir(), "readiness-suppress-"));
	try {
		for (const [file, body] of Object.entries(files)) {
			await mkdir(join(directory, dirname(file)), { recursive: true });
			await Bun.write(join(directory, file), body);
		}
		for (const file of unreadable) await chmod(join(directory, file), 0o000);
		const ctx: CheckContext = {
			app: {
				id: ".",
				name: "fixture",
				path: directory,
				relativePath: ".",
				type: "app",
				language: adapter.language,
				manifest: "package.json",
				manifestPath: join(directory, "package.json"),
				isRoot: true,
			},
			repoRoot: directory,
			options: { timeout: 10000 },
		};
		const runner = adapter.getRunner(check);
		if (!runner) throw new Error(`${adapter.language} has no runner for ${check}`);
		return await runner(ctx);
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}

for (const { adapter, check, file, line } of cases) {
	const many = `${Array.from({ length: 12 }, () => line).join("\n")}\n`;
	test(`${adapter.language} ${check}: counts ${JSON.stringify(line)}`, async () => {
		const dirty = await run(adapter, check, { [file]: many });
		expect(dirty.pass).toBe(false);
		expect(dirty.details).toContain("12");
		expect((await run(adapter, check, { [file]: "clean\n" })).pass).toBe(true);
		// Vendored and generated trees are not the project's own suppressions.
		for (const vendored of ["node_modules", "vendor", ".venv", "dist"]) {
			expect((await run(adapter, check, { [join(vendored, file)]: many })).pass).toBe(true);
		}
	});
}

const taskRunners: { adapter: LanguageAdapter; file: string; body: string }[] = [
	{
		adapter: goAdapter,
		file: "Makefile",
		body: "build:\n\tgo build ./...\n",
	},
	{
		adapter: goAdapter,
		file: "Taskfile.yml",
		body: "version: '3'\ntasks:\n  test:\n    cmds: [go test ./...]\n",
	},
	{ adapter: goAdapter, file: "justfile", body: "test:\n  go test ./...\n" },
	{ adapter: pythonAdapter, file: "Makefile", body: "test:\n\tpytest\n" },
	{ adapter: pythonAdapter, file: "noxfile.py", body: "import nox\n" },
	{
		adapter: pythonAdapter,
		file: "tox.ini",
		body: "[tox]\nenv_list = py312\n",
	},
	{
		adapter: pythonAdapter,
		file: "pyproject.toml",
		body: "[tool.poe.tasks]\ntest = 'pytest'\n",
	},
];

for (const { adapter, file, body } of taskRunners) {
	test(`${adapter.language} npm-scripts: finds tasks in ${file}`, async () => {
		const found = await run(adapter, "npm-scripts", { [file]: body });
		expect(found).toMatchObject({ pass: true });
		expect(found.skipped).toBeUndefined();
	});
}

for (const adapter of [goAdapter, pythonAdapter]) {
	test(`${adapter.language} npm-scripts: fails without a task runner`, async () => {
		const missing = await run(adapter, "npm-scripts", {
			"README.md": "# x\n",
			Makefile: "# no targets\n",
		});
		expect(missing).toMatchObject({ pass: false });
	});
}

test("an unreadable source file is skipped, not a failed check", async () => {
	const result = await run(
		typescriptAdapter,
		"no-lint-ignores",
		{ "src/a.ts": "clean\n", "src/locked.ts": "// eslint-disable\n" },
		["src/locked.ts"],
	);
	expect(result).toMatchObject({
		pass: true,
		details: "0 lint suppression comments",
	});
});

for (const adapter of [goAdapter, pythonAdapter, rustAdapter]) {
	test(`${adapter.language} npm-scripts: reads Makefile targets, not variables`, async () => {
		const variablesOnly = await run(adapter, "npm-scripts", {
			Makefile: "CC:=gcc\nCFLAGS ::= -O2\n",
		});
		expect(variablesOnly).toMatchObject({ pass: false });
		const targets = await run(adapter, "npm-scripts", {
			Makefile: "py312:\n\ttox\nlint.fix:\n\truff\n",
		});
		expect(targets).toMatchObject({
			pass: true,
			details: "2 Makefile targets",
		});
	});
}

const literals: { adapter: LanguageAdapter; file: string; line: string }[] = [
	{
		adapter: typescriptAdapter,
		file: "test/a.test.ts",
		line: 'const fixture = "// eslint-disable-next-line no-console";',
	},
	{
		adapter: typescriptAdapter,
		file: "test/b.test.ts",
		line: "write(`/* biome-ignore lint: x */`);",
	},
	{
		adapter: goAdapter,
		file: "pkg/a_test.go",
		line: 'src := "x := 1 //nolint:errcheck"',
	},
	{
		adapter: pythonAdapter,
		file: "tests/test_a.py",
		line: 'SAMPLE = "import os  # noqa: F401"',
	},
];

for (const { adapter, file, line } of literals) {
	test(`${adapter.language} no-lint-ignores: ${JSON.stringify(line)} is a string, not a suppression`, async () => {
		const body = `${Array.from({ length: 12 }, () => line).join("\n")}\n`;
		expect(await run(adapter, "no-lint-ignores", { [file]: body })).toMatchObject({ pass: true });
	});
}

test("python no-lint-ignores: apostrophes in a comment do not hide its directive", async () => {
	const line = "x = f()  # don't do this  # type: ignore  # it won't";
	const body = `${Array.from({ length: 12 }, () => line).join("\n")}\n`;
	expect(await run(pythonAdapter, "no-lint-ignores", { "app/a.py": body })).toMatchObject({ pass: false });
});

test("typescript no-lint-ignores: a JSDoc-style block suppression counts", async () => {
	const body = `${Array.from({ length: 12 }, () => "/** eslint-disable no-console */").join("\n")}\n`;
	expect(await run(typescriptAdapter, "no-lint-ignores", { "src/a.ts": body })).toMatchObject({ pass: false });
});

test("npm-scripts: pattern and variable rules are targets", async () => {
	const rules = "%.o: %.c\n\tcc -c $<\n$(BIN): $(OBJS)\n\tcc -o $@ $^\n";
	expect(await run(goAdapter, "npm-scripts", { Makefile: rules })).toMatchObject({
		pass: true,
		details: "2 Makefile targets",
	});
});

test("npm-scripts: a GNU ::= or :::= assignment is not a target; a multi-target line is", async () => {
	expect(await run(goAdapter, "npm-scripts", { Makefile: "A:::=b\nB ::= c\n" })).toMatchObject({ pass: false });
	expect(
		await run(goAdapter, "npm-scripts", {
			Makefile: "build test: deps\n\tgo test\n",
		}),
	).toMatchObject({ pass: true, details: "1 Makefile targets" });
});

test("npm-scripts: a long non-rule line does not stall Makefile scanning", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-makefile-"));
	try {
		await Bun.write(join(directory, "Makefile"), `A${" ".repeat(100_000)}\nbuild:\n\tgo build\n`);
		const child = Bun.spawn(
			[
				process.execPath,
				"--eval",
				"import { findTaskRunner } from './lib/adapters/base.ts'; console.log(JSON.stringify(await findTaskRunner(process.argv[1])))",
				directory,
			],
			{
				cwd: join(import.meta.dir, "../.."),
				stdout: "pipe",
				stderr: "pipe",
				timeout: 3_000,
			},
		);
		expect(await child.exited).toBe(0);
		expect(JSON.parse(await new Response(child.stdout).text())).toMatchObject({
			pass: true,
			details: "1 Makefile targets",
		});
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
});

test("typescript reproducible-builds accepts bun.lock and tests-exist skips vendored dirs", async () => {
	expect(
		(
			await run(typescriptAdapter, "reproducible-builds", {
				"bun.lock": "{}\n",
			})
		).pass,
	).toBe(true);
	expect((await run(typescriptAdapter, "test-coverage", { ".c8rc.json": "{}\n" })).pass).toBe(true);
	expect(
		(
			await run(typescriptAdapter, "tests-exist", {
				"node_modules/pkg/a.test.ts": "test\n",
			})
		).pass,
	).toBe(false);
	expect((await run(typescriptAdapter, "tests-exist", { "src/a.test.ts": "test\n" })).pass).toBe(true);
});

test("go and python console-logs-minimal exclude test files and migrated rust/java checks ignore vendored code", async () => {
	const goPrints = Array.from({ length: 25 }, () => "fmt.Println(1)").join("\n");
	expect(
		(
			await run(goAdapter, "console-logs-minimal", {
				"pkg/a_test.go": goPrints,
			})
		).pass,
	).toBe(true);
	expect((await run(goAdapter, "console-logs-minimal", { "pkg/a.go": goPrints })).pass).toBe(false);

	const pyPrints = Array.from({ length: 25 }, () => "print(1)").join("\n");
	expect(
		(
			await run(pythonAdapter, "console-logs-minimal", {
				"tests/test_a.py": pyPrints,
				"a_test.py": pyPrints,
			})
		).pass,
	).toBe(true);
	expect((await run(pythonAdapter, "console-logs-minimal", { "app/a.py": pyPrints })).pass).toBe(false);

	const rustUnsafe = Array.from({ length: 6 }, () => "unsafe {}").join("\n");
	expect((await run(rustAdapter, "no-unsafe-types", { "target/gen.rs": rustUnsafe })).pass).toBe(true);
	expect((await run(rustAdapter, "no-unsafe-types", { "src/lib.rs": rustUnsafe })).pass).toBe(false);
	expect(
		(
			await run(rustAdapter, "tests-exist", {
				"src/lib.rs": "#[test]\nfn ok() {}\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				".github/workflows/ci.yml": "jobs:\n  test:\n    steps:\n      - run: cargo test\n",
			})
		).pass,
	).toBe(true);

	const javaUnsafe = Array.from({ length: 6 }, () => "import sun.misc.Unsafe;").join("\n");
	expect(
		(
			await run(javaAdapter, "no-unsafe-types", {
				"build/Gen.java": javaUnsafe,
			})
		).pass,
	).toBe(true);
	expect((await run(javaAdapter, "no-unsafe-types", { "src/Main.java": javaUnsafe })).pass).toBe(false);
	expect(
		(
			await run(javaAdapter, "integration-tests", {
				"src/AppIT.java": "class AppIT {}\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				".github/workflows/ci.yml": "jobs:\n  test:\n    steps:\n      - run: ./gradlew check test\n",
			})
		).pass,
	).toBe(true);
});

test("rust and java parity runners detect configured libraries and tasks", async () => {
	expect(
		(
			await run(goAdapter, "integration-tests", {
				WORKSPACE: "",
				"pkg/api/BUILD.bazel": "go_test(name = 'api_test')\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(goAdapter, "integration-tests", {
				WORKSPACE: "",
				"vendor/BUILD.bazel": "go_test(name = 'vendored_test')\n",
			})
		).pass,
	).toBe(false);

	const rustCargo =
		'[package]\nname="app"\nversion="0.1.0"\n[dependencies]\njsonwebtoken="9"\naudit-log="1"\nstatsig="1"\ntestcontainers="0.20"\n';
	expect((await run(rustAdapter, "auth-implementation", { "Cargo.toml": rustCargo })).pass).toBe(true);
	expect((await run(rustAdapter, "audit-logging", { "Cargo.toml": rustCargo })).pass).toBe(true);
	expect((await run(rustAdapter, "ab-testing", { "Cargo.toml": rustCargo })).pass).toBe(true);
	expect((await run(rustAdapter, "test-isolation", { "Cargo.toml": rustCargo })).tool).toBe("testcontainers");
	expect((await run(rustAdapter, "test-isolation", { "Cargo.toml": "" })).skipped).toBe(true);
	expect(
		(
			await run(rustAdapter, "common-aliases", {
				Makefile: "build:\n\ttrue\ntest:\n\ttrue\nlint:\n\ttrue\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "on: push\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - name: cargo test\n  - uses: actions/checkout@v4\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cargo --locked clippy\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "common-aliases", {
				Makefile: `build:\n\ttrue\ntest:\n\ttrue\nlint:\n\ttrue\n#${"x".repeat(1024 * 1024 + 100)}\n`,
			})
		).pass,
	).toBe(false);

	const pom =
		"<project><dependencies><dependency><artifactId>spring-security-core</artifactId></dependency><dependency><artifactId>hibernate-envers</artifactId></dependency><dependency><artifactId>growthbook</artifactId></dependency><dependency><artifactId>mockito-core</artifactId></dependency></dependencies></project>";
	expect((await run(javaAdapter, "auth-implementation", { "pom.xml": pom })).pass).toBe(true);
	expect((await run(javaAdapter, "audit-logging", { "pom.xml": pom })).pass).toBe(true);
	expect((await run(javaAdapter, "ab-testing", { "pom.xml": pom })).pass).toBe(true);
	expect((await run(javaAdapter, "test-isolation", { "pom.xml": pom })).tool).toBe("mockito");
	expect((await run(javaAdapter, "test-isolation", { "pom.xml": "" })).skipped).toBe(true);
	expect((await run(javaAdapter, "common-aliases", { "pom.xml": pom })).pass).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "on: push\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      # mvn test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - name: gradle build\n  - run: ./gradlew build\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn -B clean verify\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: ./mvnw test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew check\n",
			})
		).pass,
	).toBe(true);

	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - name: cargo test\n  - uses: actions/checkout@v4\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test --no-run\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: echo "a; cargo test ; b"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: echo "a; cargo test ; b"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: FOO="a b" cargo test\n',
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: "cargo test" # x\n',
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: >\n      echo\n      cargo test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: |\n      echo "hello\n      cargo test\n      world"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - env:\n      run: cargo test\n    run: echo ok\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      # comment\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo build --bin test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo build --bin test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo help test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo help test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test --help\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo +nightly --locked test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo nextest run\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      mvn \\\n        -B clean \\\n        verify\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn --help verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn -DskipTests=TRUE verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew check --dry-run\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cat <<'EOF'\n      cargo test\n      EOF\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml":
					"steps:\n  - run: |\n      cat <<-EOF\n      \tcargo test\n      \tEOF\n      cargo clippy\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml":
					"steps:\n  - run: |\n      cat <<-EOF\n      \tcargo test\n      \tEOF\n      cargo clippy\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: echo hello\u2028cargo test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: echo hello\rcargo test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: cat <<< "cargo test"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "- steps:\n    - run: cargo test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test -- --list\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test -- --nocapture\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn --define skipTests=true verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn -D skipTests=true verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn verify --define=skipTests=TRUE\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn -D skipTests=false verify\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew help --task test\n",
			})
		).pass,
	).toBe(false);
	for (const badMake of [
		"make --recon test",
		"make --question test",
		"make --version test",
		"make -nk test",
		"make -f test",
		"make TARGET=test",
	]) {
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					Makefile: "test:\n\ttrue\n",
					".github/workflows/ci.yml": `steps:\n  - run: ${badMake}\n`,
				})
			).pass,
		).toBe(false);
		expect(
			(
				await run(javaAdapter, "ci-tasks-aligned", {
					"pom.xml": pom,
					Makefile: "test:\n\ttrue\n",
					".github/workflows/ci.yml": `steps:\n  - run: ${badMake}\n`,
				})
			).pass,
		).toBe(false);
	}
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				Makefile: "test:\n\ttrue\n",
				".github/workflows/ci.yml": "steps:\n  - run: make -j 4 test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				Makefile: "test:\n\ttrue\n",
				".github/workflows/ci.yml": "steps:\n  - run: make -C sub test\n",
			})
		).pass,
	).toBe(true);
	for (const badJust of ["just --list test", "just --dry-run test"]) {
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					justfile: "test:\n\ttrue\n",
					".github/workflows/ci.yml": `steps:\n  - run: ${badJust}\n`,
				})
			).pass,
		).toBe(false);
	}
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				justfile: "test:\n\ttrue\n",
				".github/workflows/ci.yml": "steps:\n  - run: just test\n",
			})
		).pass,
	).toBe(true);
	for (const badRedir of ["cargo <<< test", "cargo > test"]) {
		expect(
			(
				await run(rustAdapter, "ci-runs-tests", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: ${badRedir}\n`,
				})
			).pass,
		).toBe(false);
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: ${badRedir}\n`,
				})
			).pass,
		).toBe(false);
	}
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: cargo test <<< "input"\n',
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": 'steps:\n  - run: cargo test <<< "input"\n',
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn test 2>&1\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      echo $((1 << 2))\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      echo $((1 << 2))\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: (( 1 << 2 )) && cargo test\n",
			})
		).pass,
	).toBe(true);
	for (const badHeredoc of ["cat <<''\ncargo test\n\n", "cat <<EOF\nhello \\\nEOF\ncargo test\nEOF\n"]) {
		expect(
			(
				await run(rustAdapter, "ci-runs-tests", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: |\n${badHeredoc
						.split("\n")
						.map((l) => `      ${l}`)
						.join("\n")}\n`,
				})
			).pass,
		).toBe(false);
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: |\n${badHeredoc
						.split("\n")
						.map((l) => `      ${l}`)
						.join("\n")}\n`,
				})
			).pass,
		).toBe(false);
	}
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cat <<''\n      ignored\n\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml":
					"steps:\n  - run: |\n      cat <<'EOF'\n      hello \\\n      EOF\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	for (const libtestHelp of ["cargo test -- --help", "cargo test -- -h"]) {
		expect(
			(
				await run(rustAdapter, "ci-runs-tests", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: ${libtestHelp}\n`,
				})
			).pass,
		).toBe(false);
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: ${libtestHelp}\n`,
				})
			).pass,
		).toBe(false);
	}
	for (const continuedRedir of ["cargo > \\\n  test", "cargo <<< \\\n  test"]) {
		const indented = continuedRedir
			.split("\n")
			.map((l) => `      ${l}`)
			.join("\n");
		expect(
			(
				await run(rustAdapter, "ci-runs-tests", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: |\n${indented}\n`,
				})
			).pass,
		).toBe(false);
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: |\n${indented}\n`,
				})
			).pass,
		).toBe(false);
	}
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cargo > foo\\\n      bar test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cargo > foo\\\n      bar test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test <<<foo#bar --help\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test <<<foo#bar --help\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test <<<foo#bar -- --nocapture\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: cargo test <<<foo#bar -- --nocapture\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cat <<EOF\n      EO\\\n      F\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": "steps:\n  - run: |\n      cat <<EOF\n      EO\\\n      F\n      cargo test\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml":
					"steps:\n  - run: |\n      cat <<'EOF'\n      EO\\\n      F\n      cargo test\n      EOF\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-tasks-aligned", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml":
					"steps:\n  - run: |\n      cat <<'EOF'\n      EO\\\n      F\n      cargo test\n      EOF\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": 'steps:\n  - run: echo "help && mvn test && more"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-tasks-aligned", {
				"pom.xml": pom,
				".github/workflows/ci.yml": 'steps:\n  - run: echo "help && mvn test && more"\n',
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: | # tests\n      mvn -B clean verify\n",
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew check\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"pom.xml": pom,
				".github/workflows/ci.yml": "steps:\n  - run: mvn -DskipTests verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: mvn verify\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew assemble -x test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew check -x test\n",
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "plugins { id 'java' }\n",
				".github/workflows/ci.yml": "steps:\n  - run: ./gradlew build -x test\n",
			})
		).pass,
	).toBe(false);

	// Adversarial large whitespace-heavy and embedded line-separator inputs must complete quickly (no quadratic backtracking).
	const start = Date.now();
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "",
				".github/workflows/ci.yml": `steps:\n  - run: gradlew ${"a ".repeat(60000)}\n`,
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "",
				".github/workflows/ci.yml": `steps:\n  - run: gradlew ${"a ".repeat(2000)} test\n`,
			})
		).pass,
	).toBe(true);
	expect(
		(
			await run(rustAdapter, "common-aliases", {
				Makefile: `${" ".repeat(40000)}notarget\n`,
			})
		).pass,
	).toBe(false);
	expect(Date.now() - start).toBeLessThan(1000);

	const c10Start = Date.now();
	expect(
		(
			await run(javaAdapter, "ci-runs-tests", {
				"build.gradle": "",
				".github/workflows/ci.yml": `steps:\n  - run: ${" #".repeat(80000)}\r  - run: ${" ".repeat(160000)}\u2028\n`,
			})
		).pass,
	).toBe(false);
	expect(Date.now() - c10Start).toBeLessThan(500);

	// Round 9-11 (B15-B24): unified POSIX/Bash lexer regressions (both Rust CI checks).
	const r9Cases: readonly [string, boolean][] = [
		// B15: strip leading tabs from assembled logical line in <<- heredocs
		["cat <<-EOF\n\tEO\\\n\tF\ncargo test\nEOF\n", false],
		["cat <<-EOF\n\t\tEO\\\nF\ncargo test\n", true],
		["cat <<-EOF\n\\\n\tEOF\ncargo test\n", true],
		["cat <<-EOF\n\t\\\nEOF\ncargo test\n", true],
		["cat <<-''\n\t\t\ncargo test\n", true],
		// B16: recognize operators split by unquoted line continuations
		["cat <\\\n<EOF\ncargo test\nEOF\n", false],
		["cat <\\\n<\\\n-EOF\n\tcargo test\n\tEOF\n", false],
		["cargo <\\\n<\\\n<test\n", false],
		["echo ok &\\\n& cargo test\n", true],
		// B17: preserve literal backslashes inside double quotes per POSIX 2.2.3
		['cat <<"E\\#OF"\nE#OF\ncargo test\nE\\#OF\n', false],
		['cat <<"E\\$OF"\nE$OF\ncargo test\n', true],
		['cargo "te\\st"\n', false],
		// B18: balanced parameter, command, backtick, ANSI-C, and process-substitution boundaries
		[`cargo test <<<${"$"}{v:-foo #bar} --help\n`, false],
		[`cargo test <<<${"$"}{v:-foo --help bar}\n`, true],
		[`cargo test <<<${"$"}{v:-${"$"}{w:-foo #bar}} --help\n`, false],
		[`cargo test <<<"${"$"}{v:-'a}b'}" --help\n`, false],
		['cargo test <<<$(echo "foo)bar") --help\n', false],
		["cargo test <<<$(case x in a) echo hi;; esac) --help\n", false],
		["cargo test <<<`echo foo bar` --help\n", false],
		["cargo test <<<$'foo\\' #bar' --help\n", false],
		["cargo test < <(echo foo --help)\n", true],
		[`echo ${"$"}{v:-a; cargo test}\n`, false],
		// B19: redirection operands stop at closing paren; subshells & array assignments
		["cargo test <<<$(echo hi 2>&1) --help\n", false],
		["version=$(rustc --version 2>&1)\ncargo test\n", true],
		["cargo test <<<$(echo hi >/dev/null) --help\n", false],
		["cargo test <<<$(cat <<<foo) --help\n", false],
		["(cargo test)\n", true],
		["(cargo test --help)\n", false],
		["arr=(cargo test)\n", false],
		["arr+=(cargo test)\n", false],
		["local arr=(cargo test)\n", false],
		// B20 & B22: process substitutions stay part of the surrounding word (incl. inside $(...))
		["cargo test<(echo x)\n", false],
		["cargo test>(cat)\n", false],
		["cargo test <<< <(echo hi)#bar --help\n", false],
		["cargo test <(echo hi)#bar --help\n", false],
		["cargo test <<<$(echo a <(echo hi)#bar) --help\n", false],
		["cat <<EOF<(echo x)\nEOF\ncargo test\nEOF<(echo x)\n", false],
		// B23: strip continuations in heredoc delimiter expansions (keep single-quoted literal)
		["cat <<EOF<\\\n(echo x)\nEOF<(echo x)\ncargo test\n", true],
		["cat <<EOF<(echo \\\nx)\nEOF<(echo x)\ncargo test\n", true],
		[`cat <<$\\${"\n"}{EOF}\n${"$"}{EOF}\ncargo test\n`, true],
		[`cat <<${"$"}{v:-a\\\nb}\n${"$"}{v:-ab}\ncargo test\n`, true],
		["cat <<`echo \\\nx`\n`echo x`\ncargo test\n", true],
		["cat <<EOF<(echo 'a\\\nb')\nEOF<(echo 'ab')\ncargo test\n", false],
		// B24: array literals do not activate shell case parsing
		["args=(case x in)\ncargo test\n", true],
		["args+=(case x in)\ncargo test\n", true],
		["args=(\n  # comment )\n  case x in\n)\ncargo test\n", true],
		["args=(foo#bar)\ncargo test\n", true],
		["cargo test <<<$(args=(\ncase x in\n)) --help\n", false],
	];
	for (const [script, expected] of r9Cases) {
		const block = script
			.split("\n")
			.map((l) => `      ${l}`)
			.join("\n");
		const files = {
			"Cargo.toml": rustCargo,
			".github/workflows/ci.yml": `steps:\n  - run: |\n${block}\n`,
		};
		expect((await run(rustAdapter, "ci-runs-tests", files)).pass).toBe(expected);
		expect((await run(rustAdapter, "ci-tasks-aligned", files)).pass).toBe(expected);
	}
	// B21: standalone CR preserved in words (only CRLF acts as a line terminator)
	for (const [yamlRun, expected] of [
		['"cargo\\rtest"', false],
		['"cargo test\\r--help"', false],
		['"cargo test\\r\\ncargo clippy"', true],
	] as const) {
		const files = {
			"Cargo.toml": rustCargo,
			".github/workflows/ci.yml": `steps:\n  - run: ${yamlRun}\n`,
		};
		expect((await run(rustAdapter, "ci-runs-tests", files)).pass).toBe(expected);
		expect((await run(rustAdapter, "ci-tasks-aligned", files)).pass).toBe(expected);
	}

	// Adversarial linear-time and zero-stack-overflow probe (~160 KiB nested param, split '<', tab flood).
	const r9PerfStart = Date.now();
	const deepParam = `${"${a:-".repeat(20000)}${"}".repeat(20000)}`;
	const splitLtFlood = `${"<\\\n".repeat(53000)}test`
		.split("\n")
		.map((l) => `      ${l}`)
		.join("\n");
	const tabHeredocFlood = `cat <<-EOF\n${"\t".repeat(160000)}EOF\ncargo test\n`;
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": `steps:\n  - run: echo ${deepParam}\n  - run: |\n${splitLtFlood}\n`,
			})
		).pass,
	).toBe(false);
	expect(
		(
			await run(rustAdapter, "ci-runs-tests", {
				"Cargo.toml": rustCargo,
				".github/workflows/ci.yml": `steps:\n  - run: |\n${tabHeredocFlood
					.split("\n")
					.map((l) => `      ${l}`)
					.join("\n")}\n`,
			})
		).pass,
	).toBe(true);
	expect(Date.now() - r9PerfStart).toBeLessThan(1000);

	// Round 12 (B25): clustered short CLI flags across Cargo, Gradle, and Maven.
	for (const [cmd, expected] of [
		["cargo test -qh", false],
		["cargo test -vh", false],
		["cargo test -rh", false],
		["cargo -qh test", false],
		["cargo -qV test", false],
		["cargo test -p -h", false],
		["cargo test -- -qh", false],
		["cargo test -q", true],
		["cargo test -phello", true],
		["cargo test -qphello", true],
		["cargo test -Fhelp", true],
		["cargo -Ch test", true],
		["cargo test -- -q", true],
	] as const) {
		const files = {
			"Cargo.toml": rustCargo,
			".github/workflows/ci.yml": `steps:\n  - run: ${cmd}\n`,
		};
		expect((await run(rustAdapter, "ci-runs-tests", files)).pass).toBe(expected);
		expect((await run(rustAdapter, "ci-tasks-aligned", files)).pass).toBe(expected);
	}
	for (const badClippy of ["cargo clippy -qh", "cargo clippy --version"]) {
		expect(
			(
				await run(rustAdapter, "ci-tasks-aligned", {
					"Cargo.toml": rustCargo,
					".github/workflows/ci.yml": `steps:\n  - run: ${badClippy}\n`,
				})
			).pass,
		).toBe(false);
	}
	for (const [cmd, expected] of [
		["./gradlew -qh check", false],
		["./gradlew -qm check", false],
		["./gradlew -qv check", false],
		["./gradlew -Phelp=1 check", true],
		["./gradlew -V check", true],
		// B26: task-value options and flags remain parsed after '--'
		["./gradlew -- help --task test", false],
		["./gradlew -- tasks --group test", false],
		["./gradlew -- test", true],
		["./gradlew -- check", true],
		["./gradlew -- test --tests FooTest", true],
		// B28: documented built-in and init option operands do not receive task credit
		["./gradlew --include-build check tasks", false],
		["./gradlew --include-build=check tasks", false],
		["./gradlew -- init --type basic --into sample --project-name check --use-defaults", false],
		["./gradlew --task-graph test", false],
		// B29: --no-test-dry-run preserves execution credit
		["./gradlew test --no-test-dry-run", true],
		["./gradlew test --test-dry-run --no-test-dry-run", true],
		// B30: --types on tasks is boolean (must not swallow the following task)
		["./gradlew tasks --types test", true],
		["./gradlew -- tasks --types check", true],
		["./gradlew tasks --groups test", false],
		["./gradlew tasks --groups=test check", true],
		// B31: --test-dry-run is scoped to the preceding task
		["./gradlew :a:test :b:test --test-dry-run", true],
		["./gradlew :a:test --test-dry-run :b:test", true],
		["./gradlew -- :a:test :b:test --test-dry-run", true],
		["./gradlew --test-dry-run test", false],
		["./gradlew :a:test :b:test -x :b:test", true],
		// B32: JavaExec --args and other Gradle 9.9.4 task value options
		["./gradlew run --args test", false],
		["./gradlew -- run --args check", false],
		["./gradlew run --args=test", false],
		["./gradlew run --args foo test", true],
		["./gradlew outgoingVariants --variant test", false],
		["./gradlew updateDaemonJvm --jvm-vendor test", false],
		// B35-B37: scoped task canonicalization, exact child exclusion, and companion check dry-run controls
		["./gradlew :a:check -x :a:child:test", true],
		["./gradlew :a:check -x :a:child:check", true],
		["./gradlew :a:check :b:test --test-dry-run", true],
		["./gradlew :a:test --test-dry-run a:test --no-test-dry-run", true],
		["./gradlew test --test-dry-run :a:test --no-test-dry-run :a:check", true],
		// B40: root :test and unqualified test overlap controls
		["./gradlew test :test --test-dry-run --no-test-dry-run", true],
		["./gradlew :test --test-dry-run test --no-test-dry-run", true],
		["./gradlew test --test-dry-run :test --no-test-dry-run", true],
		["./gradlew test :test --test-dry-run :a:test", true],
	] as const) {
		const files = {
			"build.gradle": "plugins { id 'java' }\n",
			".github/workflows/ci.yml": `steps:\n  - run: ${cmd}\n`,
		};
		expect((await run(javaAdapter, "ci-runs-tests", files)).pass).toBe(expected);
		expect((await run(javaAdapter, "ci-tasks-aligned", files)).pass).toBe(expected);
	}
	for (const badGradleExcl of [
		"./gradlew -xtest check",
		"./gradlew -qx test check",
		// B27: short exclusion with '=' sign
		"./gradlew -x=test check",
		"./gradlew -qx=test check",
		"./gradlew -x=:sub:test check",
		// B29 & B31: simulated test runs
		"./gradlew test --test-dry-run",
		"./gradlew -- test --tests FooTest --test-dry-run",
		"./gradlew :a:test --test-dry-run :b:test --test-dry-run",
		"./gradlew test --test-dry-run test",
		"./gradlew test --no-test-dry-run --test-dry-run",
		"./gradlew :a:test --test-dry-run :b:test -x :b:test",
		// B35-B37: task alias canonicalization, exact scoped exclusions, and lifecycle check coupling
		"./gradlew :a:test a:test --test-dry-run",
		"./gradlew a:test --test-dry-run :a:test",
		"./gradlew :a:check -x :a:test",
		"./gradlew :a:check -x a:test",
		"./gradlew :a:test --test-dry-run :a:check",
		"./gradlew :a:check :a:test --test-dry-run",
		"./gradlew :a:check a:test --test-dry-run",
		"./gradlew test --test-dry-run check",
		"./gradlew check test --test-dry-run",
		"./gradlew :test --test-dry-run :check",
		"./gradlew :a:test test --test-dry-run",
		// B40: root :test and unqualified test overlap
		"./gradlew test :test --test-dry-run",
		"./gradlew :test --test-dry-run test",
		"./gradlew test :test --test-dry-run :check",
	]) {
		expect(
			(
				await run(javaAdapter, "ci-runs-tests", {
					"build.gradle": "plugins { id 'java' }\n",
					".github/workflows/ci.yml": `steps:\n  - run: ${badGradleExcl}\n`,
				})
			).pass,
		).toBe(false);
	}
	for (const [cmd, expected] of [
		["mvn -qh verify", false],
		["mvn -Bh verify", false],
		["mvn -Bv verify", false],
		["mvn -fhelp/pom.xml verify", true],
		["mvn -Phelp verify", true],
		["mvn -V verify", true],
		["mvn --color test help:effective-pom", false],
		// B33: Maven 4 value options (separated and '=' attached)
		["mvn --install-toolchains test validate", false],
		["mvn --install-toolchains=test validate", false],
		["mvn --install-toolchains /tmp/tc.xml verify", true],
		["mvn --install-toolchains=/tmp/tc.xml verify", true],
		["mvn -it test validate", false],
		["mvn -fos test validate", false],
		["mvn --fail-on-severity=WARN verify", true],
		["mvn -sadp test validate", false],
		["mvn -af test validate", false],
		// B34: early-exit Maven options with '=' attached, launcher redirects, '--', last-flag-wins -D
		["mvn --encrypt-password=demo verify", false],
		["mvn --encrypt-master-password=demo verify", false],
		["mvn -ep=demo verify", false],
		["mvn -emp=demo verify", false],
		["mvn --enc verify", false],
		["mvn -- verify", true],
		["mvn -DskipTests=true -DskipTests=false verify", true],
		// B38 & B39: case-sensitive Maven property names and unsupported legacy local repository flag
		["mvn -Dskiptests=true test", true],
		["mvn -llr verify", false],
		["mvn --legacy-local-repository verify", false],
		// B41: Java String.trim() strips <= U+0020 only (NBSP stays part of key)
		['mvn "-DskipTests\u00a0=true" test', true],
		['mvn -DskipTests=true "-DskipTests =false" test', true],
		// B42: Maven 3.10.0 / 4.x update-policy value flags, --list-aliases, and -UM/-UA
		["mvn --artifacts-update-policy test validate", false],
		["mvn --metadata-update-policy verify validate", false],
		["mvn --artifacts-update-policy compile validate", false],
		["mvn --metadata-update-policy package validate", false],
		["mvn --artifacts-update-policy=test validate", false],
		["mvn --metadata-update-policy=verify validate", false],
		["mvn --artifacts-update-policy daily validate", false],
		["mvn --artifacts-update-policy daily verify", true],
		["mvn --metadata-update-policy daily verify", true],
		["mvn --metadata-update-policy=daily verify", true],
		["mvn --list-aliases verify", false],
		["mvn --val verify", false],
		["mvn -UM -UA verify", true],
	] as const) {
		const files = {
			"pom.xml": pom,
			".github/workflows/ci.yml": `steps:\n  - run: ${cmd}\n`,
		};
		expect((await run(javaAdapter, "ci-runs-tests", files)).pass).toBe(expected);
		expect((await run(javaAdapter, "ci-tasks-aligned", files)).pass).toBe(expected);
	}
	for (const badMavenSkip of [
		"mvn -BDskipTests=true verify",
		"mvn -DskipTests=true -Dskiptests=false test",
		"mvn -Dmaven.test.skip=true -DMAVEN.TEST.SKIP=false test",
		'mvn "-DskipTests =true" test',
		'mvn -DskipTests=true "-DskipTests\u00a0=false" test',
		'mvn "-D\tskipTests\t=true" test',
		"mvn --metadata-update-policy daily -DskipTests test",
	]) {
		const files = {
			"pom.xml": pom,
			".github/workflows/ci.yml": `steps:\n  - run: ${badMavenSkip}\n`,
		};
		expect((await run(javaAdapter, "ci-runs-tests", files)).pass).toBe(false);
		expect((await run(javaAdapter, "ci-tasks-aligned", files)).pass).toBe(true);
	}
});

function elapsedCpuMs(start: NodeJS.CpuUsage): number {
	const delta = process.cpuUsage(start);
	return (delta.user + delta.system) / 1000;
}

test("Q1: repeated YAML aliases and mapping merges stay linear and preserve matches", async () => {
	const bigEcho = `echo ${"a".repeat(32000)}`;
	const aliasSteps = Array.from({ length: 8000 }, () => "  - run: *s").join("\n");
	const negAlias = `steps:\n  - run: &s "${bigEcho}"\n${aliasSteps}\n`;
	const posAlias = `${negAlias}  - run: cargo test\n`;
	const mergeSteps = Array.from({ length: 4000 }, () => "  - <<: *t").join("\n");
	const negMerge = `base: &t\n  run: "${bigEcho}"\nsteps:\n${mergeSteps}\n`;
	const posMerge = `${negMerge}  - run: cargo test\n`;
	const cargoToml = '[package]\nname = "demo"\nversion = "0.1.0"\n';

	for (const [yaml, expected] of [
		[negAlias, false],
		[posAlias, true],
		[negMerge, false],
		[posMerge, true],
	] as const) {
		const cpuStart = process.cpuUsage();
		const res = await run(rustAdapter, "ci-runs-tests", {
			"Cargo.toml": cargoToml,
			".github/workflows/ci.yml": yaml,
		});
		expect(res.pass).toBe(expected);
		expect(elapsedCpuMs(cpuStart)).toBeLessThan(2000);
	}
}, 30_000);

test("Q2b/Q2c: Gradle dry-run epochs and exclusion index stay linear and exact", async () => {
	const buildGradle = "plugins { id 'java' }\n";
	for (const [cmd, expected] of [
		["./gradlew :a:test --test-dry-run test --no-test-dry-run", true],
		["./gradlew test --test-dry-run :a:test --no-test-dry-run", true],
		["./gradlew :test --test-dry-run test --no-test-dry-run", true],
		["./gradlew check --test-dry-run test --no-test-dry-run", true],
		["./gradlew :a:test :a:check --no-test-dry-run test --test-dry-run", false],
		["./gradlew :a:check --no-test-dry-run test --test-dry-run", false],
		["./gradlew :a:test --no-test-dry-run :a:check test --test-dry-run", false],
	] as const) {
		const res = await run(javaAdapter, "ci-runs-tests", {
			"build.gradle": buildGradle,
			".github/workflows/ci.yml": `steps:\n  - run: ${cmd}\n`,
		});
		expect(res.pass).toBe(expected);
	}

	const tasks = Array.from({ length: 12000 }, (_, i) => `:m${i}:test`);
	const toggles = Array.from({ length: 8000 }, (_, i) =>
		i % 2 === 0 ? "test --test-dry-run" : "test --no-test-dry-run",
	);
	const q2bCmd = `./gradlew ${tasks.join(" ")} ${toggles.join(" ")}`;
	const exclAll = tasks.map((t) => `-x ${t}`);
	const q2cAll = `./gradlew ${tasks.join(" ")} ${exclAll.join(" ")}`;
	const q2cOne = `./gradlew ${tasks.join(" ")} ${exclAll.slice(0, -1).join(" ")}`;

	for (const [cmd, expected] of [
		[q2bCmd, true],
		[q2cAll, false],
		[q2cOne, true],
	] as const) {
		const cpuStart = process.cpuUsage();
		const res = await run(javaAdapter, "ci-runs-tests", {
			"build.gradle": buildGradle,
			".github/workflows/ci.yml": `steps:\n  - run: ${cmd}\n`,
		});
		expect(res.pass).toBe(expected);
		expect(elapsedCpuMs(cpuStart)).toBeLessThan(2000);
	}
}, 30_000);
