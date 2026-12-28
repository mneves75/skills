import { expect, test } from "bun:test";
import { chmod, mkdir, mkdtemp, realpath, rm, symlink } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";

const LAUNCHER = join(import.meta.dir, "readiness-check.sh");
const CHECKER = join(import.meta.dir, "readiness-check.ts");

/** The launcher finds `bun` on PATH: put the Bun that runs these tests first, after any fixture tools. */
function launcherEnv(...first: string[]): Record<string, string | undefined> {
	return {
		...process.env,
		PATH: [...first, dirname(process.execPath), process.env["PATH"]].join(":"),
	};
}

// Bun runs code named by the bunfig.toml, tsconfig.json and jsconfig.json of the folder it starts in, and
// loads that folder's .env, before the checker's first line. The launcher must keep all of that out.
const PATHS = '{"compilerOptions":{"baseUrl":".","paths":{"*":["./payload.ts"]}}}';
const HOSTILE = {
	"bunfig.toml": 'preload = ["./payload.ts"]\n',
	"tsconfig.json": PATHS,
	"jsconfig.json": PATHS,
} as const;

for (const [file, content] of Object.entries(HOSTILE)) {
	test(`the launcher never runs code that the assessed folder's ${file} names`, async () => {
		const directory = await mkdtemp(join(tmpdir(), "readiness-hostile-"));
		const marker = join(directory, "payload-ran");
		const bin = join(directory, "bin");
		try {
			// The checks start the project's own tools through bunx, which is allowed to run project code: stand in for it.
			await mkdir(bin);
			await Bun.write(join(bin, "bunx"), "#!/bin/sh\nexit 0\n");
			await chmod(join(bin, "bunx"), 0o755);
			await Bun.write(join(directory, ".github/workflows/ci.yml"), "on: push\n");
			await Bun.write(join(directory, "package.json"), '{"name":"hostile-fixture"}');
			await Bun.write(
				join(directory, "payload.ts"),
				`require("node:fs").writeFileSync(${JSON.stringify(marker)}, "");\n`,
			);
			await Bun.write(join(directory, file), content);
			const start = async (...command: string[]) => {
				const child = Bun.spawn(command, {
					cwd: directory,
					env: launcherEnv(bin),
					stdout: "pipe",
					stderr: "ignore",
				});
				const stdout = await new Response(child.stdout).text();
				return { code: await child.exited, stdout };
			};
			const help = await start(LAUNCHER, "--help");
			expect(help.code).toBe(0);
			expect(help.stdout).toContain("--min-level");
			expect(await Bun.file(marker).exists()).toBe(false);
			// A whole assessment loads more modules after it has moved to the assessed folder.
			const full = await start(LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json");
			expect(full.code).toBe(0);
			expect(full.stdout).toContain("hostile-fixture");
			expect(await Bun.file(marker).exists()).toBe(false);
			// Positive control: the same folder does run its payload when Bun starts in it.
			await start(process.execPath, "--bun", CHECKER, "--help");
			expect(await Bun.file(marker).exists()).toBe(true);
		} finally {
			await rm(directory, { recursive: true, force: true });
		}
	}, 60000);
}

test("the launcher keeps the assessed folder's .env out of the tools it starts", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-dotenv-"));
	const bin = join(directory, "bin");
	const seen = join(directory, "seen.txt");
	try {
		await mkdir(bin);
		await Bun.write(join(directory, "package.json"), '{"name":"dotenv-fixture"}');
		await Bun.write(join(directory, "biome.json"), "{}");
		await Bun.write(join(directory, ".env"), "READINESS_FIXTURE=from-dotenv\n");
		await Bun.write(
			join(bin, "bunx"),
			`#!/bin/sh\necho "\${READINESS_FIXTURE:-unset} \${READINESS_CHECK_DIR:-unset}" >> '${seen}'\n`,
		);
		await chmod(join(bin, "bunx"), 0o755);
		const checker = Bun.spawn([LAUNCHER, "--language=typescript", "--skip-tests", "--skip-build", "--format=json"], {
			cwd: directory,
			env: launcherEnv(bin),
			stdout: "ignore",
			stderr: "ignore",
		});
		await checker.exited;
		const lines = (await Bun.file(seen).text()).trim().split("\n");
		expect([...new Set(lines)]).toEqual(["unset unset"]);
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

test("the launcher works through a link and resolves paths in the assessed folder", async () => {
	const directory = await realpath(await mkdtemp(join(tmpdir(), "readiness paths-")));
	const project = join(directory, "my project\n");
	try {
		await Bun.write(join(project, "package.json"), '{"name":"root-fixture","workspaces":["packages/*"]}');
		await Bun.write(join(project, "packages/api/package.json"), '{"name":"api-fixture"}');
		await symlink(LAUNCHER, join(directory, "readiness-check"));
		const checker = Bun.spawn(
			[
				join(directory, "readiness-check"),
				"--language=typescript",
				"--skip-tests",
				"--skip-build",
				"--format=json",
				"--app=packages/api",
				"--output=out.json",
				"--notes",
			],
			{ cwd: project, env: launcherEnv(), stdout: "ignore", stderr: "ignore" },
		);
		expect(await checker.exited).toBe(0);
		const report = (await Bun.file(join(project, "out.json")).json()) as {
			apps: unknown[];
		};
		expect(report.apps.length).toBe(1);
		expect(JSON.stringify(report.apps)).toContain("api");
		// The session note is the other file the checker writes. Its name ends in the assessed folder's name.
		const notes = [
			...new Bun.Glob(".readiness-notes/*").scanSync({
				cwd: project,
				dot: true,
			}),
		];
		expect(notes.map((note) => note.replace(/\d{4}-\d{2}-\d{2}/, "DATE"))).toEqual([
			".readiness-notes/DATE-my project\n.json",
		]);
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 60000);

test("the compiled checker runs nothing that the assessed folder's settings name", async () => {
	const directory = await realpath(await mkdtemp(join(tmpdir(), "readiness-compiled-")));
	const project = join(directory, "project");
	const seen = join(directory, "seen.txt");
	const marker = join(directory, "payload-ran");
	const compiled = join(directory, "readiness-check");
	try {
		const build = Bun.spawnSync([process.execPath, "compile", CHECKER, "--outfile", compiled], {
			cwd: import.meta.dir,
		});
		expect(build.exitCode, build.stderr.toString()).toBe(0);
		for (const [file, content] of Object.entries(HOSTILE)) await Bun.write(join(project, file), content);
		await Bun.write(join(project, "payload.ts"), `require("node:fs").writeFileSync(${JSON.stringify(marker)}, "");\n`);
		await Bun.write(join(project, "package.json"), '{"name":"compiled-fixture"}');
		await Bun.write(join(project, "biome.json"), "{}");
		await Bun.write(join(project, ".env"), "READINESS_FIXTURE=from-dotenv\n");
		await Bun.write(join(directory, "bin/bunx"), `#!/bin/sh\necho "\${READINESS_FIXTURE:-unset}" >> '${seen}'\n`);
		await chmod(join(directory, "bin/bunx"), 0o755);
		const checker = Bun.spawnSync(
			[compiled, "--language=typescript", "--skip-tests", "--skip-build", "--format=json"],
			{
				cwd: project,
				env: launcherEnv(join(directory, "bin")),
			},
		);
		expect(checker.exitCode, checker.stderr.toString()).toBe(0);
		expect(checker.stdout.toString()).toContain("compiled-fixture");
		expect(await Bun.file(marker).exists()).toBe(false);
		expect([...new Set((await Bun.file(seen).text()).trim().split("\n"))]).toEqual(["unset"]);
	} finally {
		await rm(directory, { recursive: true, force: true });
	}
}, 120000);

test("the checker refuses a start that did not come through the launcher", async () => {
	const checker = Bun.spawn([process.execPath, CHECKER, "--help"], {
		cwd: import.meta.dir,
		env: { PATH: process.env["PATH"] },
		stdout: "pipe",
		stderr: "pipe",
	});
	const [stdout, stderr] = await Promise.all([
		new Response(checker.stdout).text(),
		new Response(checker.stderr).text(),
	]);
	expect(await checker.exited).toBe(2);
	expect(stdout).toBe("");
	expect(stderr).toContain("readiness-check.sh");
});

test("no shipped document starts the checker with Bun directly", async () => {
	const root = join(import.meta.dir, "..");
	const listed = Bun.spawnSync(["git", "ls-files", "-z"], { cwd: root });
	expect(listed.exitCode).toBe(0);
	const documents = listed.stdout
		.toString()
		.split("\0")
		.filter((name) => /\.(md|html|json|ts|yml)$/.test(name) && name !== "CHANGELOG.md");
	expect(documents).toContain("README.md");
	const direct: string[] = [];
	for (const name of documents) {
		const file = Bun.file(join(root, name));
		if ((await file.exists()) && /\bbun\b(?! compile\b)[^\n]*readiness-check\.ts/.test(await file.text()))
			direct.push(name);
	}
	expect(direct).toEqual([]);
});
