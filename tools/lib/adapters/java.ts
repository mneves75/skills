/**
 * @fileoverview Java language adapter
 * @module kb-tools/lib/adapters/java
 *
 * @description
 * Implements readiness checks for Java codebases.
 * Supports Maven (pom.xml) and Gradle (build.gradle) build systems.
 * Detects common tools: Checkstyle, SpotBugs, JUnit, Mockito.
 *
 * Uses shared checks for common patterns (README, CI, security, etc.)
 * and only implements Java-specific checks here.
 */

import fs from "node:fs";
import path from "node:path";
import { type CheckContext, type CheckResult, type CheckRunner, runCachedCommand } from "../check-registry.js";
import { runCommand } from "../command.js";
import { dirExists, fileExists, readText } from "../files.js";
import {
	countSourceMatches,
	createLanguageAdapter,
	findTaskRunner,
	hasMakeTarget,
	hasMatchingFile,
	hasWorkflowCommand,
} from "./base.js";

function isMavenCmd(cmd: string): boolean {
	return cmd === "mvn" || cmd === "mvnw" || cmd === "./mvnw" || cmd.endsWith("/mvnw");
}

function isGradleCmd(cmd: string): boolean {
	return cmd === "gradle" || cmd === "gradlew" || cmd === "./gradlew" || cmd.endsWith("/gradlew");
}

const MAVEN_VALUE_FLAGS = new Set([
	"--file",
	"-pl",
	"--projects",
	"--activate-profiles",
	"--settings",
	"-gs",
	"--global-settings",
	"-ps",
	"--project-settings",
	"-is",
	"--install-settings",
	"--toolchains",
	"-gt",
	"--global-toolchains",
	"-it",
	"--install-toolchains",
	"-fos",
	"--fail-on-severity",
	"--log-file",
	"--threads",
	"-rf",
	"--resume-from",
	"--builder",
	"--color",
	"-canf",
	"--cache-artifact-not-found",
	"-sadp",
	"--strict-artifact-descriptor-policy",
	"-af",
	"--at-file",
	"--artifacts-update-policy",
	"--metadata-update-policy",
]);

const MAVEN_VALUE_SHORT = new Set(["f", "P", "s", "t", "l", "T", "b"]);
const MAVEN_MULTI_SINGLE_DASH = new Set([
	"-ff",
	"-fae",
	"-fn",
	"-am",
	"-amd",
	"-nsu",
	"-ntp",
	"-up",
	"-npu",
	"-cpu",
	"-npr",
	"-itr",
	"-UM",
	"-UA",
]);
const MAVEN_NOOP_LONG = new Set([
	"--help",
	"--version",
	"--enc",
	"--shell",
	"--up",
	"--val",
	"--list-aliases",
	"-llr",
	"--legacy-local-repository",
]);
const MAVEN_NOOP_WITH_ARG = new Set(["-emp", "--encrypt-master-password", "-ep", "--encrypt-password"]);
const MAVEN_NOOP_SHORT = new Set(["h", "v"]);

const GRADLE_VALUE_FLAGS = new Set([
	"--build-file",
	"--settings-file",
	"--console",
	"--console-unicode",
	"--gradle-user-home",
	"--include-build",
	"--init-script",
	"--project-cache-dir",
	"--project-dir",
	"--project-prop",
	"--system-prop",
	"--max-workers",
	"--priority",
	"--dependency-verification",
	"--update-locks",
	"--write-verification-metadata",
	"--configuration-cache-problems",
	"--warning-mode",
	"--develocity-plugin-version",
	"--develocity-url",
]);
const GRADLE_TASK_VALUE_OPTIONS = new Set([
	"--task",
	"--tests",
	"--args",
	"--group",
	"--groups",
	"--configuration",
	"--dependency",
	"--variant",
	"--component",
	"--format",
	"--property",
	"--type",
	"--dsl",
	"--test-framework",
	"--package",
	"--project-name",
	"--java-version",
	"--into",
	"--insecure-protocol",
	"--gradle-version",
	"--distribution-type",
	"--gradle-distribution-url",
	"--gradle-distribution-sha256-sum",
	"--network-timeout",
	"--retries",
	"--retry-back-off-ms",
	"--jvm-vendor",
	"--jvm-version",
]);
const GRADLE_VALUE_SHORT = new Set(["b", "c", "I", "p", "g", "P", "D", "F", "M"]);
const GRADLE_NOOP_LONG = new Set([
	"--help",
	"--version",
	"--dry-run",
	"--task-graph",
	"--status",
	"--stop",
	"--foreground",
]);
const GRADLE_NOOP_SHORT = new Set(["h", "?", "v", "m"]);

const MAVEN_SKIP_PROPS = new Set(["skipTests", "maven.test.skip", "maven.test.skip.exec"]);

