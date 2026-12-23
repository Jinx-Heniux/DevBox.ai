import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import vue from 'eslint-plugin-vue';
import vueA11y from 'eslint-plugin-vuejs-accessibility';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist/', 'coverage/', 'playwright-report/', 'test-results/', 'src/api/schema.d.ts'] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  ...vue.configs['flat/recommended'],
  ...vueA11y.configs['flat/recommended'],
  {
    files: ['**/*.vue'],
    languageOptions: { parserOptions: { parser: tseslint.parser } },
  },
  {
    languageOptions: { globals: { ...globals.browser } },
    rules: {
      // docs/STANDARDS.md: short functions with one purpose. Same limit as ruff's C901.
      complexity: ['error', 10],
      // A label is tied to its control by for/id or by wrapping it; either is valid HTML and
      // passes axe. The default demands both.
      'vuejs-accessibility/label-has-for': ['error', { required: { some: ['nesting', 'id'] } }],
      // SEC-7: user content never reaches the DOM as HTML.
      'vue/no-v-html': 'error',
      'vue/multi-word-component-names': 'off',
      // UX-11: links that open a new tab must not hand the opener to the other site.
      'vue/no-template-target-blank': [
        'error',
        { allowReferrer: false, enforceDynamicLinks: 'always' },
      ],
      'no-restricted-syntax': [
        'error',
        {
          selector: "MemberExpression[property.name='innerHTML']",
          message: 'SEC-7: never write HTML strings into the DOM.',
        },
        {
          selector: "MemberExpression[property.name='outerHTML']",
          message: 'SEC-7: never write HTML strings into the DOM.',
        },
      ],
    },
  },
  {
    files: ['*.config.{js,ts}', 'scripts/**', 'e2e/**'],
    languageOptions: { globals: { ...globals.node } },
  },
  prettier,
);
