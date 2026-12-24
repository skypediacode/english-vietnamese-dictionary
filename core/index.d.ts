// Types of the core modules, for TypeScript users (Skypedia).

export interface Sense {
  p: string;
  d: string;
  sp?: string;
  e?: string;
}

export interface Entry {
  word: string;
  s: Sense[];
  i?: [ipa: string, region?: string][];
}

export interface DataIndex {
  format: number;
  version: string;
  stats: {
    words: number;
    definitions: number;
    senses: number;
    examples: number;
    pronunciations: number;
    multiWord: number;
    sourceBytes: number;
  };
  bytes: number;
  gzipBytes: number;
  shards: [firstKey: string, bytes: number][];
}

export type Fetch = (url: string, init?: RequestInit) => Promise<Response>;

export interface Dictionary {
  ready(): Promise<DataIndex>;
  lookup(text: string): Promise<Entry[]>;
  suggest(text: string, limit?: number): Promise<string[]>;
  related(word: string, limit?: number): Promise<string[]>;
  existing(candidates: string[]): Promise<string[]>;
  alternatives(text: string): Promise<string[]>;
}