function matchesFlagOrEq(arg: string, flags: ReadonlySet<string>): boolean {
	if (flags.has(arg)) return true;
	const eq = arg.indexOf("=");
	return eq > 0 && flags.has(arg.slice(0, eq));
}

function trimJavaAscii(value: string): string {
	let start = 0;
	let end = value.length;
	while (start < end && value.charCodeAt(start) <= 0x20) start++;
	while (end > start && value.charCodeAt(end - 1) <= 0x20) end--;
	return value.slice(start, end);
}

function recordMavenProperty(prop: string, skipState: Map<string, boolean>): void {
	const eq = prop.indexOf("=");
	const key = trimJavaAscii(eq <= 0 ? prop : prop.slice(0, eq));
	if (!MAVEN_SKIP_PROPS.has(key)) return;
	const value = eq <= 0 ? "true" : prop.slice(eq + 1);
	skipState.set(key, value.toLowerCase() === "true");
}

interface MavenInvocation {
	aborted: boolean;
	goals: string[];
	skipState: Map<string, boolean>;
}

function scanMavenShortCluster(
	arg: string,
	args: readonly string[],
	index: number,
	skipState: Map<string, boolean>,
): { abort: boolean; nextIndex: number } {
	for (let k = 1; k < arg.length; k++) {
		const ch = arg[k] ?? "";
		if (MAVEN_NOOP_SHORT.has(ch)) return { abort: true, nextIndex: index };
		if (ch === "D") {
			const nextIndex = k < arg.length - 1 ? index : index + 1;
			const prop = k < arg.length - 1 ? arg.slice(k + 1) : args[nextIndex];
			if (prop) recordMavenProperty(prop, skipState);
			return { abort: false, nextIndex };
		}
		if (MAVEN_VALUE_SHORT.has(ch)) {
			return { abort: false, nextIndex: k === arg.length - 1 ? index + 1 : index };
		}
	}
	return { abort: false, nextIndex: index };
}

function parseMavenInvocation(args: readonly string[]): MavenInvocation {
	const goals: string[] = [];
	const skipState = new Map<string, boolean>();
	let afterDoubleDash = false;
	for (let i = 0; i < args.length; i++) {
		const arg = args[i] ?? "";
		if (afterDoubleDash) {
			goals.push(arg);
			continue;
		}
		if (arg === "--") {
			afterDoubleDash = true;
			continue;
		}
		if (MAVEN_NOOP_LONG.has(arg) || matchesFlagOrEq(arg, MAVEN_NOOP_WITH_ARG)) {
			return { aborted: true, goals, skipState };
		}
		if (arg === "--define") {
			const next = args[++i];
			if (next) recordMavenProperty(next, skipState);
			continue;
		}
		if (arg.startsWith("--define=")) {
			recordMavenProperty(arg.slice("--define=".length), skipState);
			continue;
		}
		if (MAVEN_VALUE_FLAGS.has(arg)) {
			i++;
			continue;
		}
		if (matchesFlagOrEq(arg, MAVEN_VALUE_FLAGS) || MAVEN_MULTI_SINGLE_DASH.has(arg) || arg.startsWith("--")) {
			continue;
		}
		if (arg.startsWith("-") && arg.length > 1) {
			const res = scanMavenShortCluster(arg, args, i, skipState);
			if (res.abort) return { aborted: true, goals, skipState };
			i = res.nextIndex;
			continue;
		}
		goals.push(arg);
	}
	return { aborted: false, goals, skipState };
}

function hasMavenGoal(args: readonly string[], goals: readonly string[], requireTestsEnabled = false): boolean {
	const inv = parseMavenInvocation(args);
	if (inv.aborted) return false;
	if (requireTestsEnabled && [...inv.skipState.values()].some(Boolean)) return false;
	return inv.goals.some((goal) => goals.includes(goal));
}

function matchesGradleTaskName(arg: string, tasks: readonly string[]): boolean {
	return tasks.includes(arg) || tasks.some((t) => arg.endsWith(`:${t}`));
}

function canonicalGradleTaskKey(arg: string): string {
	return arg.includes(":") && !arg.startsWith(":") ? `:${arg}` : arg;
}

function gradleProjectPrefix(taskName: string): string {
	return taskName.slice(0, taskName.lastIndexOf(":") + 1);
}

interface GradleTaskDryRunState {
	dryRun: boolean;
	epoch: number;
}

interface GradleExclusionIndex {
	allTests: boolean;
	allChecks: boolean;
	anyScopedTest: boolean;
	anyScopedCheck: boolean;
	scopedExact: Set<string>;
	scopedTestOrCheckPrefixes: Set<string>;
}

interface GradleInvocation {
	aborted: boolean;
	excluded: GradleExclusionIndex;
	taskDryRun: Map<string, GradleTaskDryRunState>;
	globalTestDryRun: boolean;
	globalTestDryRunEpoch: number;
	dryRunEpoch: number;
}

