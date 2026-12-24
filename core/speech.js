// English pronunciation through the browser's Web Speech API. Nothing is spoken automatically.
// Safe to import where there is no window.

const synth = () => (typeof window !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined' ? window.speechSynthesis : undefined);

function rank(v) {
  // Prefer higher-quality voices where the platform labels them.
  return (/natural|neural|google|enhanced|premium/i.test(v.name) ? 2 : 0) + (v.localService ? 0 : 1);
}

/** Available accents as `[{ id: 'UK'|'US'|'EN', voice }]`; 'EN' is any English voice when neither exists. */
export function accents() {
  const s = synth();
  if (!s) return [];
  const voices = s.getVoices().filter((v) => /^en([-_]|$)/i.test(v.lang));
  const out = [];
  for (const [id, re] of [['UK', /^en[-_]GB$/i], ['US', /^en[-_]US$/i]]) {
    const voice = voices.filter((v) => re.test(v.lang)).sort((a, b) => rank(b) - rank(a))[0];
    if (voice) out.push({ id, voice });
  }
  if (!out.length && voices.length) out.push({ id: 'EN', voice: voices[0] });
  return out;
}

/** Calls `cb` when the voice list changes (voices load asynchronously). Returns the unsubscribe function. */
export function onVoicesChanged(cb) {
  const s = synth();
  if (!s || !s.addEventListener) return () => {};
  s.addEventListener('voiceschanged', cb);
  return () => s.removeEventListener('voiceschanged', cb);
}

export function speak(text, voice) {
  const s = synth();
  if (!s) return;
  s.cancel();
  const u = new SpeechSynthesisUtterance(text);
  if (voice) {
    u.voice = voice;
    u.lang = voice.lang;
  } else {
    u.lang = 'en-US';
  }
  u.rate = 0.9;
  s.speak(u);
}
