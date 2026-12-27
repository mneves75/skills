/**
 * @fileoverview Adapter base factory
 * @module kb-tools/lib/adapters/base
 *
 * @description
 * Factory for creating language adapters with automatic fallback to shared checks.
 * Reduces boilerplate by allowing adapters to only implement language-specific checks
 * while inheriting common patterns from the shared check library.
 */

import { readdir } from "node:fs/promises";
import path from "node:path";
import type { CheckResult, CheckRunner, LanguageAdapter } from "../check-registry.js";
import { sharedChecks } from "../checks/shared.js";
import { fileExists, readBoundedText } from "../files.js";
import type { Language } from "../language-detection.js";

// ============================================================================
// Types
// ============================================================================

/**
 * Configuration for creating a language adapter
 */
export interface AdapterConfig {
	/** Language identifier */
	language: Language;
	/** Human-readable display name */
	displayName: string;
	/** Language-specific check runners */
	runners: Record<string, CheckRunner>;
}

// ============================================================================
// Factory Function
// ============================================================================

/**
 * Creates a language adapter with automatic fallback to shared checks.
 *
 * Language-specific checks take precedence over shared checks with the same ID.
 * This allows adapters to override common patterns when needed while still
 * benefiting from shared implementations for truly universal checks.
 *
 * @example
 * ```typescript
 * const goAdapter = createLanguageAdapter({
 *   language: "go",
 *   displayName: "Go",
 *   runners: {
 *     "linter-exists": async (ctx) => { ... },
 *     "type-checker-strict": async (ctx) => { ... },
 *   },
 * });
 * ```
 */
export function createLanguageAdapter(config: AdapterConfig): LanguageAdapter {
	const { language, displayName, runners } = config;

	return {
		language,
		displayName,

		getRunner(checkId: string): CheckRunner | undefined {
			// Language-specific runners take precedence
			if (runners[checkId]) {
				return runners[checkId];
			}

			// Fall back to shared checks
			if (sharedChecks[checkId]) {
				return sharedChecks[checkId];
			}

			return undefined;
		},
	};
}

// ============================================================================
// Source scanning
// ============================================================================

/** Directories that hold vendored, generated or environment files, not the project's own code. */
const SCAN_SKIP_DIRS = new Set([
	"node_modules",
	"vendor",
	"venv",
	"dist",
	"build",
	"target",
	"__pycache__",
	"site-packages",
]);

/**
 * A string literal (group 1) or a comment running to the end of the line. Scanning left to right,
 * strings before the comment are blanked and the comment is kept whole, quotes included.
 */
