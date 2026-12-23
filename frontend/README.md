# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend enabling type-aware lint rules by installing `oxlint-tsgolint` and editing `.oxlintrc.json`:

```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "plugins": ["react", "typescript", "oxc"],
  "options": {
    "typeAware": true
  },
  "rules": {
    "react/rules-of-hooks": "error",
    "react/only-export-components": ["warn", { "allowConstantExport": true }]
  }
}
```

See the [Oxlint rules documentation](https://oxc.rs/docs/guide/usage/linter/rules) for the full list of rules and categories.

### Vercel demo

Use `frontend` as the project root. The Vercel build enables browser inference
with the bundled XGBoost v2 trees. Use synthetic data only. The last 100
checks stay in memory in the current tab and disappear on reload.
For a local equivalent, run `VITE_BROWSER_MODEL=true npm run build` followed
by `npm run preview`. Setting VITE_API_BASE_URL takes precedence and selects
the API instead. Local development defaults to the original FastAPI service.

After retraining v2, install ml/requirements.txt and run
`PYTHONPATH=. python scripts/export_browser.py` from the repository root
with trusted model files. Check the feature preparation and thresholds in
src/lib/browser.ts against the Python implementation before deploying.
