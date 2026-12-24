import type { DataIndex, Fetch } from './index';

export interface OfflineStore {
  supported: boolean;
  downloaded(): Promise<DataIndex | null>;
  fetch: Fetch;
  download(options?: {
    shell?: string[];
    shellCache?: string;
    onProgress?: (done: number, total: number) => void;
    signal?: AbortSignal;
  }): Promise<DataIndex>;
  remove(): Promise<void>;
}
export function createOfflineStore(options: { baseUrl: string; cacheName?: string }): OfflineStore;
