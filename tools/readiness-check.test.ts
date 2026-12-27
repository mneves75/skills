import { expect, test } from "bun:test";
import { chmod, mkdir, mkdtemp, rm, symlink } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { marked } from "marked";
import {
	goAdapter,
	javaAdapter,
	javascriptAdapter,
	pythonAdapter,
	rustAdapter,
	typescriptAdapter,
} from "./lib/adapters/index.js";
import type { CheckContext } from "./lib/check-registry.js";
import { scoreToLevel } from "./lib/scoring.js";

const LAUNCHER = join(import.meta.dir, "readiness-check.sh");
// The launcher finds `bun` on PATH: put the Bun that runs these tests first.
const PATH = `${dirname(process.execPath)}:${process.env["PATH"]}`;

for (const signal of ["SIGTERM", "SIGINT"] as const) {
	test(`checker ${signal} stops active command descendants before exiting`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-parent-"));
		const bin = join(directory, "bin");
		const pidFile = join(directory, "pids.json");
		const marker = join(directory, "finished");
		const worker = join(directory, "worker.ts");
		await mkdir(bin);
		await Bun.write(join(directory, "package.json"), '{"name":"signal-fixture"}');
		await Bun.write(join(directory, "tsconfig.json"), "{}");
		await Bun.write(join(directory, "biome.json"), "{}");
		await Bun.write(
			worker,
			`
			import { spawn } from "node:child_process";
			import { writeFileSync } from "node:fs";
			process.on("SIGTERM", () => {});
			process.on("SIGINT", () => {});
			const child = spawn(process.execPath, ["--eval", 'setInterval(() => {}, 1000)'], { stdio: "inherit" });
			writeFileSync(${JSON.stringify(pidFile)}, JSON.stringify([process.pid, child.pid]));
			setTimeout(() => writeFileSync(${JSON.stringify(marker)}, "outlived parent"), 1000);
			setInterval(() => {}, 1000);
		`,
		);
		await Bun.write(join(bin, "bunx"), `#!/bin/sh\nexec '${process.execPath}' '${worker}'\n`);
		await chmod(join(bin, "bunx"), 0o755);
		const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json"], {
			cwd: directory,
			env: { PATH: `${bin}:${PATH}`, HOME: directory },
			stdout: "ignore",
			stderr: "ignore",
		});
		let pids: number[] = [];
		try {
			const readyDeadline = Date.now() + 10000;
			while (!(await Bun.file(pidFile).exists()) && Date.now() < readyDeadline) {
				await Bun.sleep(10);
			}
			expect(await Bun.file(pidFile).exists()).toBe(true);
			pids = await Bun.file(pidFile).json();
			for (const pid of pids) process.kill(pid, 0);
			checker.kill(signal);
			const exited = await Promise.race([checker.exited, Bun.sleep(1000).then(() => "still running")]);
			expect(exited).not.toBe("still running");
			// SIGKILL is sent before exit, but delivery and reaping lag under heavy load.
			const isAlive = (pid: number) => {
				try {
					process.kill(pid, 0);
					return true;
				} catch {
					return false;
				}
			};
			const goneDeadline = Date.now() + 5000;
			while (pids.some(isAlive) && Date.now() < goneDeadline) await Bun.sleep(10);
			for (const pid of pids) expect(() => process.kill(pid, 0)).toThrow();
			await Bun.sleep(1100);
			expect(await Bun.file(marker).exists()).toBe(false);
		} finally {
			checker.kill("SIGKILL");
			await checker.exited;
			for (const pid of pids) {
				try {
					process.kill(pid, "SIGKILL");
				} catch {
					/* already exited */
				}
			}
			await rm(directory, { recursive: true, force: true });
		}
	}, 30000);
}

