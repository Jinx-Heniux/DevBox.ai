// PrimeVue 4.5.5 in unstyled mode (D-1): PrimeVue adds behaviour and ARIA, every class below
// comes from our own CSS (src/styles/components.css), themed from tokens.css. PrimeVue still
// injects a few <style> elements at runtime; the CSP allows exactly their hashes (SEC-6).
import type { PrimeVueConfiguration } from 'primevue/config';

interface OptionContext {
  context: { selected: boolean; focused: boolean; disabled: boolean };
}

export const primeVueConfig: PrimeVueConfiguration = {
  unstyled: true,
  pt: {
    select: {
      root: 'pv-select',
      label: 'pv-select-label',
      dropdown: 'pv-select-dropdown',
      overlay: 'pv-select-overlay',
      listContainer: 'pv-select-list-container',
      list: 'pv-select-list',
      option: ({ context }: OptionContext) => ({
        class: [
          'pv-select-option',
          { 'is-selected': context.selected, 'is-focused': context.focused },
        ],
      }),
      emptyMessage: 'pv-select-option',
      // The overlay's focus-trap sentinels only matter with the overlay filter, which we do
      // not use; as shipped they are aria-hidden yet tabbable (axe: aria-hidden-focus).
      hiddenFirstFocusableEl: { tabindex: -1 },
      hiddenLastFocusableEl: { tabindex: -1 },
    },
  },
};
