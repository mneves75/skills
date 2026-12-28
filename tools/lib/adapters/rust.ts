/**
 * @fileoverview Rust language adapter
 * @module kb-tools/lib/adapters/rust
 *
 * @description
 * Implements readiness checks for Rust codebases.
 * Supports Clippy, rustfmt, cargo test, and Cargo.toml.
 *
 * Uses shared checks for common patterns (README, CI, security, etc.)
 * and only implements Rust-specific checks here.
 */

import fs from "node:fs";
import path from "node:path";
import { type CheckContext, type CheckResult, type CheckRunner, runCachedCommand } from "../check-registry.js";
import { runCommand } from "../command.js";
import { dirExists, fileExists, readBoundedText, readText } from "../files.js";
import { getContextDependencies, hasLibrary } from "../readiness/deps/index.js";
import {
	countSourceMatches,
	createLanguageAdapter,
	findTaskRunner,
	hasJustRecipe,
	hasMakeTarget,
	hasSourceMatch,
	hasWorkflowCommand,
	LINE_SPLIT_RE,
	scanShortCluster,
} from "./base.js";

const CARGO_GLOBAL_VALUE_LONG = new Set(["--color", "--config"]);
const CARGO_GLOBAL_VALUE_SHORT = new Set(["C", "Z"]);
const CARGO_GLOBAL_NOOP_LONG = new Set(["--help", "--version", "--list", "--explain"]);
const CARGO_GLOBAL_NOOP_SHORT = new Set(["h", "V"]);
const CARGO_SUB_VALUE_LONG = new Set([
	"--package",
	"--exclude",
	"--bin",
	"--example",
	"--test",
	"--bench",
	"--features",
	"--jobs",
	"--profile",
	"--target",
	"--target-dir",
	"--manifest-path",
	"--message-format",
	"--color",
	"--config",
	"--config-file",
	"--filter-expr",
	"--test-threads",
]);
const CARGO_SUB_VALUE_SHORT = new Set(["p", "F", "j", "m", "Z"]);
const CARGO_SUB_NOOP_SHORT = new Set(["h"]);
const CLIPPY_NOOP_SHORT = new Set(["h", "V"]);
const NEXTEST_SUB_VALUE_SHORT = new Set(["p", "F", "j", "m", "Z", "P", "E"]);
const LIBTEST_NOOP_SHORT = new Set(["h"]);
const LIBTEST_VALUE_SHORT = new Set(["Z"]);
const LIBTEST_VALUE_LONG = new Set(["--skip", "--format", "--color", "--logfile", "--test-threads"]);

function splitAtDoubleDash(args: readonly string[]): { head: readonly string[]; tail: readonly string[] } {
	const sep = args.indexOf("--");
	return sep === -1 ? { head: args, tail: [] } : { head: args.slice(0, sep), tail: args.slice(sep + 1) };
}

function hasCargoSubNoopFlag(subcommand: string, head: readonly string[]): boolean {
	const isClippy = subcommand === "clippy";
	const isNextest = subcommand === "nextest";
	const noopShort = isClippy || isNextest ? CLIPPY_NOOP_SHORT : CARGO_SUB_NOOP_SHORT;
	const valueShort = isNextest ? NEXTEST_SUB_VALUE_SHORT : CARGO_SUB_VALUE_SHORT;
	for (let j = 0; j < head.length; j++) {
		const arg = head[j] ?? "";
		if (arg === "--help") return true;
		if (isClippy && (arg === "--version" || arg === "--explain")) return true;
		if (isNextest && arg === "--version") return true;
		if (CARGO_SUB_VALUE_LONG.has(arg)) {
			if (!(head[j + 1] ?? "").startsWith("-")) j++;
			continue;
		}
		if (arg.startsWith("--")) continue;
		if (arg.startsWith("-") && arg.length > 1) {
			const res = scanShortCluster(arg, noopShort, valueShort);
			if (res === "noop") return true;
			if (res === "needs-value" && !(head[j + 1] ?? "").startsWith("-")) j++;
		}
	}
	return false;
}

