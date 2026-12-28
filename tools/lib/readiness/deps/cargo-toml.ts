/**
 * @fileoverview Cargo.toml dependency parser
 * @module kb-tools/lib/readiness/deps/cargo-toml
 *
 * @description
 * Parses Rust Cargo.toml files to extract dependencies.
 * Supports regular, dev, and build dependencies.
 */

import { readBoundedText } from "../../files.js";
import { parseSafeToml } from "./toml.js";
import type { Dependency, DependencyManifest } from "./types.js";

// ============================================================================
// Types
// ============================================================================

interface CargoToml {
	package?: {
		name?: string;
		version?: string;
	};
	dependencies?: Record<string, string | CargoDep>;
	"dev-dependencies"?: Record<string, string | CargoDep>;
	"build-dependencies"?: Record<string, string | CargoDep>;
	workspace?: {
		members?: string[];
		dependencies?: Record<string, string | CargoDep>;
	};
	features?: Record<string, string[]>;
}

interface CargoDep {
	version?: string;
	optional?: boolean;
	features?: string[];
	git?: string;
	branch?: string;
	path?: string;
	workspace?: boolean;
}

// ============================================================================
// Parser
// ============================================================================

/**
 * Parse a Cargo.toml file
 */
export async function parseCargoToml(filepath: string): Promise<DependencyManifest | null> {
	try {
		const content = await readBoundedText(filepath);
		if (content === null) {
			return null;
		}
		const cargo = parseSafeToml(content) as CargoToml | null;
		if (!cargo) return null;

		const dependencies: Dependency[] = [];
		const devDependencies: Dependency[] = [];

		// Parse regular dependencies
		if (cargo.dependencies) {
			for (const [name, spec] of Object.entries(cargo.dependencies)) {
				const dep = parseCargoDep(name, spec);
				if (dep) {
					dependencies.push(dep);
				}
			}
		}

		// Parse dev dependencies
		if (cargo["dev-dependencies"]) {
			for (const [name, spec] of Object.entries(cargo["dev-dependencies"])) {
				const dep = parseCargoDep(name, spec);
				if (dep) {
					dep.type = "development";
					devDependencies.push(dep);
				}
			}
		}

		// Parse build dependencies
		if (cargo["build-dependencies"]) {
			for (const [name, spec] of Object.entries(cargo["build-dependencies"])) {
				const dep = parseCargoDep(name, spec);
				if (dep) {
					dep.type = "build";
					dependencies.push(dep);
				}
			}
		}

		return {
			path: filepath,
			type: "rust",
			name: cargo.package?.name,
			version: cargo.package?.version,
			dependencies,
			devDependencies,
			metadata: {
				isWorkspace: Boolean(cargo.workspace),
				features: cargo.features ? Object.keys(cargo.features) : [],
			},
		};
	} catch {
		return null;
	}
}

/**
 * Parse a single Cargo dependency
 */
function parseCargoDep(name: string, spec: string | CargoDep): Dependency | null {
	if (typeof spec === "string") {
		return {
			name,
			version: spec,
			type: "production",
		};
	}

	// Handle workspace dependency
	if (spec.workspace) {
		return {
			name,
			version: "workspace",
			type: "production",
		};
	}

	// Handle git dependency
	if (spec.git) {
		return {
			name,
			version: spec.branch || spec.git,
			type: "production",
		};
	}

	// Handle path dependency
	if (spec.path && !spec.version) {
		return {
			name,
			version: `path:${spec.path}`,
			type: "production",
		};
	}

	return {
		name,
		version: spec.version || "*",
		type: "production",
		optional: spec.optional,
	};
}
