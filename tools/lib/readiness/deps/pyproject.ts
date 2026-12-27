/**
 * @fileoverview pyproject.toml dependency parser
 * @module kb-tools/lib/readiness/deps/pyproject
 *
 * @description
 * Parses Python pyproject.toml files (PEP 517/518/621) and Poetry format.
 * Also supports requirements.txt as fallback.
 */

import { readBoundedText } from "../../files.js";
import { parseSafeToml } from "./toml.js";
import type { Dependency, DependencyManifest, ManifestType } from "./types.js";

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
			group?: Record<string, { dependencies?: Record<string, string | PoetryDep> }>;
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
export async function parsePyProject(filepath: string): Promise<DependencyManifest | null> {
	try {
		const content = await readBoundedText(filepath);
		if (content === null) {
			return null;
		}
		const pyproject = parseSafeToml(content) as PyProject | null;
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
				for (const [group, deps] of Object.entries(pyproject.project["optional-dependencies"])) {
					const isDev = ["dev", "test", "testing", "development"].includes(group.toLowerCase());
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
				for (const [depName, depSpec] of Object.entries(poetry["dev-dependencies"])) {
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
					const isDev = ["dev", "test", "testing", "development"].includes(groupName.toLowerCase());
					if (group.dependencies) {
						for (const [depName, depSpec] of Object.entries(group.dependencies)) {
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
export async function parseRequirementsTxt(filepath: string): Promise<DependencyManifest | null> {
	try {
		const content = await readBoundedText(filepath);
		if (content === null) {
			return null;
		}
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
		const bracketEnd = name.indexOf("]");
		if (bracketEnd !== -1) {
			const afterBracket = name.substring(bracketEnd + 1).trim();
			// Extract full version specifier after extras
			const versionMatch = afterBracket.match(/^([><=!~].+)$/);
			if (versionMatch?.[1]) {
				version = versionMatch[1].trim();
			}
		}
		name = extrasMatch[1] ?? name;
	} else {
		// Parse version constraint in linear time without backtracking on operator runs.
		const opIdx = name.search(/[><=!~]/);
		if (opIdx !== -1) {
			const prefix = name.slice(0, opIdx).trim();
			const rest = name.slice(opIdx).trim();
			if (/^[a-zA-Z0-9_.-]+$/.test(prefix) && rest && !rest.includes("\n")) {
				name = prefix;
				version = rest;
			} else {
				name = prefix;
			}
		} else {
			name = name.trim();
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
function parsePoetryDep(name: string, spec: string | PoetryDep): Dependency | null {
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
