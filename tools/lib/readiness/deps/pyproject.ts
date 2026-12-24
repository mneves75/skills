/**
 * @fileoverview pyproject.toml dependency parser
 * @module kb-tools/lib/readiness/deps/pyproject
 *
 * @description
 * Parses Python pyproject.toml files (PEP 517/518/621) and Poetry format.
 * Also supports requirements.txt as fallback.
 */

import type {
	Dependency,
	DependencyManifest,
	ManifestType,
} from "./types.js";

// ============================================================================
// Types
// ============================================================================

interface PyProject {
	project?: {
		name?: string;
		version?: string;
		dependencies?: string[];
		"optional-dependencies"?: Record<string, string[]>;
	};
	tool?: {
		poetry?: {
			name?: string;
			version?: string;
			dependencies?: Record<string, string | PoetryDep>;
			"dev-dependencies"?: Record<string, string | PoetryDep>;
			group?: Record<
				string,
				{ dependencies?: Record<string, string | PoetryDep> }
			>;
		};
		uv?: {
			"dev-dependencies"?: string[];
		};
	};
	"build-system"?: {
		requires?: string[];
		"build-backend"?: string;
	};
}

interface PoetryDep {
	version?: string;
	optional?: boolean;
	extras?: string[];
	python?: string;
	git?: string;
	path?: string;
}

// ============================================================================
// Parser
// ============================================================================

/**
 * Parse a pyproject.toml file
 */
export async function parsePyProject(
	filepath: string,
): Promise<DependencyManifest | null> {
	try {
		const file = Bun.file(filepath);
		if (!(await file.exists())) {
			return null;
		}

		const content = await file.text();
		const pyproject = parseToml(content);
		if (!pyproject) return null;

		const dependencies: Dependency[] = [];
		const devDependencies: Dependency[] = [];
		let manifestType: ManifestType = "python-pyproject";
		let name: string | undefined;
		let version: string | undefined;

		// PEP 621 format (project table)
		if (pyproject.project) {
			name = pyproject.project.name;
			version = pyproject.project.version;

			// Parse dependencies
			if (pyproject.project.dependencies) {
				for (const dep of pyproject.project.dependencies) {
					const parsed = parsePep508(dep);
					if (parsed) {
						dependencies.push(parsed);
					}
				}
			}

			// Parse optional dependencies (often used for dev)
			if (pyproject.project["optional-dependencies"]) {
				for (const [group, deps] of Object.entries(
					pyproject.project["optional-dependencies"],
				)) {
					const isDev = ["dev", "test", "testing", "development"].includes(
						group.toLowerCase(),
					);
					for (const dep of deps) {
						const parsed = parsePep508(dep);
						if (parsed) {
							parsed.type = isDev ? "development" : "optional";
							if (isDev) {
								devDependencies.push(parsed);
							} else {
								dependencies.push(parsed);
							}
						}
					}
				}
			}
		}

		// Poetry format
		if (pyproject.tool?.poetry) {
			manifestType = "python-poetry";
			const poetry = pyproject.tool.poetry;
			name = poetry.name ?? name;
			version = poetry.version ?? version;

			// Parse Poetry dependencies
			if (poetry.dependencies) {
				for (const [depName, depSpec] of Object.entries(poetry.dependencies)) {
					if (depName === "python") continue; // Skip Python version constraint
					const dep = parsePoetryDep(depName, depSpec);
					if (dep) {
						dependencies.push(dep);
					}
				}
			}

			// Parse Poetry dev dependencies
			if (poetry["dev-dependencies"]) {
				for (const [depName, depSpec] of Object.entries(
					poetry["dev-dependencies"],
				)) {
					const dep = parsePoetryDep(depName, depSpec);
					if (dep) {
						dep.type = "development";
						devDependencies.push(dep);
					}
				}
			}

			// Parse Poetry groups (e.g., [tool.poetry.group.dev.dependencies])
			if (poetry.group) {
				for (const [groupName, group] of Object.entries(poetry.group)) {
					const isDev = ["dev", "test", "testing", "development"].includes(
						groupName.toLowerCase(),
					);
					if (group.dependencies) {
						for (const [depName, depSpec] of Object.entries(
							group.dependencies,
						)) {
							const dep = parsePoetryDep(depName, depSpec);
							if (dep) {
								dep.type = isDev ? "development" : "optional";
								if (isDev) {
									devDependencies.push(dep);
								} else {
									dependencies.push(dep);
								}
							}
						}
					}
				}
			}
		}

		// UV format dev dependencies
		if (pyproject.tool?.uv?.["dev-dependencies"]) {
			for (const dep of pyproject.tool.uv["dev-dependencies"]) {
				const parsed = parsePep508(dep);
				if (parsed) {
					parsed.type = "development";
					devDependencies.push(parsed);
				}
			}
		}

		return {
			path: filepath,
			type: manifestType,
			name,
			version,
			dependencies,
			devDependencies,
			metadata: {
				buildBackend: pyproject["build-system"]?.["build-backend"],
			},
		};
	} catch {
		return null;
	}
}

/**
 * Parse a requirements.txt file
 */
