import type { Entry, Sense } from './index';

export function posLabel(code: string): [en: string, vi: string];
export function pronunciations(entry: Entry): { ipa: string; region: string; label: string }[];
export function groupSenses(entry: Entry): { en: string; vi: string; senses: Sense[] }[];
export function markHeadword(text: string, word: string): { text: string; hit: boolean }[];
export function baseForms(word: string): string[];