// shortcut: multi-line strings, and a stray quote before a comment that holds another quote (a regex literal `/'/` or
// JSX text "Don't"), are misread; use a tokenizer if they skew counts.
const PYTHON_STRING_OR_COMMENT = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|#.*/g;
const C_STRING_OR_COMMENT = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|\/[/*].*/g;

export interface SourceScanOptions {
	excludeFile?: (filename: string) => boolean;
	includeFile?: (filename: string) => boolean;
}

/** Files under `dir` with one of `extensions`; skipped and hidden directories are never entered, symlinks never followed. */
async function* sourceFiles(
	dir: string,
	extensions: ReadonlySet<string>,
	options?: SourceScanOptions,
): AsyncGenerator<string> {
	const entries = await readdir(dir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(dir, entry.name);
		if (entry.isDirectory()) yield* sourceFiles(full, extensions, options);
		else if (
			entry.isFile() &&
			extensions.has(path.extname(entry.name).slice(1)) &&
			(!options?.includeFile || options.includeFile(entry.name)) &&
			!options?.excludeFile?.(entry.name)
		) {
			yield full;
		}
	}
}

/**
 * Return true when any regular file under `root` matches `predicate`.
 * Hidden directories, SCAN_SKIP_DIRS, and symlinks are skipped.
 */
export async function hasMatchingFile(root: string, predicate: (filename: string) => boolean): Promise<boolean> {
	const entries = await readdir(root, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(root, entry.name);
		if (entry.isDirectory()) {
			if (await hasMatchingFile(full, predicate)) return true;
		} else if (entry.isFile() && predicate(entry.name)) {
			return true;
		}
	}
	return false;
}

function stripStringLiterals(line: string, file: string): string {
	const code = file.endsWith(".py") || file.endsWith(".pyi") ? PYTHON_STRING_OR_COMMENT : C_STRING_OR_COMMENT;
	return line.replace(code, (match, literal) => (literal === undefined ? match : '""'));
}

export const LINE_SPLIT_RE = /\r\n|\r|\n|\u2028|\u2029/;

const MAKEFILE_TARGET_RE = /^[\w%$][\w./ \t%$()-]*:(?!:*=)/;

/**
 * Return true when any regular file under `root` matching `predicate` has a line matching `pattern`.
 * Hidden directories, SCAN_SKIP_DIRS, symlinks, and files larger than MAX_SCAN_BYTES are skipped.
 */
export async function hasMatchingFileContent(
	root: string,
	predicate: (filename: string) => boolean,
	pattern: RegExp,
): Promise<boolean> {
	const entries = await readdir(root, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(root, entry.name);
		if (entry.isDirectory()) {
			if (await hasMatchingFileContent(full, predicate, pattern)) return true;
		} else if (entry.isFile() && predicate(entry.name)) {
			const text = await readBoundedText(full);
			if (text === null) continue;
			for (const line of text.split(LINE_SPLIT_RE)) {
				if (pattern.test(line)) return true;
			}
		}
	}
	return false;
}

/**
 * Count source lines under `root` matching `pattern` in files with the given extensions.
 * String literals are ignored. Hidden directories (`.git`, `.venv`) and SCAN_SKIP_DIRS are not scanned; unreadable files are skipped.
 */
export async function countSourceMatches(
	root: string,
	extensions: readonly string[],
	pattern: RegExp,
	options?: SourceScanOptions,
): Promise<number> {
	let count = 0;
	for await (const file of sourceFiles(root, new Set(extensions), options)) {
		const text = await readBoundedText(file);
		if (text === null) continue;
		for (const line of text.split(LINE_SPLIT_RE)) {
			if (pattern.test(stripStringLiterals(line, file))) count++;
		}
	}
	return count;
}

/**
 * Return true when any source line under `root` matches `pattern`.
 * Short-circuits on first match; string literals, hidden dirs, SCAN_SKIP_DIRS, and symlinks are skipped.
 */
export async function hasSourceMatch(
	root: string,
	extensions: readonly string[],
	pattern: RegExp,
	options?: SourceScanOptions,
): Promise<boolean> {
	for await (const file of sourceFiles(root, new Set(extensions), options)) {
		const text = await readBoundedText(file);
		if (text === null) continue;
		for (const line of text.split(LINE_SPLIT_RE)) {
			if (pattern.test(stripStringLiterals(line, file))) return true;
		}
	}
	return false;
}

/**
 * Return true when any regular `.yml`/`.yaml` file directly inside `workflowsDir` has a line matching `pattern`.
 */
export async function hasWorkflowMatch(
	workflowsDir: string,
	pattern: RegExp | ((line: string) => boolean),
): Promise<boolean> {
	const entries = await readdir(workflowsDir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (!entry.isFile()) continue;
		if (!entry.name.endsWith(".yml") && !entry.name.endsWith(".yaml")) continue;
		const text = await readBoundedText(path.join(workflowsDir, entry.name));
		if (text === null) continue;
		for (const line of text.split(LINE_SPLIT_RE)) {
			const matched = typeof pattern === "function" ? pattern(line) : pattern.test(line);
			if (matched) return true;
		}
	}
	return false;
}

interface ShellToken {
	text: string;
	isEnv: boolean;
}

function isIdentStart(ch: string): boolean {
	return (ch >= "A" && ch <= "Z") || (ch >= "a" && ch <= "z") || ch === "_";
}

function isIdentChar(ch: string): boolean {
	return isIdentStart(ch) || (ch >= "0" && ch <= "9");
}

function isLineBreak(ch: string): boolean {
	return ch === "\n" || ch === "\r" || ch === "\u2028" || ch === "\u2029";
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function collectStepRuns(steps: unknown, seen: Set<object>, out: string[]): void {
	if (!Array.isArray(steps) || seen.has(steps)) return;
	seen.add(steps);
	for (const step of steps) {
		if (!isPlainRecord(step) || seen.has(step)) continue;
		seen.add(step);
		if (Object.hasOwn(step, "run") && typeof step["run"] === "string") {
			out.push(step["run"]);
		}
	}
}

function extractWorkflowRunScripts(parsed: unknown): string[] {
	const out: string[] = [];
	const seen = new Set<object>();
	const docs = Array.isArray(parsed) ? parsed : [parsed];
	for (const doc of docs) {
		if (!isPlainRecord(doc) || seen.has(doc)) continue;
		seen.add(doc);
		if (Object.hasOwn(doc, "steps")) {
			collectStepRuns(doc["steps"], seen, out);
		}
		if (Object.hasOwn(doc, "runs")) {
			const runs = doc["runs"];
			if (isPlainRecord(runs) && !seen.has(runs) && Object.hasOwn(runs, "steps")) {
				seen.add(runs);
				collectStepRuns(runs["steps"], seen, out);
			}
		}
		if (Object.hasOwn(doc, "jobs")) {
			const jobs = doc["jobs"];
			if (isPlainRecord(jobs) && !seen.has(jobs)) {
				seen.add(jobs);
				for (const jobName of Object.keys(jobs)) {
					const job = jobs[jobName];
					if (!isPlainRecord(job) || seen.has(job)) continue;
					seen.add(job);
					if (Object.hasOwn(job, "steps")) {
						collectStepRuns(job["steps"], seen, out);
					}
				}
			}
		}
	}
	return out;
}

function splitShellCommands(script: string): ShellToken[][] {
	const commands: ShellToken[][] = [];
	let current: ShellToken[] = [];
	let text = "";
	let inToken = false;
	let quote: "" | "'" | '"' = "";
	let envPrefixValid = true;
	let isEnv = false;

	const flushToken = (): void => {
		if (!inToken) return;
		current.push({ text, isEnv });
		text = "";
		inToken = false;
		envPrefixValid = true;
		isEnv = false;
	};
	const flushCommand = (): void => {
		flushToken();
		if (current.length > 0) {
			commands.push(current);
			current = [];
		}
	};

	for (let i = 0; i < script.length; i++) {
		const ch = script[i] ?? "";
		const next = script[i + 1] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			else text += ch;
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && i + 1 < script.length) {
				if (next === "\r" && script[i + 2] === "\n") {
					i += 2;
				} else if (next === "\n" || next === "\r") {
					i++;
				} else {
					text += next;
					i++;
				}
			} else if (ch === '"') {
				quote = "";
			} else {
				text += ch;
			}
			continue;
		}
		if (ch === "\\" && i + 1 < script.length) {
			if (next === "\r" && script[i + 2] === "\n") {
				i += 2;
				continue;
			}
			if (next === "\n" || next === "\r") {
				i++;
				continue;
			}
			envPrefixValid = false;
			inToken = true;
			text += next;
			i++;
			continue;
		}
		if (ch === "'" || ch === '"') {
			if (!isEnv) envPrefixValid = false;
			inToken = true;
			quote = ch;
			continue;
		}
		if (ch === "#" && !inToken) {
			while (i + 1 < script.length && !isLineBreak(script[i + 1] ?? "")) i++;
			continue;
		}
		if (isLineBreak(ch)) {
			flushCommand();
			continue;
		}
		if (ch === " " || ch === "\t") {
			flushToken();
			continue;
		}
		if ((ch === "&" && next === "&") || (ch === "|" && next === "|")) {
			flushCommand();
			i++;
			continue;
		}
		if (ch === ";" || ch === "|") {
			flushCommand();
			continue;
		}
		if (!isEnv && envPrefixValid) {
			if (ch === "=" && text.length > 0) {
				isEnv = true;
			} else if (!(text.length === 0 ? isIdentStart(ch) : isIdentChar(ch))) {
				envPrefixValid = false;
			}
		}
		inToken = true;
		text += ch;
	}
	flushCommand();
	return commands;
}