export async function parseRequirementsTxt(
	filepath: string,
): Promise<DependencyManifest | null> {
	try {
		const file = Bun.file(filepath);
		if (!(await file.exists())) {
			return null;
		}

		const content = await file.text();
		const dependencies: Dependency[] = [];

		for (const line of content.split("\n")) {
			const trimmed = line.trim();

			// Skip empty lines and comments
			if (!trimmed || trimmed.startsWith("#")) continue;

			// Skip options like -r, -e, --index-url
			if (trimmed.startsWith("-")) continue;

			const dep = parsePep508(trimmed);
			if (dep) {
				dependencies.push(dep);
			}
		}

		return {
			path: filepath,
			type: "python-requirements",
			dependencies,
			devDependencies: [],
		};
	} catch {
		return null;
	}
}

// ============================================================================
// Helpers
// ============================================================================

/**
 * Parse a PEP 508 dependency specification
 * Examples: "requests>=2.28.0", "numpy[all]>=1.24", "mypy ; extra == 'dev'"
 */
function parsePep508(spec: string): Dependency | null {
	// Remove extras and environment markers for basic parsing
	let name = spec;
	let version = "*";

	// Remove environment markers
	const markerIndex = spec.indexOf(";");
	if (markerIndex !== -1) {
		name = spec.substring(0, markerIndex).trim();
	}

	// Remove extras
	const extrasMatch = name.match(/^([a-zA-Z0-9_.-]+)\[/);
	if (extrasMatch) {
		name = extrasMatch[1] ?? name;
		const bracketEnd = spec.indexOf("]");
		if (bracketEnd !== -1) {
			const afterBracket = spec.substring(bracketEnd + 1).trim();
			// Extract version from after extras
			const versionMatch = afterBracket.match(/^([><=!~]+[\d.]+)/);
			if (versionMatch?.[1]) {
				version = versionMatch[1];
			}
		}
	} else {
		// Parse version constraint
		const versionMatch = name.match(/^([a-zA-Z0-9_.-]+)([><=!~].+)$/);
		if (versionMatch) {
			name = versionMatch[1] ?? name;
			version = versionMatch[2] ?? version;
		} else {
			// No version, just package name
			name = name.replace(/[><=!~].*$/, "").trim();
		}
	}

	if (!name) return null;

	return {
		name: name.toLowerCase().replace(/[_.]+/g, "-"),
		version,
		type: "production",
	};
}

/**
 * Parse a Poetry dependency specification
 */
function parsePoetryDep(
	name: string,
	spec: string | PoetryDep,
): Dependency | null {
	if (typeof spec === "string") {
		return {
			name: name.toLowerCase().replace(/_/g, "-"),
			version: spec,
			type: "production",
		};
	}

	return {
		name: name.toLowerCase().replace(/_/g, "-"),
		version: spec.version ?? "*",
		type: "production",
		optional: spec.optional,
	};
}

/** Strip a TOML `#` comment outside single- or double-quoted strings. */
function stripTomlComment(line: string): string {
	let inQuote = "";
	for (let i = 0; i < line.length; i++) {
		const ch = line[i];
		if (inQuote === '"' && ch === "\\" && i + 1 < line.length) {
			i++;
			continue;
		}
		if (!inQuote && (ch === '"' || ch === "'")) {
			inQuote = ch;
		} else if (inQuote && ch === inQuote) {
			inQuote = "";
		} else if (!inQuote && ch === "#") {
			return line.slice(0, i);
		}
	}
	return line;
}

/** Net `[`/`{` minus `]`/`}` balance outside quoted strings. */
function tomlBracketBalance(text: string): number {
	let inQuote = "";
	let balance = 0;
	for (let i = 0; i < text.length; i++) {
		const ch = text[i];
		if (inQuote === '"' && ch === "\\" && i + 1 < text.length) {
			i++;
			continue;
		}
		if (!inQuote && (ch === '"' || ch === "'")) {
			inQuote = ch;
		} else if (inQuote && ch === inQuote) {
			inQuote = "";
		} else if (!inQuote && (ch === "[" || ch === "{")) {
			balance++;
		} else if (!inQuote && (ch === "]" || ch === "}")) {
			balance--;
		}
	}
	return balance;
}

/** Split comma-separated TOML elements outside quotes and nested brackets/braces. */
function splitTomlTopLevel(content: string): string[] {
	const items: string[] = [];
	let current = "";
	let inQuote = "";
	let depth = 0;
	for (let i = 0; i < content.length; i++) {
		const ch = content[i] ?? "";
		if (inQuote === '"' && ch === "\\" && i + 1 < content.length) {
			current += ch + (content[i + 1] ?? "");
			i++;
			continue;
		}
		if (!inQuote && (ch === '"' || ch === "'")) {
			inQuote = ch;
			current += ch;
		} else if (inQuote && ch === inQuote) {
			inQuote = "";
			current += ch;
		} else if (!inQuote && (ch === "[" || ch === "{")) {
			depth++;
			current += ch;
		} else if (!inQuote && (ch === "]" || ch === "}")) {
			depth--;
			current += ch;
		} else if (!inQuote && depth === 0 && ch === ",") {
			if (current.trim()) items.push(current.trim());
			current = "";
		} else {
			current += ch;
		}
	}
	if (current.trim()) items.push(current.trim());
	return items;
}

/**
 * Simple TOML parser for pyproject.toml
 * Handles the common cases without external dependencies
 */
function parseToml(content: string): PyProject | null {
	try {
		const result: Record<string, unknown> = Object.create(null);
		const lines = content.split("\n");
		let currentSection: string[] = [];
		let currentObject: Record<string, unknown> = result;
		let inMultilineArray = false;
		let multilineArrayContent = "";
		let multilineArrayKey = "";
		let multilineBalance = 0;

		for (let line of lines) {
			// Handle multiline arrays
			if (inMultilineArray) {
				const stripped = stripTomlComment(line).trim();
				if (!stripped) continue;
				multilineArrayContent += ` ${stripped}`;
				multilineBalance += tomlBracketBalance(stripped);
				if (multilineBalance <= 0) {
					inMultilineArray = false;
					const parsed = parseTomlValue(multilineArrayContent.trim());
					setNestedValue(currentObject, multilineArrayKey, parsed);
					multilineArrayContent = "";
					multilineArrayKey = "";
					multilineBalance = 0;
				}
				continue;
			}

			line = stripTomlComment(line).trim();

			// Skip empty lines and comments
			if (!line) continue;

			// Section header
			if (line.startsWith("[")) {
				// The name class excludes both brackets so it cannot overlap `\[+` and backtrack quadratically.
				const sectionMatch = line.match(/^\[+([^[\]]+)\]+$/);
				if (sectionMatch) {
					currentSection = (sectionMatch[1] ?? "").split(".").map((s) => s.trim());
					currentObject = ensurePath(result, currentSection);
				}
				continue;
			}

			// Key-value pair
			const kvMatch = line.match(/^([^=]+)=(.*)$/);
			if (kvMatch) {
				const [, rawKey = "", rawValue = ""] = kvMatch;
				const key = rawKey.trim();
				const value = rawValue.trim();

				// Start of multiline array or inline table
				if (value.startsWith("[") || value.startsWith("{")) {
					const balance = tomlBracketBalance(value);
					if (balance > 0) {
						inMultilineArray = true;
						multilineArrayContent = value;
						multilineArrayKey = key;
						multilineBalance = balance;
						continue;
					}
				}

				// Parse value
				const parsedValue = parseTomlValue(value);
				setNestedValue(currentObject, key, parsedValue);
			}
		}

		return result as PyProject;
	} catch {
		return null;
	}
}

function parseTomlValue(value: string): unknown {
	// String
	if (
		(value.startsWith('"') && value.endsWith('"')) ||
		(value.startsWith("'") && value.endsWith("'"))
	) {
		return value.slice(1, -1);
	}

	// Boolean
	if (value === "true") return true;
	if (value === "false") return false;

	// Array
	if (value.startsWith("[") && value.endsWith("]")) {
		const arrayContent = value.slice(1, -1).trim();
		if (!arrayContent) return [];
		return splitTomlTopLevel(arrayContent).map(parseTomlValue);
	}

	// Inline table
	if (value.startsWith("{") && value.endsWith("}")) {
		const tableContent = value.slice(1, -1).trim();
		const result: Record<string, unknown> = Object.create(null);
		if (!tableContent) return result;
		for (const pair of splitTomlTopLevel(tableContent)) {
			const eqIdx = pair.indexOf("=");
			if (eqIdx !== -1) {
				const k = pair.slice(0, eqIdx).trim();
				validatePath(k.split("."));
				const v = parseTomlValue(pair.slice(eqIdx + 1).trim());
				result[k] = v;
			}
		}
		return result;
	}

	// Number
	if (/^-?\d+(\.\d+)?$/.test(value)) {
		return Number(value);
	}

	// Return as string
	return value;
}

function ensurePath(
	obj: Record<string, unknown>,
	path: string[],
): Record<string, unknown> {
	validatePath(path);
	let current = obj;
	for (const key of path) {
		if (!Object.hasOwn(current, key)) {
			current[key] = Object.create(null);
		}
		current = current[key] as Record<string, unknown>;
	}
	return current;
}

function setNestedValue(
	obj: Record<string, unknown>,
	key: string,
	value: unknown,
): void {
	const parts = key.split(".");
	const lastKey = validatePath(parts);
	let current = obj;

	for (const part of parts.slice(0, -1)) {
		if (!Object.hasOwn(current, part)) {
			current[part] = Object.create(null);
		}
		current = current[part] as Record<string, unknown>;
	}

	current[lastKey] = value;
}

/** Reject an empty or prototype-polluting TOML path; return its last key. */
function validatePath(parts: string[]): string {
	if (
		parts.some((part) =>
			["__proto__", "constructor", "prototype"].includes(
				part.trim().replace(/^["']|["']$/g, ""),
			),
		)
	) {
		throw new Error("Unsafe TOML path");
	}
	const last = parts.at(-1);
	if (last === undefined) throw new Error("Empty TOML path");
	return last;
}
