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

function parseRunDirective(line: string): { indent: number; rest: string } | null {
	let i = 0;
	while (i < line.length && (line[i] === " " || line[i] === "\t")) i++;
	if (line[i] === "-" && (line[i + 1] === " " || line[i + 1] === "\t")) {
		i += 2;
		while (i < line.length && (line[i] === " " || line[i] === "\t")) i++;
	}
	if (!line.startsWith("run:", i)) return null;
	const after = i + 4;
	if (after < line.length && line[after] !== " " && line[after] !== "\t") return null;
	return { indent: i, rest: line.slice(after).trim() };
}

function isBlockScalarHeader(trimmed: string): boolean {
	if (!trimmed || (trimmed[0] !== "|" && trimmed[0] !== ">")) return false;
	let pos = 1;
	let sawChomp = false;
	let sawDigit = false;
	while (pos < trimmed.length) {
		const ch = trimmed[pos] ?? "";
		if (!sawChomp && (ch === "+" || ch === "-")) {
			sawChomp = true;
			pos++;
		} else if (!sawDigit && ch >= "1" && ch <= "9") {
			sawDigit = true;
			pos++;
		} else {
			break;
		}
	}
	if (pos === trimmed.length) return true;
	if (trimmed[pos] !== " " && trimmed[pos] !== "\t") return false;
	while (pos < trimmed.length && (trimmed[pos] === " " || trimmed[pos] === "\t")) pos++;
	return pos === trimmed.length || trimmed[pos] === "#";
}

function unwrapYamlScalar(trimmed: string): string {
	const quote = trimmed[0];
	if (quote !== '"' && quote !== "'") return trimmed;
	let out = "";
	for (let i = 1; i < trimmed.length; i++) {
		const ch = trimmed[i] ?? "";
		if (quote === '"' && ch === "\\" && i + 1 < trimmed.length) {
			const next = trimmed[i + 1] ?? "";
			out += next === "n" ? "\n" : next === "r" ? "\r" : next === "t" ? "\t" : next;
			i++;
			continue;
		}
		if (ch === quote) {
			if (quote === "'" && trimmed[i + 1] === "'") {
				out += "'";
				i++;
				continue;
			}
			const tail = trimmed.slice(i + 1).trimStart();
			return tail === "" || tail[0] === "#" ? out : trimmed;
		}
		out += ch;
	}
	return trimmed;
}

function splitShellCommandLine(line: string): ShellToken[][] {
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

	for (let i = 0; i < line.length; i++) {
		const ch = line[i] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			else text += ch;
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && i + 1 < line.length) {
				text += line[i + 1] ?? "";
				i++;
			} else if (ch === '"') {
				quote = "";
			} else {
				text += ch;
			}
			continue;
		}
		if (ch === "\\" && i + 1 < line.length) {
			envPrefixValid = false;
			inToken = true;
			text += line[i + 1] ?? "";
			i++;
			continue;
		}
		if (ch === "'" || ch === '"') {
			if (!isEnv) envPrefixValid = false;
			inToken = true;
			quote = ch;
			continue;
		}
		if (ch === "#" && !inToken) break;
		if (ch === " " || ch === "\t") {
			flushToken();
			continue;
		}
		const next = line[i + 1] ?? "";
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

function matchesCommandLine(rawLine: string, predicate: (cmd: string, args: readonly string[]) => boolean): boolean {
	for (const tokens of splitShellCommandLine(rawLine)) {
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
 * matching `predicate`. Comments, `name:`/`id:`/`uses:` values, and non-command lines are ignored.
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
		let inRunBlock = false;
		let runIndent = 0;
		for (const line of text.split(LINE_SPLIT_RE)) {
			if (inRunBlock) {
				if (!line.trim()) continue;
				const indent = line.length - line.trimStart().length;
				if (indent > runIndent) {
					if (matchesCommandLine(line, predicate)) return true;
					continue;
				}
				inRunBlock = false;
			}
			const directive = parseRunDirective(line);
			if (!directive) continue;
			if (isBlockScalarHeader(directive.rest)) {
				inRunBlock = true;
				runIndent = directive.indent;
				continue;
			}
			if (matchesCommandLine(unwrapYamlScalar(directive.rest), predicate)) return true;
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