function matchesCommandScript(script: string, predicate: (cmd: string, args: readonly string[]) => boolean): boolean {
	for (const tokens of splitShellCommands(script)) {
		let idx = 0;
		while (idx < tokens.length && tokens[idx]?.isEnv) {
			idx++;
		}
		const cmd = tokens[idx];
		if (
			cmd &&
			predicate(
				cmd.text,
				tokens.slice(idx + 1).map((t) => t.text),
			)
		) {
			return true;
		}
	}
	return false;
}

/**
 * Return true when any regular `.yml`/`.yaml` workflow directly inside `workflowsDir` executes a `run:` command
 * matching `predicate`. Uses Bun.YAML.parse and inspects only step `run` scripts (ignoring `env.run`, `name:`,
 * `id:`, `uses:`, folded non-command text, and quoted multiline strings).
 */
export async function hasWorkflowCommand(
	workflowsDir: string,
	predicate: (cmd: string, args: readonly string[]) => boolean,
): Promise<boolean> {
	const entries = await readdir(workflowsDir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (!entry.isFile()) continue;
		if (!entry.name.endsWith(".yml") && !entry.name.endsWith(".yaml")) continue;
		const text = await readBoundedText(path.join(workflowsDir, entry.name));
		if (text === null) continue;
		let parsed: unknown;
		try {
			parsed = Bun.YAML.parse(text);
		} catch {
			continue;
		}
		for (const script of extractWorkflowRunScripts(parsed)) {
			if (matchesCommandScript(script, predicate)) return true;
		}
	}
	return false;
}

/**
 * Find a task runner an agent can list tasks from: Makefile targets, a justfile, a Taskfile,
 * or one of `extraFiles` (the language's own runners).
 */
export async function findTaskRunner(appPath: string, extraFiles: readonly string[] = []): Promise<CheckResult> {
	// A rule line is `name [name...]:` or `::`; `NAME :=`, `::=` and `:::=` assign variables.
	const makefile = await readBoundedText(path.join(appPath, "Makefile"));
	let targets = 0;
	if (makefile) {
		for (const line of makefile.split(LINE_SPLIT_RE)) {
			if (MAKEFILE_TARGET_RE.test(line)) targets++;
		}
	}
	if (targets > 0)
		return {
			pass: true,
			configPath: "Makefile",
			details: `${targets} Makefile targets`,
		};
	for (const file of ["justfile", "Justfile", "Taskfile.yml", "Taskfile.yaml", ...extraFiles]) {
		if (await fileExists(path.join(appPath, file))) return { pass: true, configPath: file };
	}
	return { pass: false, details: "No task runner configured" };
}
