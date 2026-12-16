<script setup lang="ts">
import { computed, h } from 'vue';

import { renderMarkdown } from './render';

const props = defineProps<{ source: string }>();

const content = computed(() => renderMarkdown(props.source));
const Rendered = () => h('div', { class: 'markdown' }, content.value);
</script>

<template>
  <Rendered />
</template>

<style>
.markdown > * + * {
  margin-top: var(--space-4);
}

.markdown h2,
.markdown h3,
.markdown h4 {
  margin-top: var(--space-5);
}

.markdown ul,
.markdown ol {
  padding-left: var(--space-5);
  margin-bottom: 0;
}

.markdown blockquote {
  margin-inline: 0;
  margin-bottom: 0;
  padding: var(--space-3) var(--space-4);
  background: var(--bg);
  border-radius: var(--radius-small);
}

.markdown code {
  font-size: 0.875em;
}

.markdown pre {
  margin-inline: 0;
  margin-bottom: 0;
  padding: var(--space-4);
  background: var(--bg);
  border-radius: var(--radius-small);
  overflow-x: auto;
}

.markdown table {
  border-collapse: collapse;
  display: block;
  overflow-x: auto;
}

.markdown th {
  text-align: left;
  border-bottom: 1px solid var(--control-border);
}

.markdown th,
.markdown td {
  padding: var(--space-2) var(--space-3);
}

.markdown tbody tr:nth-child(odd) {
  background: var(--bg);
}
</style>
