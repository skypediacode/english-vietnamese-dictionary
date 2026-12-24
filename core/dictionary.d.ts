import type { Dictionary, Fetch } from './index';

export function fold(text: string): string;
export function createDictionary(options: { baseUrl: string; fetch?: Fetch; cacheSize?: number }): Dictionary;
