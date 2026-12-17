import './styles/tokens.css';
import './styles/base.css';
import './styles/components.css';

import { createPinia } from 'pinia';
import PrimeVue from 'primevue/config';
import { createApp } from 'vue';

import App from './App.vue';
import { primeVueConfig } from './primevue';
import { router } from './router';

createApp(App).use(createPinia()).use(router).use(PrimeVue, primeVueConfig).mount('#app');