function recordGradleExclusion(excluded: GradleExclusionIndex, rawTask: string): void {
	const key = canonicalGradleTaskKey(rawTask);
	if (!key.includes(":")) {
		if (key === "test") excluded.allTests = true;
		else if (key === "check") excluded.allChecks = true;
		return;
	}
	excluded.scopedExact.add(key);
	const isTest = matchesGradleTaskName(key, ["test"]);
	const isCheck = matchesGradleTaskName(key, ["check"]);
	if (isTest) excluded.anyScopedTest = true;
	if (isCheck) excluded.anyScopedCheck = true;
	if (isTest || isCheck) excluded.scopedTestOrCheckPrefixes.add(gradleProjectPrefix(key));
}

function scanGradleShortCluster(
	arg: string,
	args: readonly string[],
	index: number,
	excluded: GradleExclusionIndex,
): { abort: boolean; nextIndex: number } {
	for (let k = 1; k < arg.length; k++) {
		const ch = arg[k] ?? "";
		if (GRADLE_NOOP_SHORT.has(ch)) return { abort: true, nextIndex: index };
		if (ch === "x") {
			const nextIndex = k < arg.length - 1 ? index : index + 1;
			const task = k < arg.length - 1 ? (arg[k + 1] === "=" ? arg.slice(k + 2) : arg.slice(k + 1)) : args[nextIndex];
			if (task) recordGradleExclusion(excluded, task);
			return { abort: false, nextIndex };
		}
		if (GRADLE_VALUE_SHORT.has(ch)) {
			return { abort: false, nextIndex: k === arg.length - 1 ? index + 1 : index };
		}
	}
	return { abort: false, nextIndex: index };
}

function applyGradleTestDryRun(inv: GradleInvocation, currentTask: string, dryRun: boolean): void {
	inv.dryRunEpoch++;
	if (currentTask === "test") {
		inv.globalTestDryRun = dryRun;
		inv.globalTestDryRunEpoch = inv.dryRunEpoch;
		inv.taskDryRun.set("test", { dryRun, epoch: inv.dryRunEpoch });
		return;
	}
	inv.taskDryRun.set(currentTask, { dryRun, epoch: inv.dryRunEpoch });
}

function parseGradleInvocation(args: readonly string[]): GradleInvocation {
	const inv: GradleInvocation = {
		aborted: false,
		excluded: {
			allTests: false,
			allChecks: false,
			anyScopedTest: false,
			anyScopedCheck: false,
			scopedExact: new Set<string>(),
			scopedTestOrCheckPrefixes: new Set<string>(),
		},
		taskDryRun: new Map<string, GradleTaskDryRunState>(),
		globalTestDryRun: false,
		globalTestDryRunEpoch: 0,
		dryRunEpoch: 0,
	};
	let currentTask: string | null = null;
	let afterDoubleDash = false;
	for (let i = 0; i < args.length; i++) {
		const arg = args[i] ?? "";
		if (arg === "--test-dry-run" || arg === "--no-test-dry-run") {
			if (currentTask === null) return { ...inv, aborted: true };
			applyGradleTestDryRun(inv, currentTask, arg === "--test-dry-run");
			continue;
		}
		if (GRADLE_TASK_VALUE_OPTIONS.has(arg)) {
			i++;
			continue;
		}
		if (!afterDoubleDash) {
			if (arg === "--") {
				afterDoubleDash = true;
				continue;
			}
			if (GRADLE_NOOP_LONG.has(arg)) return { ...inv, aborted: true };
			if (arg === "--exclude-task") {
				const next = args[++i];
				if (next) recordGradleExclusion(inv.excluded, next);
				continue;
			}
			if (arg.startsWith("--exclude-task=")) {
				recordGradleExclusion(inv.excluded, arg.slice("--exclude-task=".length));
				continue;
			}
			if (GRADLE_VALUE_FLAGS.has(arg)) {
				i++;
				continue;
			}
			if (arg.startsWith("--")) continue;
			if (arg.startsWith("-") && arg.length > 1) {
				const res = scanGradleShortCluster(arg, args, i, inv.excluded);
				if (res.abort) return { ...inv, aborted: true };
				i = res.nextIndex;
				continue;
			}
		} else if (arg.startsWith("-")) {
			continue;
		}
		const key = canonicalGradleTaskKey(arg);
		if (!inv.taskDryRun.has(key)) {
			const isTestTask = matchesGradleTaskName(key, ["test"]);
			inv.taskDryRun.set(key, {
				dryRun: isTestTask ? inv.globalTestDryRun : false,
				epoch: isTestTask ? inv.globalTestDryRunEpoch : 0,
			});
		}
		currentTask = key;
	}
	return inv;
}

