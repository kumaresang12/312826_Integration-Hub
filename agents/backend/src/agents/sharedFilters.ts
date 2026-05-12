// Filters shared between the server-side agents and the remote-client harness.
// Both sides must agree on what to exclude when listing/searching the workspace,
// otherwise the agent will see paths the client refuses to read (or vice versa).

// Used by tools.ts (list_directory, search_files) — broader allow-list, keeps
// dirs like `migrated` visible because the coding agent writes its outputs there.
export const SCAN_IGNORE = new Set([
  'node_modules', '.git', '__pycache__', '.pytest_cache',
  'migrated', 'dist', 'build', 'out', '.next', 'coverage',
  '.vscode', '.idea', 'venv', '.venv', 'env',
  'target', '.mvn', '.gradle', 'bin', 'obj',
]);

// Used by the planner's pre-scan tree — strips test dirs and asset dirs too,
// since the planner doesn't want to see them at all.
export const PRESCAN_SKIP_DIRS = new Set([
  'node_modules', '.git', '__pycache__', '.pytest_cache',
  'migrated', 'dist', 'build', 'out', '.next', 'coverage',
  '.vscode', '.idea', 'venv', '.venv', 'env',
  'target', '.mvn', '.gradle', 'bin', 'obj',
  'test', 'tests', '__tests__', 'spec', 'specs',
  'bower_components', 'vendor', 'vendors',
  'static', 'assets', 'images', 'fonts', 'icons',
]);

export function isTestFile(name: string): boolean {
  return /Test\.(java|kt|scala)$/i.test(name) ||
    /(Spec|IT)\.(java|kt|scala)$/i.test(name) ||
    /_test\.(py|go|rb)$/i.test(name) ||
    /\.(test|spec)\.(js|ts|jsx|tsx|mjs|cjs)$/i.test(name);
}

export function isNoisyFile(name: string): boolean {
  return /\.min\.(js|css)$/i.test(name) ||
    /\.(png|jpg|jpeg|gif|svg|ico|woff|woff2|ttf|eot|mp4|webm|pdf)$/i.test(name) ||
    /\.(lock|sum)$/.test(name) ||
    /^(LICENSE|CHANGELOG|AUTHORS|CONTRIBUTORS)(\..*)?$/i.test(name);
}
