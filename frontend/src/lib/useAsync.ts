// Loading, error and data state for one request (UX-3).
import { onScopeDispose, ref, shallowRef, type Ref, type ShallowRef } from 'vue';

/** A skeleton appears only when a response takes longer than this (UX-3). */
export const SKELETON_DELAY_MS = 300;

export interface AsyncState<T> {
  data: ShallowRef<T | undefined>;
  error: ShallowRef<unknown>;
  loading: Ref<boolean>;
  /** True once loading has lasted SKELETON_DELAY_MS, so fast responses never flash. */
  showSkeleton: Ref<boolean>;
  run: () => Promise<void>;
}

export function useAsync<T>(loader: () => Promise<T>): AsyncState<T> {
  const data = shallowRef<T>();
  const error = shallowRef<unknown>();
  const loading = ref(false);
  const showSkeleton = ref(false);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let latest = 0;

  async function run(): Promise<void> {
    const call = ++latest;
    loading.value = true;
    error.value = undefined;
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (call === latest && loading.value) showSkeleton.value = true;
    }, SKELETON_DELAY_MS);
    try {
      const result = await loader();
      if (call === latest) data.value = result;
    } catch (err) {
      if (call === latest) {
        error.value = err;
        data.value = undefined;
      }
    } finally {
      if (call === latest) {
        loading.value = false;
        showSkeleton.value = false;
        clearTimeout(timer);
      }
    }
  }

  onScopeDispose(() => clearTimeout(timer));
  return { data, error, loading, showSkeleton, run };
}