test("checker rejects invalid option values instead of passing a CI gate vacuously", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-options-"));
	await Bun.write(join(directory, "package.json"), '{"name":"options-fixture"}');
	const run = async (flag: string) => {
		const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", flag], {
			cwd: directory,
			env: { ...process.env, PATH },
			stdout: "ignore",
			stderr: "pipe",
		});
		const stderr = await new Response(checker.stderr).text();
		return { code: await checker.exited, stderr };
	};
	try {
		// Positive control: a valid gate the fixture cannot meet still fails with the gate's code.
		expect((await run("--min-level=5")).code).toBe(1);
		// A known language without an adapter is refused, naming the supported ones, instead of scoring nothing.
		const php = await run("--language=php");
		expect(php.code).toBe(2);
		for (const language of ["typescript", "javascript", "go", "python", "rust", "java"])
			expect(php.stderr).toContain(language);
		for (const flag of [
			"--min-level=L5",
			"--min-level=0",
			"--min-level=6",
			"--min-level=3x",
			"--scoring=bogus",
			"--scoring=",
			"--format=bogus",
			"--format=",
			"--language=cobol",
			"--language=unknown",
		]) {
			const { code, stderr } = await run(flag);
			expect({ flag, code }).toEqual({ flag, code: 2 });
			expect(stderr).toContain(flag.slice(2, flag.indexOf("=")));
		}
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

test("checker rejects unknown options, options without a value and stray arguments before assessing", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-arguments-"));
	await Bun.write(join(directory, "package.json"), '{"name":"arguments-fixture"}');
	const run = async (...extra: string[]) => {
		const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", ...extra], {
			cwd: directory,
			env: { ...process.env, PATH },
			stdout: "pipe",
			stderr: "pipe",
		});
		const [stdout, stderr] = await Promise.all([
			new Response(checker.stdout).text(),
			new Response(checker.stderr).text(),
		]);
		return { code: await checker.exited, stdout, stderr };
	};
	try {
		// Positive control: the space-separated value form still reaches the gate.
		expect((await run("--min-level", "5")).code).toBe(1);
		for (const extra of [
			["--min-levle=5"],
			["--min-level"],
			["-o"],
			["--min-level", "--verbose"],
			["stray"],
			["--bogus", "stray"],
		]) {
			const { code, stdout, stderr } = await run(...extra);
			expect({ extra, code }).toEqual({ extra, code: 2 });
			expect(stdout).not.toContain("Agent Readiness Check");
			for (const argument of extra.filter((arg) => arg !== "--verbose")) expect(stderr).toContain(argument);
		}
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

test("a single-app pillar's level follows the score printed beside it", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-levels-"));
	try {
		await Bun.write(
			join(directory, "package.json"),
			'{"name":"levels-fixture","scripts":{"build":"tsc","test":"bun test"}}',
		);
		await Bun.write(join(directory, "tsconfig.json"), '{"compilerOptions":{"strict":true}}');
		await Bun.write(join(directory, "README.md"), "# Fixture\n\nRun `bun run build`.\n");
		await Bun.write(join(directory, "src/index.ts"), "export const answer = 42;\n");
		const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json"], {
			cwd: directory,
			env: { ...process.env, PATH },
			stdout: "pipe",
			stderr: "ignore",
		});
		const stdout = await new Response(checker.stdout).text();
		expect(await checker.exited).toBe(0);
		const report = JSON.parse(stdout) as {
			apps: unknown[];
			pillars: { pillar: string; score: number; level: number }[];
		};
		expect(report.apps.length).toBe(1);
		const rows = report.pillars.map(({ pillar, score, level }) => ({
			pillar,
			score,
			level,
		}));
		expect(rows).toEqual(rows.map((row) => ({ ...row, level: scoreToLevel(row.score) })));
		// The fixture must exercise the middle levels, or the equality above proves nothing about L2-L4.
		expect(rows.some((row) => row.level > 1 && row.level < 5)).toBe(true);
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

for (const [language, files] of [
	[
		"rust",
		{
			"Cargo.toml": '[package]\nname = "fixture"\nversion = "0.1.0"\n',
			"src/main.rs": "fn main() {}\n",
		},
	],
	[
		"java",
		{
			"pom.xml": "<project><modelVersion>4.0.0</modelVersion></project>\n",
			"src/main/java/App.java": "class App {}\n",
		},
	],
] as const) {
	test(`${language}: a check with no ${language} runner is skipped and listed once, never a gap or a failure`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-stubs-"));
		try {
			for (const [file, content] of Object.entries(files)) await Bun.write(join(directory, file), content);
			const run = async (format: string) => {
				const { RUSTC_WRAPPER: _ignored, ...baseEnv } = process.env;
				const checker = Bun.spawn(
					[LAUNCHER, `--language=${language}`, "--skip-tests", "--skip-build", `--format=${format}`],
					{
						cwd: directory,
						env: { ...baseEnv, PATH },
						stdout: "pipe",
						stderr: "ignore",
					},
				);
				const stdout = await new Response(checker.stdout).text();
				expect(await checker.exited).toBe(0);
				return stdout;
			};
			type Result = {
				pass: boolean;
				skipped?: boolean;
				details?: string;
				check: { id: string; name: string };
			};
			const report = JSON.parse(await run("json")) as {
				pillars: { checks: Result[] }[];
				blockingGaps: Result[];
				warnings: Result[];
				passingChecks: Result[];
				notImplemented: {
					language: string;
					checks: { id: string; name: string }[];
				}[];
			};
			const results = report.pillars.flatMap((pillar) => pillar.checks);
			expect(results.filter((r) => r.details === "Override required").map((r) => r.check.id)).toEqual([]);
			const notImplemented = report.notImplemented.flatMap((entry) => entry.checks.map((check) => check.id));
			expect(report.notImplemented.map((entry) => entry.language)).toEqual([language]);
			expect(notImplemented).toContain("no-deprecated-deps");
			expect(new Set(notImplemented).size).toBe(notImplemented.length);
			for (const id of notImplemented) {
				expect(results.filter((r) => r.check.id === id).map((r) => r.skipped)).toEqual([true]);
				for (const list of [report.blockingGaps, report.warnings, report.passingChecks]) {
					expect(list.map((r) => r.check.id)).not.toContain(id);
				}
			}
			for (const format of ["md", "html"]) {
				const rendered = await run(format);
				expect(rendered.split(`Not implemented for ${language}`).length).toBe(2);
				expect(rendered).not.toContain("Override required");
			}
		} finally {
			await rm(directory, { recursive: true, force: true });
		}
	}, 60000);
}

