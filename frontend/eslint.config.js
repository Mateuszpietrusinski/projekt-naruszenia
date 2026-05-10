import js from "@eslint/js";
import tsPlugin from "@typescript-eslint/eslint-plugin";
import tsParser from "@typescript-eslint/parser";
import reactPlugin from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import importPlugin from "eslint-plugin-import";

export default [
  js.configs.recommended,
  {
    files: ["src/**/*.{ts,tsx}"],
    languageOptions: {
      parser: tsParser,
      parserOptions: {
        ecmaVersion: 2022,
        sourceType: "module",
        ecmaFeatures: { jsx: true },
      },
      globals: {
        window: "readonly",
        document: "readonly",
        console: "readonly",
        JSX: "readonly",
      },
    },
    plugins: {
      "@typescript-eslint": tsPlugin,
      react: reactPlugin,
      "react-hooks": reactHooks,
      import: importPlugin,
    },
    settings: {
      react: { version: "18" },
    },
    rules: {
      ...tsPlugin.configs.recommended.rules,
      ...reactPlugin.configs.recommended.rules,
      ...reactHooks.configs.recommended.rules,
      "react/react-in-jsx-scope": "off",
      "react/jsx-uses-react": "off",
      "import/no-restricted-paths": [
        "error",
        {
          zones: [
            {
              target: "src/features/*",
              from: "src/features/*",
              except: ["./*"],
              message: "Features must not import each other. Hoist shared code to src/shared/.",
            },
            {
              target: "src/shared",
              from: ["src/features", "src/pages"],
              message: "shared/ must not depend on features/ or pages/.",
            },
          ],
        },
      ],
    },
  },
  {
    ignores: ["dist", "node_modules", "*.config.js", "*.config.ts"],
  },
];
