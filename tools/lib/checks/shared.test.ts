import { expect, test } from "bun:test";
import { chmod, mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { CheckContext } from "../check-registry.js";
import { sharedChecks } from "./shared.js";

const cases = [
	{
		check: "claude-md-recent",
		language: "typescript",
		command: "git",
		output: String(Math.floor(Date.now() / 1000)),
	},
];

for (const scenario of cases) {
	for (const mode of ["slow", "fast", "fail"]) {
		test(`${scenario.check} (${scenario.language}) bounds ${scenario.command}: ${mode}`, async () => {
			const directory = await mkdtemp(join(tmpdir(), "readiness-shared-"));
			const bin = join(directory, "bin");
			const pidFile = join(directory, "pid");
			const marker = join(directory, "finished");
			await mkdir(bin);
			await mkdir(join(directory, ".github/workflows"), { recursive: true });
			await Bun.write(join(directory, "README.md"), "# Fixture");
			await Bun.write(
				join(bin, scenario.command),
				`#!/bin/sh
if [ -n "$READINESS_WARM" ]; then exit 0; fi
printf '%s' "$$" > '${pidFile}'
trap '' TERM
if [ '${mode}' = fail ]; then exit 7; fi
if [ '${mode}' = slow ]; then
  /bin/sleep 2.5
  printf finished > '${marker}'
fi
printf '%s\\n' '${scenario.output}'
`,
			);
			await chmod(join(bin, scenario.command), 0o755);
			// The first exec of a new file can cost more than the 150 ms budget on macOS; pay it here.
			Bun.spawnSync([join(bin, scenario.command)], {
				env: { READINESS_WARM: "1" },
			});
			const script = `
				import { sharedChecks } from ${JSON.stringify(new URL("./shared.ts", import.meta.url).pathname)};
				const start = performance.now();
				const result = await sharedChecks[${JSON.stringify(scenario.check)}]({
					app: { path: ${JSON.stringify(directory)}, language: ${JSON.stringify(scenario.language)} },
					repoRoot: ${JSON.stringify(directory)}, options: { timeout: 150 },
				});
				console.log(JSON.stringify({ result, elapsed: performance.now() - start }));
			`;
			const child = Bun.spawn([process.execPath, "--eval", script], {
				env: { PATH: `${bin}:${process.env["PATH"]}`, HOME: directory },
				stdout: "pipe",
				stderr: "pipe",
			});
			try {
				const stdout = new Response(child.stdout).text();
				const stderr = new Response(child.stderr).text();
				expect(await Promise.race([child.exited, Bun.sleep(2500).then(() => "hung")])).toBe(0);
				const { result, elapsed } = JSON.parse(await stdout) as {
					result: { pass: boolean };
					elapsed: number;
				};
				expect(await stderr).toBe("");
				if (mode === "slow") {
					expect(elapsed).toBeLessThan(2000);
					expect(result.pass).toBe(false);
					// The kill is sent before the check returns; delivery and reaping lag on a loaded machine.
					const pid = Number(await Bun.file(pidFile).text());
					const isAlive = () => {
						try {
							process.kill(pid, 0);
							return true;
						} catch {
							return false;
						}
					};
					const goneDeadline = Date.now() + 5000;
					while (isAlive() && Date.now() < goneDeadline) await Bun.sleep(20);
					expect(isAlive()).toBe(false);
					// Gone without writing the marker: killed, not finished on its own after 0.9 s.
					await Bun.sleep(1000);
					expect(await Bun.file(marker).exists()).toBe(false);
				} else {
					expect(result.pass).toBe(mode === "fast");
				}
			} finally {
				child.kill("SIGKILL");
				await child.exited;
				if (await Bun.file(pidFile).exists()) {
					try {
						process.kill(Number(await Bun.file(pidFile).text()), "SIGKILL");
					} catch {
						/* already exited */
					}
				}
				await rm(directory, { recursive: true, force: true });
			}
		}, 15000);
	}
}

for (const { check, language, file, content } of [
	{
		check: "test-framework",
		language: "go",
		file: "example_test.go",
		content: "package x\n",
	},
	{
		check: "test-framework",
		language: "rust",
		file: "example.rs",
		content: "#[test]\nfn ok() {}\n",
	},
	{
		check: "test-framework",
		language: "java",
		file: "Example.java",
		content: "@Test\nvoid ok() {}\n",
	},
	{
		check: "release-process",
		language: "typescript",
		file: ".github/workflows/release.yml",
		content: "name: release\n",
	},
	{
		check: "security-scanning",
		language: "typescript",
		file: ".github/workflows/security.yml",
		content: "name: security\n",
	},
] as const) {
	test(`${check} (${language}) reads project files directly without spawning subprocesses`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-direct-"));
		try {
			const ctx: CheckContext = {
				app: {
					id: ".",
					name: "fixture",
					path: directory,
					relativePath: ".",
					type: "app",
					language,
					manifest: "package.json",
					manifestPath: join(directory, "package.json"),
					isRoot: true,
				},
				repoRoot: directory,
				options: { staticOnly: true },
			};
			expect((await sharedChecks[check]?.(ctx))?.pass).toBe(false);
			await mkdir(join(directory, ".github/workflows"), { recursive: true });
			await Bun.write(join(directory, file), content);
			expect((await sharedChecks[check]?.(ctx))?.pass).toBe(true);
		} finally {
			await rm(directory, { recursive: true, force: true });
		}
	});
}