test("checker keeps every = after the first in an option value and rejects an empty one", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-equals-"));
	await Bun.write(join(directory, "package.json"), '{"name":"equals-fixture"}');
	const run = async (...flags: string[]) => {
		const checker = Bun.spawn(
			[LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json", ...flags],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const stderr = await new Response(checker.stderr).text();
		return { code: await checker.exited, stderr };
	};
	try {
		expect((await run("--output=a=b")).code).toBe(0);
		expect(await Bun.file(join(directory, "a=b")).exists()).toBe(true);
		expect(await Bun.file(join(directory, "a")).exists()).toBe(false);
		for (const flags of [["--output="], ["-o="], ["--app="], ["--output", ""], ["-o", ""], ["--app", ""]]) {
			const { code, stderr } = await run(...flags);
			expect({ flags, code }).toEqual({ flags, code: 2 });
			expect(stderr).toContain(flags[0] ?? "");
		}
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

for (const [config, linter] of [
	["biome.json", "biome"],
	["eslint.config.js", "eslint"],
] as const) {
	test(`the ${linter} check never asks bunx to download a missing package`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-bunx-"));
		const bin = join(directory, "bin");
		const argv = join(directory, "argv.txt");
		try {
			await mkdir(bin);
			await Bun.write(join(directory, "package.json"), '{"name":"bunx-fixture"}');
			await Bun.write(join(directory, config), "{}");
			await Bun.write(join(bin, "bunx"), `#!/bin/sh\nprintf '%s\\n' "$*" >> '${argv}'\n`);
			await chmod(join(bin, "bunx"), 0o755);
			const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json"], {
				cwd: directory,
				env: { PATH: `${bin}:${PATH}`, HOME: directory },
				stdout: "ignore",
				stderr: "ignore",
			});
			await checker.exited;
			const calls = (await Bun.file(argv).text()).split("\n").filter((line) => line.includes(linter));
			expect(calls.length).toBeGreaterThan(0);
			for (const call of calls) expect(call.startsWith(`--no-install ${linter} `)).toBe(true);
		} finally {
			await rm(directory, { recursive: true, force: true });
		}
	}, 30000);
}

test("names from the assessed folder cannot add lines, Markdown or terminal codes to the output", async () => {
	const parent = await mkdtemp(join(tmpdir(), "readiness-names-"));
	const directory = join(parent, "repo\n## Forged repo\u001b[2K");
	const name = "web\n## Forged app\u001b[2K\u009b2K\u202e `x`` [x](https://example.com) <b> 👩\u200d💻";
	const run = async (...extra: string[]) => {
		const checker = Bun.spawn([LAUNCHER, "--skip-tests", "--skip-build", ...extra], {
			cwd: directory,
			env: { ...process.env, PATH },
			stdout: "pipe",
			stderr: "pipe",
		});
		const [stdout, stderr] = await Promise.all([
			new Response(checker.stdout).text(),
			new Response(checker.stderr).text(),
		]);
		return { code: await checker.exited, stdout, stderr };
	};
	try {
		await mkdir(join(directory, "apps", "web"), { recursive: true });
		await mkdir(join(directory, "apps", "api"), { recursive: true });
		await Bun.write(join(directory, "package.json"), '{"name":"root","workspaces":["apps/*"]}');
		await Bun.write(join(directory, "apps", "web", "package.json"), JSON.stringify({ name }));
		// A name that is not text falls back to the folder name.
		await Bun.write(join(directory, "apps", "api", "package.json"), '{"name":{"toString":1}}');

		const markdown = await run("--notes");
		expect(markdown.code).toBe(0);
		expect(markdown.stdout).toStartWith("# Agent Readiness Report");
		expect(markdown.stderr).toContain("Checking:");
		expect(markdown.stdout).toContain("Forged app");
		expect(markdown.stdout).toContain("Forged repo");
		const rendered = marked.parse(markdown.stdout, { async: false });
		expect(rendered).toContain("<code>api</code>");
		expect(rendered).toContain("`x`` [x](https://example.com) &lt;b&gt; 👩\u200d💻");
		expect(rendered).not.toContain('href="https://example.com');
		expect(markdown.stdout).not.toMatch(/^## Forged/m);
		const html = await run("--format=html");
		expect(html.code).toBe(0);
		expect(html.stdout.trimStart()).toMatch(/^<!doctype html>/i);
		expect(html.stdout).toContain("Forged app");
		expect(html.stdout).not.toContain("<b> 👩");
		expect(html.stdout).not.toMatch(/^## Forged/m);

		const json = await run("--format=json");
		expect(json.code).toBe(0);
		const names = JSON.parse(json.stdout).apps.map((entry: { app: { name: string } }) => entry.app.name);
		expect(names).toContain(name);
		expect(json.stderr).not.toMatch(/^## Forged/m);

		for (const text of [
			markdown.stdout,
			markdown.stderr,
			html.stdout.replaceAll("\t", ""),
			html.stderr,
			json.stdout,
			json.stderr,
		]) {
			expect(text.replaceAll(/[\n\u200d]/g, "")).not.toMatch(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/u);
		}
	} finally {
		await rm(parent, { recursive: true, force: true });
	}
}, 60000);

for (const flag of ["--static-only", "--no-exec"] as const) {
	test(`${flag} skips every subprocess check across all six language identifiers`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-static-"));
		const bin = join(directory, "bin");
		const marker = join(directory, "exec-marker");
		try {
			await mkdir(bin);
			for (const tool of ["bunx", "cargo", "mvn", "git", "go", "golangci-lint", "ruff", "pytest", "uv"]) {
				await Bun.write(join(bin, tool), `#!/bin/sh\necho ${tool} >> '${marker}'\nexit 1\n`);
				await chmod(join(bin, tool), 0o755);
			}
			await Bun.write(
				join(directory, "package.json"),
				'{"name":"static-fixture","scripts":{"build":"echo x","test":"echo y"}}',
			);
			await Bun.write(join(directory, "biome.json"), "{}");
			await Bun.write(join(directory, "go.mod"), "module example.com/static\n\ngo 1.24\n");
			await Bun.write(join(directory, "pyproject.toml"), '[project]\nname = "s"\n[tool.ruff]\n[build-system]\n');
			await Bun.write(join(directory, "uv.lock"), "");
			await Bun.write(join(directory, "Cargo.toml"), '[package]\nname = "s"\nversion = "0.1.0"\n');
			await Bun.write(join(directory, "build.gradle"), "plugins { id 'java' }\n");
			await Bun.write(join(directory, "gradlew"), `#!/bin/sh\necho gradlew >> '${marker}'\nexit 1\n`);
			await chmod(join(directory, "gradlew"), 0o755);
			await Bun.write(join(directory, "CLAUDE.md"), "# Fixture\n");

			for (const language of ["typescript", "javascript", "go", "python", "rust", "java"] as const) {
				const checker = Bun.spawn([LAUNCHER, `--language=${language}`, flag, "--format=json"], {
					cwd: directory,
					env: { PATH: `${bin}:${PATH}`, HOME: directory },
					stdout: "pipe",
					stderr: "pipe",
				});
				const stderr = await new Response(checker.stderr).text();
				expect({ language, code: await checker.exited, stderr }).toMatchObject({
					language,
					code: 0,
				});
			}
			expect(await Bun.file(marker).exists()).toBe(false);
		} finally {
			await rm(directory, { recursive: true, force: true });
		}
	}, 60000);
}

test("direct adapter calls honor staticOnly without skipBuild or skipTests", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-static-direct-"));
	try {
		await Bun.write(join(directory, "package.json"), '{"name":"d","scripts":{"build":"x","test":"y"}}');
		await Bun.write(join(directory, "biome.json"), "{}");
		await Bun.write(join(directory, "go.mod"), "module example.com/d\n\ngo 1.24\n");
		await Bun.write(join(directory, "pyproject.toml"), '[project]\nname = "d"\n[tool.ruff]\n[build-system]\n');
		await Bun.write(join(directory, "uv.lock"), "");
		await Bun.write(join(directory, "Cargo.toml"), '[package]\nname = "d"\nversion = "0.1.0"\n');
		await Bun.write(join(directory, "pom.xml"), "<project></project>");
		await Bun.write(join(directory, "CLAUDE.md"), "# Direct\n");

		const adapters = [typescriptAdapter, javascriptAdapter, goAdapter, pythonAdapter, rustAdapter, javaAdapter];
		const expectedChecks: Record<string, readonly string[]> = {
			typescript: ["zero-lint-errors", "build-succeeds", "tests-pass", "tests-fast", "claude-md-recent"],
			javascript: ["zero-lint-errors", "build-succeeds", "tests-pass", "tests-fast", "claude-md-recent"],
			go: ["zero-lint-errors", "build-succeeds", "tests-pass", "tests-fast", "claude-md-recent"],
			python: ["zero-lint-errors", "build-succeeds", "tests-pass", "tests-fast", "claude-md-recent"],
			rust: ["zero-lint-errors", "build-succeeds", "deps-installed", "tests-pass", "tests-fast", "claude-md-recent"],
			java: ["zero-lint-errors", "build-succeeds", "deps-installed", "tests-pass", "tests-fast", "claude-md-recent"],
		};
		for (const adapter of adapters) {
			const ctx: CheckContext = {
				app: {
					id: ".",
					name: "d",
					path: directory,
					relativePath: ".",
					type: "app",
					language: adapter.language,
					manifest: "package.json",
					manifestPath: join(directory, "package.json"),
					isRoot: true,
				},
				repoRoot: directory,
				options: { staticOnly: true },
			};
			for (const id of expectedChecks[adapter.language] ?? []) {
				const runner = adapter.getRunner(id);
				expect(runner).toBeDefined();
				if (!runner) throw new Error(`missing runner ${adapter.language}:${id}`);
				const result = await runner(ctx);
				expect({ language: adapter.language, id, skipped: result.skipped, details: result.details }).toMatchObject({
					language: adapter.language,
					id,
					skipped: true,
				});
			}
		}

		// Gradle npm-scripts must also honor staticOnly without invoking ./gradlew.
		const gradleDir = await mkdtemp(join(tmpdir(), "readiness-static-gradle-"));
		try {
			await Bun.write(join(gradleDir, "build.gradle"), "plugins { id 'java' }\n");
			await Bun.write(join(gradleDir, "gradlew"), "#!/bin/sh\nexit 99\n");
			await chmod(join(gradleDir, "gradlew"), 0o755);
			const gradleRunner = javaAdapter.getRunner("npm-scripts");
			expect(gradleRunner).toBeDefined();
			if (!gradleRunner) throw new Error("missing runner java:npm-scripts");
			const gradleResult = await gradleRunner({
				app: {
					id: ".",
					name: "g",
					path: gradleDir,
					relativePath: ".",
					type: "app",
					language: "java",
					manifest: "build.gradle",
					manifestPath: join(gradleDir, "build.gradle"),
					isRoot: true,
				},
				repoRoot: gradleDir,
				options: { staticOnly: true },
			});
			expect(gradleResult.pass).toBe(true);
			expect(gradleResult.tool).toBe("Gradle");
			expect(gradleResult.details).toContain("--static-only");
		} finally {
			await rm(gradleDir, { recursive: true, force: true });
		}
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
});

test("checker refuses symlink targets for --output, parent directory, and .readiness-notes", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-symlink-"));
	const externalParent = await mkdtemp(join(tmpdir(), "readiness-external-parent-"));
	const externalDir = await mkdtemp(join(tmpdir(), "readiness-external-"));
	const victim = join(directory, "victim.txt");
	const linkOut = join(directory, "out.json");
	const parentLink = join(directory, "reports");
	const dotdotLink = join(directory, "..weird");
	const extLink = join(externalParent, "linkdir");
	const notesLink = join(directory, ".readiness-notes");
	try {
		await Bun.write(join(directory, "package.json"), '{"name":"sym-fixture"}');
		await Bun.write(victim, "keep-me");
		await symlink(victim, linkOut);
		const outRun = Bun.spawn(
			[LAUNCHER, "--language=typescript", "--static-only", "--format=json", `--output=${linkOut}`],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const outErr = await new Response(outRun.stderr).text();
		expect(await outRun.exited).toBe(2);
		expect(outErr).toContain("symlink");
		expect(await Bun.file(victim).text()).toBe("keep-me");

		await symlink(externalDir, parentLink);
		const parentRun = Bun.spawn(
			[LAUNCHER, "--language=typescript", "--static-only", "--format=json", "--output=reports/out.json"],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const parentErr = await new Response(parentRun.stderr).text();
		expect(await parentRun.exited).toBe(2);
		expect(parentErr).toContain("symlink");
		expect(await Bun.file(join(externalDir, "out.json")).exists()).toBe(false);

		const parentDotDotRun = Bun.spawn(
			[LAUNCHER, "--language=typescript", "--static-only", "--format=json", "--output=reports/../dotdot-out.json"],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const parentDotDotErr = await new Response(parentDotDotRun.stderr).text();
		expect(await parentDotDotRun.exited).toBe(2);
		expect(parentDotDotErr).toContain("symlink");
		expect(await Bun.file(join(directory, "dotdot-out.json")).exists()).toBe(false);
		expect(await Bun.file(join(externalDir, "dotdot-out.json")).exists()).toBe(false);

		// Folder names starting with ".." and external nested ancestor symlinks must also be rejected.
		await symlink(externalDir, dotdotLink);
		const dotdotRun = Bun.spawn(
			[LAUNCHER, "--language=typescript", "--static-only", "--format=json", "--output=..weird/out.json"],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const dotdotErr = await new Response(dotdotRun.stderr).text();
		expect(await dotdotRun.exited).toBe(2);
		expect(dotdotErr).toContain("symlink");
		expect(await Bun.file(join(externalDir, "out.json")).exists()).toBe(false);

		await symlink(externalDir, extLink);
		await mkdir(join(externalDir, "sub"), { recursive: true });
		const extRun = Bun.spawn(
			[
				LAUNCHER,
				"--language=typescript",
				"--static-only",
				"--format=json",
				`--output=${join(extLink, "sub", "out.json")}`,
			],
			{
				cwd: directory,
				env: { ...process.env, PATH },
				stdout: "ignore",
				stderr: "pipe",
			},
		);
		const extErr = await new Response(extRun.stderr).text();
		expect(await extRun.exited).toBe(2);
		expect(extErr).toContain("symlink");
		expect(await Bun.file(join(externalDir, "sub", "out.json")).exists()).toBe(false);

		await symlink(directory, notesLink);
		const notesRun = Bun.spawn([LAUNCHER, "--language=typescript", "--static-only", "--notes", "--format=json"], {
			cwd: directory,
			env: { ...process.env, PATH },
			stdout: "ignore",
			stderr: "pipe",
		});
		const notesErr = await new Response(notesRun.stderr).text();
		expect(await notesRun.exited).toBe(2);
		expect(notesErr).toContain("symlink");
	} finally {
		await rm(directory, { recursive: true, force: true });
		await rm(externalParent, { recursive: true, force: true });
		await rm(externalDir, { recursive: true, force: true });
	}
}, 60000);
