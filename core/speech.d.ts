export interface Accent {
  id: 'UK' | 'US' | 'EN';
  voice: SpeechSynthesisVoice;
}
export function accents(): Accent[];
export function onVoicesChanged(cb: () => void): () => void;
export function speak(text: string, voice?: SpeechSynthesisVoice): void;