function isGradleTaskExcluded(taskName: string, excluded: GradleExclusionIndex): boolean {
	const taskIsCheck = taskName === "check" || taskName.endsWith(":check");
	const taskScoped = taskName.includes(":");
	if (taskIsCheck) {
		if (excluded.allTests || excluded.allChecks) return true;
		if (!taskScoped) return excluded.anyScopedTest || excluded.anyScopedCheck;
		return excluded.scopedTestOrCheckPrefixes.has(gradleProjectPrefix(taskName));
	}
	if (excluded.allTests) return true;
	if (taskScoped) return excluded.scopedExact.has(taskName);
	return excluded.anyScopedTest;
}

function effectiveGradleTaskDryRun(taskName: string, inv: GradleInvocation): boolean | undefined {
	const state = inv.taskDryRun.get(taskName);
	if (!state) return undefined;
	if (matchesGradleTaskName(taskName, ["test"]) && inv.globalTestDryRunEpoch > state.epoch) {
		return inv.globalTestDryRun;
	}
	return state.dryRun;
}

function isGradleTaskDryRun(taskName: string, inv: GradleInvocation): boolean {
	if (effectiveGradleTaskDryRun(taskName, inv) === true) return true;
	if (taskName === "test" || taskName === "check") {
		return inv.globalTestDryRun || effectiveGradleTaskDryRun(":test", inv) === true;
	}
	if (!taskName.endsWith(":check")) return false;
	const companionTest = `${gradleProjectPrefix(taskName)}test`;
	const explicit = effectiveGradleTaskDryRun(companionTest, inv);
	return explicit !== undefined ? explicit : inv.globalTestDryRun;
}

function hasGradleTask(args: readonly string[], tasks: readonly string[], disallowExcludedTests = false): boolean {
	const inv = parseGradleInvocation(args);
	if (inv.aborted) return false;
	for (const taskName of inv.taskDryRun.keys()) {
		if (!matchesGradleTaskName(taskName, tasks)) continue;
		if (disallowExcludedTests && (isGradleTaskDryRun(taskName, inv) || isGradleTaskExcluded(taskName, inv.excluded))) {
			continue;
		}
		return true;
	}
	return false;
}

