import js from '@eslint/js'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import globals from 'globals'
import tseslint from 'typescript-eslint'

/**
 * Lint rules for the SPA.
 *
 * Deliberately close to the Vite React-TypeScript defaults: the type checker
 * already carries most of the weight (`tsc -b` runs in the build), so the rules
 * that matter here are the ones it cannot see — the rules of hooks above all,
 * which is what catches an effect with a wrong dependency list.
 *
 * Type-aware linting is not enabled: it needs a second full type-check per run
 * and would not find much that `strict` plus `noUnusedLocals` misses.
 */
export default tseslint.config(
  { ignores: ['dist', 'node_modules', 'public'] },
  {
    files: ['**/*.{ts,tsx}'],
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.browser,
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
    },
  },
  {
    // Build tooling runs in Node, not in the browser.
    files: ['vite.config.ts', 'scripts/**/*.{js,mjs}', 'eslint.config.js'],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.node,
    },
  },
)