function parseCargoInvocation(args: readonly string[]): { subcommand: string; subArgs: readonly string[] } | null {
	let i = 0;
	if ((args[0] ?? "").startsWith("+")) i = 1;
	for (; i < args.length; i++) {
		const arg = args[i] ?? "";
		if (CARGO_GLOBAL_NOOP_LONG.has(arg)) return null;
		if (CARGO_GLOBAL_VALUE_LONG.has(arg)) {
			if (!(args[i + 1] ?? "").startsWith("-")) i++;
			continue;
		}
		if (arg.startsWith("--")) continue;
		if (arg.startsWith("-") && arg.length > 1) {
			const res = scanShortCluster(arg, CARGO_GLOBAL_NOOP_SHORT, CARGO_GLOBAL_VALUE_SHORT);
			if (res === "noop") return null;
			if (res === "needs-value" && !(args[i + 1] ?? "").startsWith("-")) i++;
			continue;
		}
		const subArgs = args.slice(i + 1);
		const { head } = splitAtDoubleDash(subArgs);
		if (hasCargoSubNoopFlag(arg, head)) return null;
		return { subcommand: arg, subArgs };
	}
	return null;
}

function hasLibtestNoopFlag(tail: readonly string[]): boolean {
	for (let i = 0; i < tail.length; i++) {
		const arg = tail[i] ?? "";
		if (arg === "--list" || arg === "--help") return true;
		if (LIBTEST_VALUE_LONG.has(arg)) {
			if (!(tail[i + 1] ?? "").startsWith("-")) i++;
			continue;
		}
		if (arg.startsWith("--")) continue;
		if (arg.startsWith("-") && arg.length > 1) {
			const res = scanShortCluster(arg, LIBTEST_NOOP_SHORT, LIBTEST_VALUE_SHORT);
			if (res === "noop") return true;
			if (res === "needs-value" && !(tail[i + 1] ?? "").startsWith("-")) i++;
		}
	}
	return false;
}

function hasCargoTestRun(subArgs: readonly string[]): boolean {
	const { head, tail } = splitAtDoubleDash(subArgs);
	if (head.includes("--no-run") || head.includes("--list")) return false;
	if (hasLibtestNoopFlag(tail)) return false;
	return true;
}

function isCargoNextestRun(subArgs: readonly string[]): boolean {
	const { head, tail } = splitAtDoubleDash(subArgs);
	if (head.includes("--no-run") || head.includes("--list")) return false;
	if (tail.includes("--no-run") || hasLibtestNoopFlag(tail)) {
		return false;
	}
	for (let i = 0; i < head.length; i++) {
		const arg = head[i] ?? "";
		if (CARGO_SUB_VALUE_LONG.has(arg)) {
			if (!(head[i + 1] ?? "").startsWith("-")) i++;
			continue;
		}
		if (arg.startsWith("--")) continue;
		if (arg.startsWith("-") && arg.length > 1) {
			const res = scanShortCluster(arg, CLIPPY_NOOP_SHORT, NEXTEST_SUB_VALUE_SHORT);
			if (res === "noop") return false;
			if (res === "needs-value" && !(head[i + 1] ?? "").startsWith("-")) i++;
			continue;
		}
		return arg === "run";
	}
	return false;
}

// ============================================================================
// Rust-Specific Check Runners
// ============================================================================