async function readJavaBuildText(appPath: string): Promise<string> {
	const buildSystem = await detectBuildSystem(appPath);
	if (!buildSystem.configPath) return "";
	return (await readText(path.join(appPath, buildSystem.configPath))) ?? "";
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Detect the build system (Maven or Gradle)
 */
async function detectBuildSystem(
	appPath: string,
): Promise<{ type: "maven" | "gradle"; configPath: string } | { type: null; configPath: null }> {
	if (await fileExists(path.join(appPath, "pom.xml"))) {
		return { type: "maven", configPath: "pom.xml" };
	}
	if (await fileExists(path.join(appPath, "build.gradle"))) {
		return { type: "gradle", configPath: "build.gradle" };
	}
	if (await fileExists(path.join(appPath, "build.gradle.kts"))) {
		return { type: "gradle", configPath: "build.gradle.kts" };
	}
	return { type: null, configPath: null };
}

// ============================================================================
// Java-Specific Check Runners
// ============================================================================

const javaSpecificRunners: Record<string, CheckRunner> = {
	// =========================================================================
	// STYLE & VALIDATION (Java-specific)
	// =========================================================================

	"linter-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		// Check for Checkstyle
		if (
			(await fileExists(path.join(appPath, "checkstyle.xml"))) ||
			(await fileExists(path.join(appPath, "config/checkstyle/checkstyle.xml")))
		) {
			return { pass: true, tool: "Checkstyle", configPath: "checkstyle.xml" };
		}

		// Check for PMD
		if ((await fileExists(path.join(appPath, "pmd.xml"))) || (await fileExists(path.join(appPath, "ruleset.xml")))) {
			return { pass: true, tool: "PMD", configPath: "pmd.xml" };
		}

		// Check for SpotBugs
		if (await fileExists(path.join(appPath, "spotbugs-exclude.xml"))) {
			return {
				pass: true,
				tool: "SpotBugs",
				configPath: "spotbugs-exclude.xml",
			};
		}

		// Check build config for linting plugins
		if (buildSystem.type === "maven") {
			const pom = await readText(path.join(appPath, "pom.xml"));
			if (pom?.includes("checkstyle") || pom?.includes("spotbugs") || pom?.includes("pmd")) {
				return { pass: true, details: "Linting plugin in pom.xml" };
			}
		}

		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(appPath, buildSystem.configPath));
			if (buildFile?.includes("checkstyle") || buildFile?.includes("spotbugs") || buildFile?.includes("pmd")) {
				return { pass: true, details: "Linting plugin in build.gradle" };
			}
		}

		return {
			pass: false,
			details: "No linter configured (Checkstyle/SpotBugs recommended)",
		};
	},

	"type-checker-strict": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (buildSystem.type) {
			return {
				pass: true,
				tool: "Java compiler",
				details: "Java is statically typed",
			};
		}

		return { pass: false, details: "No build configuration found" };
	},

	"formatter-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		// Check for Google Java Format config
		if (await fileExists(path.join(appPath, ".google-java-format"))) {
			return { pass: true, tool: "google-java-format" };
		}

		// Check for Spotless
		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(appPath, buildSystem.configPath));
			if (buildFile?.includes("spotless")) {
				return { pass: true, tool: "Spotless" };
			}
		}

		if (buildSystem.type === "maven") {
			const pom = await readText(path.join(appPath, "pom.xml"));
			if (pom?.includes("spotless") || pom?.includes("formatter-maven-plugin")) {
				return { pass: true, tool: "Spotless/Formatter Maven Plugin" };
			}
		}

		// Check for EditorConfig (general but useful)
		if (await fileExists(path.join(appPath, ".editorconfig"))) {
			return {
				pass: true,
				tool: "EditorConfig",
				details: "Partial formatting",
			};
		}

		return {
			pass: false,
			details: "No formatter configured (Spotless recommended)",
		};
	},

	"no-lint-ignores": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["java"], /@SuppressWarnings\b/);
		return {
			pass: count < 20,
			details: `${count} @SuppressWarnings annotations`,
		};
	},

	"no-unsafe-types": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(
			ctx.app.path,
			["java"],
			/\b(?:sun\.misc\.Unsafe|jdk\.internal\.misc\.Unsafe)\b/,
		);
		return {
			pass: count < 5,
			details: `${count} Unsafe references`,
		};
	},

	"strict-mode": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		if (buildSystem.type === "maven") {
			const pom = await readText(path.join(appPath, "pom.xml"));
			if (pom?.includes("-Werror") || pom?.includes("failOnWarning")) {
				return { pass: true, details: "Warnings as errors enabled" };
			}
		}

		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(appPath, buildSystem.configPath));
			if (buildFile?.includes("-Werror") || buildFile?.includes("failOnWarning")) {
				return { pass: true, details: "Warnings as errors enabled" };
			}
		}

		return { pass: false, details: "No strict mode (consider -Werror)" };
	},

	"zero-lint-errors": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return {
				pass: true,
				skipped: true,
				details: "Skipped via --static-only",
			};
		}
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system found" };
		}

		try {
			if (buildSystem.type === "maven") {
				await runCommand(180000)`cd ${ctx.app.path} && mvn compile -q 2>&1`;
			} else {
				await runCommand(180000)`cd ${ctx.app.path} && ./gradlew compileJava -q 2>&1`;
			}
			return { pass: true, details: "Compilation clean" };
		} catch {
			return { pass: false, details: "Compilation has warnings/errors" };
		}
	},

	// =========================================================================
	// BUILD SYSTEM (Java-specific)
	// =========================================================================

	"dependency-manifest": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (buildSystem.type) {
			return {
				pass: true,
				tool: buildSystem.type === "maven" ? "Maven" : "Gradle",
				configPath: buildSystem.configPath,
			};
		}

		return { pass: false, details: "No pom.xml or build.gradle found" };
	},

	"package-json-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);
		return {
			pass: Boolean(buildSystem.type),
			details: buildSystem.type ? `${buildSystem.configPath} found` : "No build config",
		};
	},

	"lockfile-exists": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		// Gradle lock file
		if (await fileExists(path.join(appPath, "gradle.lockfile"))) {
			return { pass: true, tool: "Gradle", configPath: "gradle.lockfile" };
		}

		// Maven doesn't have a lockfile by default, but check for enforcer
		const pom = await readText(path.join(appPath, "pom.xml"));
		if (pom?.includes("maven-enforcer-plugin") || pom?.includes("dependencyConvergence")) {
			return {
				pass: true,
				tool: "Maven Enforcer",
				details: "Dependency convergence enforced",
			};
		}

		// Check for dependency lock config in gradle
		const buildFile =
			(await readText(path.join(appPath, "build.gradle"))) || (await readText(path.join(appPath, "build.gradle.kts")));
		if (buildFile?.includes("dependencyLocking")) {
			return {
				pass: true,
				tool: "Gradle",
				details: "Locking enabled but file missing",
			};
		}

		return { pass: false, details: "No lockfile (Maven doesn't require one)" };
	},

	"build-defined": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		if (buildSystem.type === "maven") {
			return { pass: true, details: "mvn package" };
		}

		if (buildSystem.type === "gradle") {
			return { pass: true, details: "./gradlew build" };
		}

		const readme = await readText(path.join(appPath, "README.md"));
		if (readme?.includes("mvn") || readme?.includes("gradle")) {
			return { pass: true, details: "Build command documented" };
		}

		return { pass: false, details: "No build command" };
	},

	"deps-installed": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return {
				pass: true,
				skipped: true,
				details: "Skipped via --static-only",
			};
		}
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system" };
		}

		try {
			if (buildSystem.type === "maven") {
				await runCommand()`cd ${ctx.app.path} && mvn dependency:resolve -q 2>&1`;
			} else {
				await runCommand()`cd ${ctx.app.path} && ./gradlew dependencies --quiet 2>&1`;
			}
			return { pass: true, details: "Dependencies resolved" };
		} catch {
			return { pass: false, details: "Dependency resolution failed" };
		}
	},

	"build-succeeds": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipBuild) {
			return { pass: true, skipped: true, details: "Skipped via --skip-build" };
		}

		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system" };
		}

		try {
			if (buildSystem.type === "maven") {
				await runCommand(300000)`cd ${ctx.app.path} && mvn package -DskipTests -q 2>&1`;
			} else {
				await runCommand(300000)`cd ${ctx.app.path} && ./gradlew build -x test -q 2>&1`;
			}
			return { pass: true, details: "Build succeeded" };
		} catch {
			return { pass: false, details: "Build failed" };
		}
	},

	"reproducible-builds": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system" };
		}

		const hasDocker = await fileExists(path.join(appPath, "Dockerfile"));
		const hasNix = await fileExists(path.join(appPath, "flake.nix"));
		const hasGradleLock = await fileExists(path.join(appPath, "gradle.lockfile"));
		const hasGradleWrapper = await fileExists(path.join(appPath, "gradle/wrapper/gradle-wrapper.properties"));
		const hasMavenWrapper = await fileExists(path.join(appPath, ".mvn/wrapper/maven-wrapper.properties"));

		if (hasNix) {
			return { pass: true, details: "Nix flake" };
		}

		if (hasDocker && (hasGradleWrapper || hasMavenWrapper)) {
			return { pass: true, details: "Docker + wrapper" };
		}

		if (hasGradleLock && hasGradleWrapper) {
			return { pass: true, details: "Gradle lockfile + wrapper" };
		}

		if (hasMavenWrapper) {
			return { pass: true, details: "Maven wrapper", confidence: 70 };
		}

		if (hasGradleWrapper) {
			return { pass: true, details: "Gradle wrapper", confidence: 70 };
		}

		return { pass: false, details: "No reproducibility guarantees" };
	},

	// =========================================================================
	// TESTING (Java-specific)
	// =========================================================================

	"tests-exist": async (ctx: CheckContext): Promise<CheckResult> => {
		const testDirs = ["src/test/java", "src/test/kotlin", "test"];

		for (const dir of testDirs) {
			if (dirExists(path.join(ctx.app.path, dir))) {
				return { pass: true, details: `${dir}/ found` };
			}
		}

		const found = await hasMatchingFile(ctx.app.path, (name) => /(?:Tests?|IT)\.java$/.test(name));
		if (found) {
			return { pass: true, details: "Test files found" };
		}

		return { pass: false, details: "No test files found" };
	},

	"tests-pass": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipTests) {
			return { pass: true, skipped: true, details: "Skipped via --skip-tests" };
		}

		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system" };
		}

		const res = await runCachedCommand(ctx, `${buildSystem.type}-test`, async () => {
			if (buildSystem.type === "maven") {
				await runCommand(300000)`cd ${ctx.app.path} && mvn test -q 2>&1`;
			} else {
				await runCommand(300000)`cd ${ctx.app.path} && ./gradlew test -q 2>&1`;
			}
		});
		return res.ok ? { pass: true, details: "All tests pass" } : { pass: false, details: "Tests failed" };
	},

	"integration-tests": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;

		// Check for integration test directories
		if (dirExists(path.join(appPath, "src/integrationTest")) || dirExists(path.join(appPath, "src/it"))) {
			return { pass: true, details: "Integration test directory found" };
		}

		// Check for IT suffix files
		if (await hasMatchingFile(appPath, (name) => name.endsWith("IT.java"))) {
			return { pass: true, details: "*IT.java files found" };
		}

		// Check build config for integration test task
		const buildSystem = await detectBuildSystem(appPath);
		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(appPath, buildSystem.configPath));
			if (buildFile?.includes("integrationTest")) {
				return { pass: true, details: "integrationTest task configured" };
			}
		}

		if (buildSystem.type === "maven") {
			const pom = await readText(path.join(appPath, "pom.xml"));
			if (pom?.includes("failsafe-maven-plugin")) {
				return { pass: true, details: "Failsafe plugin configured" };
			}
		}

		return { pass: false, details: "No integration tests" };
	},

	"test-coverage": async (ctx: CheckContext): Promise<CheckResult> => {
		const appPath = ctx.app.path;
		const buildSystem = await detectBuildSystem(appPath);

		if (buildSystem.type === "maven") {
			const pom = await readText(path.join(appPath, "pom.xml"));
			if (pom?.includes("jacoco")) {
				return { pass: true, tool: "JaCoCo" };
			}
		}

		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(appPath, buildSystem.configPath));
			if (buildFile?.includes("jacoco")) {
				return { pass: true, tool: "JaCoCo" };
			}
		}

		// Check CI for coverage
		const workflowsDir = path.join(ctx.repoRoot, ".github/workflows");
		if (dirExists(workflowsDir)) {
			try {
				const files = fs.readdirSync(workflowsDir);
				for (const file of files) {
					const content = await readText(path.join(workflowsDir, file));
					if (content?.includes("jacoco") || content?.includes("codecov")) {
						return { pass: true, details: "Coverage in CI" };
					}
				}
			} catch {
				// Ignore
			}
		}

		return {
			pass: false,
			details: "No coverage configured (JaCoCo recommended)",
		};
	},

	"tests-fast": async (ctx: CheckContext): Promise<CheckResult> => {
		if (ctx.options.staticOnly) {
			return { pass: true, skipped: true, details: "Skipped via --static-only" };
		}
		if (ctx.options.skipTests) {
			return { pass: true, skipped: true, details: "Skipped via --skip-tests" };
		}

		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (!buildSystem.type) {
			return { pass: false, details: "No build system" };
		}

		const res = await runCachedCommand(ctx, `${buildSystem.type}-test`, async () => {
			if (buildSystem.type === "maven") {
				await runCommand(300000)`cd ${ctx.app.path} && mvn test -q 2>&1`;
			} else {
				await runCommand(300000)`cd ${ctx.app.path} && ./gradlew test -q 2>&1`;
			}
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
	// OBSERVABILITY (Java-specific console output)
	// =========================================================================

	"console-logs-minimal": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["java"], /\bSystem\.(?:out|err)\.print/);
		return {
			pass: count < 20,
			details: `${count} System.out/err.print calls`,
		};
	},

	// =========================================================================
	// CI (Java-specific test commands)
	// =========================================================================

	"ci-runs-tests": async (ctx: CheckContext): Promise<CheckResult> => {
		const appWorkflows = path.join(ctx.app.path, ".github/workflows");
		const repoWorkflows = path.join(ctx.repoRoot, ".github/workflows");
		const workflowsDir = dirExists(appWorkflows) ? appWorkflows : repoWorkflows;

		if (!dirExists(workflowsDir)) {
			return { pass: false, details: "No CI workflows" };
		}

		const buildSystem = await detectBuildSystem(ctx.app.path);
		const allowMaven = buildSystem.type === "maven" || buildSystem.type === null;
		const allowGradle = buildSystem.type === "gradle" || buildSystem.type === null;
		const found = await hasWorkflowCommand(
			workflowsDir,
			(cmd, args) =>
				(allowMaven && isMavenCmd(cmd) && hasMavenGoal(args, ["test", "verify"], true)) ||
				(allowGradle && isGradleCmd(cmd) && hasGradleTask(args, ["test", "check"], true)),
		);
		return { pass: found, details: found ? "Tests in CI" : "No tests in CI" };
	},

	// =========================================================================
	// TASK DISCOVERY (Java-specific)
	// =========================================================================

	"npm-scripts": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (buildSystem.type === "maven") {
			return { pass: true, details: "Maven lifecycle phases" };
		}

		if (buildSystem.type === "gradle") {
			if (ctx.options.staticOnly) {
				return {
					pass: true,
					tool: "Gradle",
					details: "Gradle build file present (skipped task listing via --static-only)",
				};
			}
			try {
				const result = await runCommand()`cd ${ctx.app.path} && ./gradlew tasks --quiet 2>&1 | head -20`;
				const tasks = result
					.text()
					.split("\n")
					.filter((l) => l.trim()).length;
				return { pass: true, details: `${tasks}+ Gradle tasks` };
			} catch {
				return { pass: true, tool: "Gradle", details: "Tasks available" };
			}
		}

		return findTaskRunner(ctx.app.path);
	},

	"watch-mode": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);

		if (buildSystem.type === "gradle") {
			const buildFile = await readText(path.join(ctx.app.path, buildSystem.configPath));
			if (buildFile?.includes("continuous") || buildFile?.includes("--continuous")) {
				return {
					pass: true,
					tool: "Gradle continuous",
					details: "--continuous flag",
				};
			}
		}

		// Check for Spring Boot DevTools
		const pom = await readText(path.join(ctx.app.path, "pom.xml"));
		const gradle = await readText(path.join(ctx.app.path, "build.gradle"));

		if (pom?.includes("spring-boot-devtools") || gradle?.includes("spring-boot-devtools")) {
			return { pass: true, tool: "Spring DevTools" };
		}

		// Check README for watch instructions
		const readme = await readText(path.join(ctx.app.path, "README.md"));
		if (readme?.includes("--continuous") || readme?.includes("watch")) {
			return { pass: true, details: "Watch mode documented" };
		}

		return {
			pass: false,
			details: "No watch mode (consider Gradle --continuous)",
		};
	},

	// =========================================================================
	// DOCUMENTATION (Java-specific)
	// =========================================================================

	"inline-docs": async (ctx: CheckContext): Promise<CheckResult> => {
		const count = await countSourceMatches(ctx.app.path, ["java"], /\/\*\*/);
		return {
			pass: count > 10,
			details: `${count} Javadoc comments`,
		};
	},

	// =========================================================================
	// PARITY CHECKS (testing, security, task discovery, product)
	// =========================================================================

	"test-isolation": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildText = await readJavaBuildText(ctx.app.path);
		for (const lib of ["testcontainers", "mockito", "wiremock"]) {
			if (buildText.toLowerCase().includes(lib)) {
				return {
					pass: true,
					tool: lib,
					details: "Test isolation library configured",
				};
			}
		}
		return { pass: true, skipped: true, details: "Test isolation not verified" };
	},

	"auth-implementation": async (ctx: CheckContext): Promise<CheckResult> => {
		const lower = (await readJavaBuildText(ctx.app.path)).toLowerCase();
		for (const lib of ["spring-security", "oauth2", "jjwt", "java-jwt", "keycloak", "shiro"]) {
			if (lower.includes(lib)) {
				return { pass: true, tool: lib };
			}
		}
		return { pass: false, details: "No auth implementation detected" };
	},

	"audit-logging": async (ctx: CheckContext): Promise<CheckResult> => {
		const lower = (await readJavaBuildText(ctx.app.path)).toLowerCase();
		for (const lib of ["envers", "javers", "audit-log"]) {
			if (lower.includes(lib)) {
				return { pass: true, tool: lib };
			}
		}
		if (await hasMatchingFile(ctx.app.path, (name) => /AuditLog|audit\.java$/i.test(name))) {
			return { pass: true, details: "Custom audit implementation" };
		}
		return { pass: false, details: "No audit logging configured" };
	},

	"common-aliases": async (ctx: CheckContext): Promise<CheckResult> => {
		const buildSystem = await detectBuildSystem(ctx.app.path);
		if (buildSystem.type === "maven" || buildSystem.type === "gradle") {
			return {
				pass: true,
				configPath: buildSystem.configPath,
				details: `Standard ${buildSystem.type} lifecycle`,
			};
		}
		const makefile = (await readText(path.join(ctx.app.path, "Makefile"))) ?? "";
		const commonTargets = ["build", "test", "lint", "run", "clean"];
		const found = commonTargets.filter((t) => makefile.includes(`${t}:`));
		if (found.length >= 3) {
			return {
				pass: true,
				configPath: "Makefile",
				details: `Has: ${found.join(", ")}`,
			};
		}
		return { pass: false, details: `Only ${found.length}/5 common aliases` };
	},

	"ci-tasks-aligned": async (ctx: CheckContext): Promise<CheckResult> => {
		const appWorkflows = path.join(ctx.app.path, ".github/workflows");
		const repoWorkflows = path.join(ctx.repoRoot, ".github/workflows");
		const workflowsDir = dirExists(appWorkflows) ? appWorkflows : repoWorkflows;
		if (!dirExists(workflowsDir)) {
			return { pass: false, details: "CI workflows missing" };
		}
		const buildSystem = await detectBuildSystem(ctx.app.path);
		if (buildSystem.type === null) {
			return { pass: false, details: "Build file missing" };
		}
		const hasMakefile = await fileExists(path.join(ctx.app.path, "Makefile"));
		const aligned = await hasWorkflowCommand(workflowsDir, (cmd, args) => {
			if (buildSystem.type === "maven" && isMavenCmd(cmd)) {
				return hasMavenGoal(args, ["test", "verify", "package", "compile"]);
			}
			if (buildSystem.type === "gradle" && isGradleCmd(cmd)) {
				return hasGradleTask(args, ["test", "check", "build", "assemble"]);
			}
			return hasMakefile && cmd === "make" && hasMakeTarget(args, ["test", "build", "lint"]);
		});
		if (aligned) {
			return {
				pass: true,
				details: `CI workflows invoke ${buildSystem.type} tasks`,
			};
		}
		return { pass: false, details: `CI workflows do not invoke ${buildSystem.type} tasks` };
	},

	"ab-testing": async (ctx: CheckContext): Promise<CheckResult> => {
		const lower = (await readJavaBuildText(ctx.app.path)).toLowerCase();
		for (const lib of ["growthbook", "optimizely", "statsig", "launchdarkly", "unleash"]) {
			if (lower.includes(lib)) {
				return { pass: true, tool: lib };
			}
		}
		return { pass: false, details: "No A/B testing library detected" };
	},
};

// ============================================================================
// Adapter Export
// ============================================================================

/**
 * Java language adapter
 * Uses shared checks for common patterns (README, CI, security)
 * and Java-specific checks for language-specific patterns
 */
export const javaAdapter = createLanguageAdapter({
	language: "java",
	displayName: "Java",
	runners: javaSpecificRunners,
});
