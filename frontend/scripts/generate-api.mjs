// Generates src/api/schema.d.ts from the backend's OpenAPI schema (NFR-6).
//   npm run api:generate   rewrite the file
//   npm run api:check      fail if the committed file differs (CI drift check)
// Needs uv and the backend's locked environment; no database is used.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import openapiTS, { astToString } from 'openapi-typescript';
import * as prettier from 'prettier';

const here = dirname(fileURLToPath(import.meta.url));
const backend = resolve(here, '../../backend');
const target = resolve(here, '../src/api/schema.d.ts');

const json = execFileSync('uv', ['run', '--locked', 'python', 'scripts/export_openapi.py'], {
  cwd: backend,
  encoding: 'utf8',
  stdio: ['ignore', 'pipe', 'inherit'],
});
const ast = await openapiTS(JSON.parse(json));
const header =
  '// Generated from the backend OpenAPI schema by scripts/generate-api.mjs. Do not edit.\n' +
  '// Regenerate with `npm run api:generate` after changing a backend route or schema.\n\n';
const options = { ...(await prettier.resolveConfig(target)), parser: 'typescript' };
const output = await prettier.format(header + astToString(ast), options);

if (process.argv.includes('--check')) {
  let current = '';
  try {
    current = readFileSync(target, 'utf8');
  } catch {
    // missing file counts as drift
  }
  if (current !== output) {
    console.error('src/api/schema.d.ts is out of date. Run `npm run api:generate` and commit it.');
    process.exit(1);
  }
  console.log('src/api/schema.d.ts matches the backend OpenAPI schema.');
} else {
  writeFileSync(target, output);
  console.log('Wrote src/api/schema.d.ts');
}
