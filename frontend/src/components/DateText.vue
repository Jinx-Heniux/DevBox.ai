<script setup lang="ts">
// UX-13: absolute date in the user's locale plus a relative hint.
import { computed } from 'vue';

import { formatDate } from '@/lib/dates';

const props = defineProps<{ value: string }>();
const text = computed(() => formatDate(props.value));
</script>

<template>
  <time :datetime="value">{{ text }}</time>
</template>