const rustSpecificRunners: Record<string, CheckRunner> = {
	// =========================================================================
	// STYLE & VALIDATION (Rust-specific)
	// =========================================================================

	"linter-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		// Check for clippy configuration
		if (
			(await fileExists(path.join(appPath, ".clippy.toml"))) ||
			(await fileExists(path.join(appPath, "clippy.toml")))
		) {
			return { pass: true, tool: "Clippy", configPath: "clippy.toml" };
		}

		// Check Cargo.toml for clippy lints
		const cargoToml = await readText(path.join(appPath, "Cargo.toml"));
		if (cargoToml?.includes("[lints.clippy]") || cargoToml?.includes("clippy::")) {
			return { pass: true, tool: "Clippy", details: "Via Cargo.toml" };
		}

		// Check for CI with clippy
		const workflowsDir = path.join(ctx.repoRoot, ".github/workflows");
		if (dirExists(workflowsDir)) {
			try {
				const files = fs.readdirSync(workflowsDir);
				for (const file of files) {
					const content = await readText(path.join(workflowsDir, file));
					if (content?.includes("cargo clippy")) {
						return { pass: true, tool: "Clippy", details: "Via CI" };
					}
				}
			} catch {
				// Ignore
			}
		}

		// Check Makefile
		const makefile = await readText(path.join(appPath, "Makefile"));
		if (makefile?.includes("clippy")) {
			return { pass: true, tool: "Clippy", details: "Via Makefile" };
		}

		return { pass: false, details: "No Clippy configured (recommended)" };
	},

	"type-checker-strict": async (ctx: CheckContext): Promise<CheckResult> => {
		if (await fileExists(path.join(ctx.app.path, "Cargo.toml"))) {
			return {
				pass: true,
				tool: "Rust compiler",
				details: "Rust is statically typed",
			};
		}
		return { pass: false, details: "No Cargo.toml found" };
	},

	"formatter-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		// Check for rustfmt.toml
		if (
			(await fileExists(path.join(appPath, "rustfmt.toml"))) ||
			(await fileExists(path.join(appPath, ".rustfmt.toml")))
		) {
			return { pass: true, tool: "rustfmt", configPath: "rustfmt.toml" };
		}

		// Check CI for cargo fmt
		const workflowsDir = path.join(ctx.repoRoot, ".github/workflows");
		if (dirExists(workflowsDir)) {
			try {
				const files = fs.readdirSync(workflowsDir);
				for (const file of files) {
					const content = await readText(path.join(workflowsDir, file));
					if (content?.includes("cargo fmt")) {
						return { pass: true, tool: "rustfmt", details: "Via CI" };
					}
				}
			} catch {
				// Ignore
			}
		}

		// Check Makefile
		const makefile = await readText(path.join(appPath, "Makefile"));
		if (makefile?.includes("cargo fmt")) {
			return { pass: true, tool: "rustfmt", details: "Via Makefile" };
		}

		// rustfmt is always available with cargo
		return {
			pass: true,
			tool: "rustfmt",
			details: "Built-in (recommend explicit config)",
		};
	},

	"no-lint-ignores": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["rs"], /#\[allow\(/);
		return {
			pass: count < 10,
			details: `${count} #[allow(...)] attributes`,
		};
	},

	"no-unsafe-types": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["rs"], /\bunsafe\s+(?:\{|fn\b|trait\b|impl\b|extern\b)/);
		return {
			pass: count < 5,
			details: `${count} unsafe blocks`,
		};
	},

	"strict-mode": async (ctx: CheckContext): Promise<CheckResult> => {
		const cargoToml = await readText(path.join(ctx.app.path, "Cargo.toml"));

		if (cargoToml) {
			// Check for strict clippy lints
			const hasStrictLints =
				cargoToml.includes("deny(warnings)") ||
				cargoToml.includes("deny(clippy::all)") ||
				cargoToml.includes("clippy::pedantic") ||
				cargoToml.includes("[lints.clippy]");

			if (hasStrictLints) {
				return { pass: true, details: "Strict lints configured" };
			}
		}

		// Check for #![deny()] in lib.rs or main.rs
		const libRs = await readText(path.join(ctx.app.path, "src/lib.rs"));
		const mainRs = await readText(path.join(ctx.app.path, "src/main.rs"));
		const srcContent = libRs || mainRs || "";

		if (srcContent.includes("#![deny(") || srcContent.includes("#![warn(")) {
			return { pass: true, details: "Strict lints in source" };
		}

		return { pass: false, details: "No strict mode configured" };
	},

	"zero-lint-errors": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return {
				pass: true,
				skipped: true,
				details: "Skipped via --static-only",
			};
		}
		try {
			await runCommand(180000)`cd ${ctx.app.path} && cargo clippy -- -D warnings 2>&1`;
			return { pass: true, details: "cargo clippy clean" };
		} catch {
			try {
				await runCommand()`which cargo`;
				return { pass: false, details: "Clippy warnings present" };
			} catch {
				return { pass: false, details: "Cargo not installed" };
			}
		}
	},

	// =========================================================================
	// BUILD SYSTEM (Rust-specific)
	// =========================================================================

	"dependency-manifest": async (ctx: CheckContext): Promise<CheckResult> => {
		const exists = await fileExists(path.join(ctx.app.path, "Cargo.toml"));
		return {
			pass: exists,
			details: exists ? "Cargo.toml found" : "Missing Cargo.toml",
		};
	},

	"package-json-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const exists = await fileExists(path.join(ctx.app.path, "Cargo.toml"));
		return {
			pass: exists,
			details: exists ? "Cargo.toml found" : "Missing Cargo.toml",
		};
	},

	"lockfile-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		if (await fileExists(path.join(ctx.app.path, "Cargo.lock"))) {
			return { pass: true, tool: "Cargo", configPath: "Cargo.lock" };
		}

		// For libraries, Cargo.lock might not be committed (check .gitignore)
		const cargoToml = await readText(path.join(ctx.app.path, "Cargo.toml"));
		if (cargoToml?.includes("[lib]") && !cargoToml.includes("[[bin]]")) {
			return { pass: true, details: "Library (Cargo.lock optional)" };
		}

		return { pass: false, details: "No Cargo.lock found" };
	},

	"build-defined": async (ctx: CheckContext): Promise<CheckResult> => {
		const makefile = await readText(path.join(ctx.app.path, "Makefile"));

		if (makefile?.includes("build:") || makefile?.includes("build :")) {
			return { pass: true, details: "Makefile build target" };
		}

		const readme = await readText(path.join(ctx.app.path, "README.md"));
		if (readme?.includes("cargo build")) {
			return { pass: true, details: "cargo build documented" };
		}

		if (await fileExists(path.join(ctx.app.path, "Cargo.toml"))) {
			return { pass: true, details: "cargo build" };
		}

		return { pass: false, details: "No build command documented" };
	},

	"deps-installed": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return {
				pass: true,
				skipped: true,
				details: "Skipped via --static-only",
			};
		}
		try {
			await runCommand()`cd ${ctx.app.path} && cargo check 2>&1`;
			return { pass: true, details: "cargo check succeeded" };
		} catch {
			return { pass: false, details: "cargo check failed" };
		}
	},

	"build-succeeds": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipBuild) {
			return { pass: true, skipped: true, details: "Skipped via --skip-build" };
		}

		try {
			await runCommand(300000)`cd ${ctx.app.path} && cargo build 2>&1`;
			return { pass: true, details: "cargo build succeeded" };
		} catch {
			return { pass: false, details: "cargo build failed" };
		}
	},

	"reproducible-builds": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		const hasCargoLock = await fileExists(path.join(appPath, "Cargo.lock"));
		const hasDocker = await fileExists(path.join(appPath, "Dockerfile"));
		const hasNix = await fileExists(path.join(appPath, "flake.nix"));
		const hasRustToolchain =
			(await fileExists(path.join(appPath, "rust-toolchain.toml"))) ||
			(await fileExists(path.join(appPath, "rust-toolchain")));

		if (hasNix && hasCargoLock) {
			return { pass: true, details: "Nix + Cargo.lock" };
		}

		if (hasDocker && hasCargoLock && hasRustToolchain) {
			return { pass: true, details: "Docker + Cargo.lock + rust-toolchain" };
		}

		if (hasCargoLock && hasRustToolchain) {
			return { pass: true, details: "Cargo.lock + rust-toolchain" };
		}

		if (hasCargoLock) {
			return { pass: true, details: "Cargo.lock only", confidence: 70 };
		}

		return { pass: false, details: "No determinism guarantees" };
	},

	// =========================================================================
	// TESTING (Rust-specific)
	// =========================================================================

	"tests-exist": async (ctx: CheckContext): Promise<CheckResult> => {
		const found = await hasSourceMatch(ctx.app.path, ["rs"], /#\[(?:test|cfg\(test\))\]/);
		if (found) {
			return { pass: true, details: "Test functions found" };
		}

		// Check for tests directory
		if (dirExists(path.join(ctx.app.path, "tests"))) {
			return { pass: true, details: "tests/ directory found" };
		}

		return { pass: false, details: "No tests found" };
	},

	"tests-pass": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipTests) {
			return { pass: true, skipped: true, details: "Skipped via --skip-tests" };
		}

		const res = await runCachedCommand(ctx, "cargo test", async () => {
			await runCommand(300000)`cd ${ctx.app.path} && cargo test 2>&1`;
		});
		return res.ok ? { pass: true, details: "All tests pass" } : { pass: false, details: "Tests failed" };
	},

	"integration-tests": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		// Check for tests/ directory (Rust convention for integration tests)
		if (dirExists(path.join(appPath, "tests"))) {
			try {
				const files = fs.readdirSync(path.join(appPath, "tests"));
				const rsFiles = files.filter((f) => f.endsWith(".rs"));
				if (rsFiles.length > 0) {
					return {
						pass: true,
						details: `${rsFiles.length} integration test files`,
					};
				}
			} catch {
				// Ignore
			}
		}

		return { pass: false, details: "No integration tests (tests/ directory)" };
	},

	"test-coverage": async (ctx: CheckContext): Promise<CheckResult> => {
		const cargoToml = await readText(path.join(ctx.app.path, "Cargo.toml"));

		// Check for coverage tools in dev-dependencies
		if (cargoToml?.includes("cargo-tarpaulin") || cargoToml?.includes("grcov")) {
			return { pass: true, details: "Coverage tool configured" };
		}

		// Check CI for coverage
		const workflowsDir = path.join(ctx.repoRoot, ".github/workflows");
		if (dirExists(workflowsDir)) {
			try {
				const files = fs.readdirSync(workflowsDir);
				for (const file of files) {
					const content = await readText(path.join(workflowsDir, file));
					if (content?.includes("tarpaulin") || content?.includes("grcov") || content?.includes("llvm-cov")) {
						return { pass: true, details: "Coverage in CI" };
					}
				}
			} catch {
				// Ignore
			}
		}

		return { pass: false, details: "No coverage threshold" };
	},

	"tests-fast": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipTests) {
			return { pass: true, skipped: true, details: "Skipped via --skip-tests" };
		}

		const res = await runCachedCommand(ctx, "cargo test", async () => {
			await runCommand(300000)`cd ${ctx.app.path} && cargo test 2>&1`;
		});
		if (!res.ok) {
			return { pass: false, details: "Tests failed" };
		}
		return {
			pass: res.durationMs < 300000,
			details: `${Math.floor(res.durationMs / 1000)}s`,
		};
	},

	// =========================================================================
	// DOCUMENTATION (Rust-specific commands check)
	// =========================================================================

	"inline-docs": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["rs"], /\/\/[/!]/);
		return {
			pass: count > 10,
			details: `${count} doc comments`,
		};
	},

	// =========================================================================
	// OBSERVABILITY (Rust-specific console output)
	// =========================================================================

	"console-logs-minimal": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["rs"], /\b(?:println|print|dbg)!/);
		return {
			pass: count < 20,
			details: `${count} print!/println!/dbg! calls`,
		};
	},

	// =========================================================================
	// CI (Rust-specific test commands)
	// =========================================================================

	"ci-runs-tests": async (ctx: CheckContext): Promise<CheckResult> => {
		const appWorkflows = path.join(ctx.app.path, ".github/workflows");
		const repoWorkflows = path.join(ctx.repoRoot, ".github/workflows");
		const workflowsDir = dirExists(appWorkflows) ? appWorkflows : repoWorkflows;

		if (!dirExists(workflowsDir)) {
			return { pass: false, details: "No CI workflows" };
		}

		const found = await hasWorkflowCommand(workflowsDir, (cmd, args) => {
			if (cmd !== "cargo") return false;
			const inv = parseCargoInvocation(args);
			if (!inv) return false;
			return inv.subcommand === "test"
				? hasCargoTestRun(inv.subArgs)
				: inv.subcommand === "nextest" && isCargoNextestRun(inv.subArgs);
		});
		return { pass: found, details: found ? "Tests in CI" : "No tests in CI" };
	},

	// =========================================================================
	// PARITY CHECKS (testing, security, task discovery, product)
	// =========================================================================

	"test-isolation": async (ctx: CheckContext): Promise<CheckResult> => {
		const manifest = await getContextDependencies(ctx);
		const match = hasLibrary(manifest, ["testcontainers", "wiremock", "mockito", "rstest"]);
		if (match.found) {
			return {
				pass: true,
				tool: match.library,
				details: "Test isolation library configured",
			};
		}
		return { pass: true, skipped: true, details: "Test isolation not verified" };
	},

	"auth-implementation": async (ctx: CheckContext): Promise<CheckResult> => {
		const manifest = await getContextDependencies(ctx);
		const match = hasLibrary(manifest, [
			"jsonwebtoken",
			"oauth2",
			"argon2",
			"axum-login",
			"actix-identity",
			"openidconnect",
		]);
		if (match.found) {
			return { pass: true, tool: match.library };
		}
		return { pass: false, details: "No auth implementation detected" };
	},

	"audit-logging": async (ctx: CheckContext): Promise<CheckResult> => {
		const manifest = await getContextDependencies(ctx);
		const match = hasLibrary(manifest, ["tracing-audit", "audit-log"]);
		if (match.found) {
			return { pass: true, tool: match.library };
		}
		if (await fileExists(path.join(ctx.app.path, "src/audit.rs"))) {
			return { pass: true, details: "Custom audit module" };
		}
		return { pass: false, details: "No audit logging configured" };
	},

	"common-aliases": async (ctx: CheckContext): Promise<CheckResult> => {
		const taskFiles = ["Makefile", "justfile", "Justfile", "Makefile.toml"];
		const commonTargets = ["build", "test", "lint", "clippy", "run", "check", "clean"];
		for (const file of taskFiles) {
			const content = await readBoundedText(path.join(ctx.app.path, file));
			if (!content) continue;
			const lines = content.split(LINE_SPLIT_RE);
			const found = commonTargets.filter((t) => {
				const pattern = new RegExp(`^[ \\t]*(?:\\[tasks\\.${t}\\]|${t}[ \\t]*:)`);
				return lines.some((line) => pattern.test(line));
			});
			if (found.length >= 3) {
				return {
					pass: true,
					configPath: file,
					details: `Has: ${found.join(", ")}`,
				};
			}
		}
		return { pass: false, details: "Fewer than 3 common task aliases" };
	},

	"ci-tasks-aligned": async (ctx: CheckContext): Promise<CheckResult> => {
		const appWorkflows = path.join(ctx.app.path, ".github/workflows");
		const repoWorkflows = path.join(ctx.repoRoot, ".github/workflows");
		const workflowsDir = dirExists(appWorkflows) ? appWorkflows : repoWorkflows;
		if (!dirExists(workflowsDir)) {
			return { pass: false, details: "CI workflows missing" };
		}
		const hasCargo = await fileExists(path.join(ctx.app.path, "Cargo.toml"));
		const hasMake = await fileExists(path.join(ctx.app.path, "Makefile"));
		const hasJust =
			(await fileExists(path.join(ctx.app.path, "justfile"))) ||
			(await fileExists(path.join(ctx.app.path, "Justfile")));
		if (!hasCargo && !hasMake && !hasJust) {
			return { pass: false, details: "Cargo.toml/Makefile/justfile missing" };
		}
		const aligned = await hasWorkflowCommand(workflowsDir, (cmd, args) => {
			if (hasCargo && cmd === "cargo") {
				const inv = parseCargoInvocation(args);
				if (!inv) return false;
				return (
					inv.subcommand === "build" ||
					inv.subcommand === "check" ||
					inv.subcommand === "clippy" ||
					(inv.subcommand === "test" && !hasLibtestNoopFlag(splitAtDoubleDash(inv.subArgs).tail)) ||
					(inv.subcommand === "nextest" && isCargoNextestRun(inv.subArgs))
				);
			}
			if (hasMake && cmd === "make") {
				return hasMakeTarget(args, ["test", "build", "lint", "check"]);
			}
			if (hasJust && cmd === "just") {
				return hasJustRecipe(args, ["test", "build", "lint", "check"]);
			}
			return false;
		});
		if (aligned) {
			return { pass: true, details: "CI workflows invoke Cargo/Make/Just tasks" };
		}
		return { pass: false, details: "CI workflows do not invoke Cargo/Make/Just tasks" };
	},

	"ab-testing": async (ctx: CheckContext): Promise<CheckResult> => {
		const manifest = await getContextDependencies(ctx);
		const match = hasLibrary(manifest, ["growthbook", "statsig", "optimizely", "unleash-api-client"]);
		if (match.found) {
			return { pass: true, tool: match.library };
		}
		return { pass: false, details: "No A/B testing library detected" };
	},

	// =========================================================================
	// TASK DISCOVERY (Rust-specific)
	// =========================================================================

	"npm-scripts": async (ctx: CheckContext): Promise<CheckResult> => findTaskRunner(ctx.app.path, ["Makefile.toml"]),

	"watch-mode": async (ctx: CheckContext): Promise<CheckResult> => {
		const cargoToml = await readText(path.join(ctx.app.path, "Cargo.toml"));

		// Check for cargo-watch in dev-dependencies or as installed tool
		if (cargoToml?.includes("cargo-watch")) {
			return { pass: true, tool: "cargo-watch" };
		}

		const makefile = await readText(path.join(ctx.app.path, "Makefile"));
		if (makefile?.includes("cargo watch") || makefile?.includes("cargo-watch")) {
			return { pass: true, tool: "cargo-watch", details: "Via Makefile" };
		}

		// Check README for watch instructions
		const readme = await readText(path.join(ctx.app.path, "README.md"));
		if (readme?.includes("cargo watch")) {
			return { pass: true, tool: "cargo-watch", details: "Documented" };
		}

		return { pass: false, details: "No watch mode (cargo-watch recommended)" };
	},
};

// ============================================================================
// Adapter Export
// ============================================================================

/**
 * Rust language adapter
 * Uses shared checks for common patterns (README, CI, security)
 * and Rust-specific checks for language-specific patterns
 */
export const rustAdapter = createLanguageAdapter({
	language: "rust",
	displayName: "Rust",
	runners: rustSpecificRunners,
});
