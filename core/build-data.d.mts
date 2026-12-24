import type { DataIndex } from './index';

export const FORMAT: number;
export const SHARD_BYTES: number;
export function buildData(dbPath: string, outDir: string, options?: { shardBytes?: number }): DataIndex;
