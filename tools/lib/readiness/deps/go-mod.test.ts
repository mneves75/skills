import { afterEach, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseGoMod } from "./go-mod.js";

const directories: string[] = [];

afterEach(async () => {
	for (const directory of directories.splice(0)) {
		await rm(directory, { recursive: true, force: true });
	}
});

async function parse(content: string) {
	const directory = await mkdtemp(join(tmpdir(), "readiness-gomod-"));
	directories.push(directory);
	const filepath = join(directory, "go.mod");
	await Bun.write(filepath, content);
	return parseGoMod(filepath);
}

test("handles single-line require (...) without swallowing later directives", async () => {
	const result = await parse(`
module example.com/app
go 1.22

require ( github.com/gin-gonic/gin v1.10.0 )
replace github.com/old/pkg => github.com/new/pkg v0.1.0

require (
	github.com/google/uuid v1.6.0
	golang.org/x/sys v0.20.0 // indirect
)
`);
	expect(result).toMatchObject({
		type: "go",
		name: "example.com/app",
		version: "1.22",
		dependencies: [
			{ name: "github.com/gin-gonic/gin", version: "v1.10.0", type: "production" },
			{ name: "github.com/google/uuid", version: "v1.6.0", type: "production" },
		],
		devDependencies: [
			{ name: "golang.org/x/sys", version: "v0.20.0", type: "development" },
		],
	});
});

test("ignores parentheses in trailing comment on require block header", async () => {
	const result = await parse(`
module example.com/commented
go 1.22

require ( // tools (dev)
	github.com/stretchr/testify v1.9.0
)
`);
	expect(result).toMatchObject({
		dependencies: [
			{ name: "github.com/stretchr/testify", version: "v1.9.0", type: "production" },
		],
	});
});
