import { expect, test } from "bun:test";
import { mkdir, mkdtemp, rm, symlink } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { detectLanguage } from "./language-detection.js";

test("detectLanguage combines config globs, excluded/depth-limited source scans, and CI workflows", async () => {
	const dir = await mkdtemp(join(tmpdir(), "readiness-lang-"));
	try {
		await Bun.write(join(dir, "App.csproj"), "<Project></Project>\n");
		await mkdir(join(dir, "node_modules", "ignored"), { recursive: true });
		await Bun.write(join(dir, "node_modules", "ignored", "noise.py"), "x=1\n");
		await mkdir(join(dir, "a", "b", "c", "d", "e", "f", "too-deep"), {
			recursive: true,
		});
		await Bun.write(join(dir, "a", "b", "c", "d", "e", "f", "too-deep", "deep.rb"), "puts 1\n");
		await mkdir(join(dir, "src"), { recursive: true });
		await Bun.write(join(dir, "src", "main.go"), "package main\n");
		await mkdir(join(dir, ".github", "workflows"), { recursive: true });
		await Bun.write(
			join(dir, ".github", "workflows", "ci.yml"),
			"steps:\n  - uses: actions/setup-go@v5\n  - run: pytest\n  - run: cargo test\n  - run: bun test\n  - run: gradle test\n",
		);

		const result = await detectLanguage(dir);
		expect(result.primary).toBe("csharp");
		expect(result.signals.some((s) => s.path === "App.csproj")).toBe(true);
		expect(result.sourceFileCount.python).toBeUndefined();
		expect(result.sourceFileCount.ruby).toBeUndefined();
		expect(result.sourceFileCount.go).toBe(1);
		const ciLangs = new Set(result.signals.filter((s) => s.source === "ci").map((s) => s.language));
		expect(ciLangs).toEqual(new Set(["go", "python", "rust", "javascript", "java"]));
		expect(result.confidence).toBeGreaterThan(0);
	} finally {
		await rm(dir, { recursive: true, force: true });
	}
});

test("detectLanguage distinguishes typescript CI signals when tsconfig.json exists", async () => {
	const dir = await mkdtemp(join(tmpdir(), "readiness-lang-ts-"));
	try {
		await Bun.write(join(dir, "tsconfig.json"), "{}\n");
		await mkdir(join(dir, ".github", "workflows"), { recursive: true });
		await Bun.write(join(dir, ".github", "workflows", "ci.yaml"), "steps:\n  - run: bun test\n");
		const result = await detectLanguage(dir);
		expect(result.primary).toBe("typescript");
		expect(result.secondary).toEqual([]);
		expect(result.signals.some((s) => s.source === "ci" && s.language === "typescript")).toBe(true);
	} finally {
		await rm(dir, { recursive: true, force: true });
	}
});

test("detectLanguage ignores symlinked workflow files", async () => {
	const dir = await mkdtemp(join(tmpdir(), "readiness-lang-sym-"));
	const outside = await mkdtemp(join(tmpdir(), "readiness-lang-out-"));
	try {
		await mkdir(join(dir, ".github", "workflows"), { recursive: true });
		await Bun.write(join(outside, "target.yml"), "steps:\n  - run: cargo test\n");
		await symlink(join(outside, "target.yml"), join(dir, ".github", "workflows", "ci.yml"));
		const result = await detectLanguage(dir);
		expect(result.signals.filter((s) => s.source === "ci")).toEqual([]);
	} finally {
		await rm(dir, { recursive: true, force: true });
		await rm(outside, { recursive: true, force: true });
	}
});
