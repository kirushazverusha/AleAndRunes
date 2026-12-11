// Original synthesized audio: node tools/generate_audio.js
// Acoustic-style timbres are synthesized here; these are not instrument recordings.
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const rate = 32000;
let seed = 41;
const targetVoices = process.argv.includes('--targets-only') ? new Set(['sowilo', 'gridrvel', 'plasma']) : null;
const noise = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 2147483648) - 1;
const hz = midi => 440 * 2 ** ((midi - 69) / 12);
const canvas = seconds => [new Float32Array(Math.ceil(seconds * rate)), new Float32Array(Math.ceil(seconds * rate))];

function mix(out, sample, first, pan = 0) {
  const left = Math.sqrt((1 - pan) / 2), right = Math.sqrt((1 + pan) / 2);
  for (let i = 0; i < sample.length && first + i < out[0].length; i++) {
    out[0][first + i] += sample[i] * left;
    out[1][first + i] += sample[i] * right;
  }
}

// Soft attacks, evolving harmonics, breath and delayed vibrato avoid chip-wave timbres.
function note(out, start, duration, midi, gain, voice = 'flute', pan = 0) {
  const samples = new Float32Array(Math.ceil((duration + 0.4) * rate));
  const frequency = hz(midi);
  const profiles = {
    flute: [1, 0.28, 0.11, 0.035], strings: [0.55, 0.30, 0.19, 0.10, 0.065, 0.035],
    horn: [0.70, 0.38, 0.26, 0.12, 0.045], harp: [1, 0.45, 0.23, 0.09, 0.045],
    bell: [1, 0.45, 0.18, 0.10],
  };
  const partials = profiles[voice];
  const plucked = voice === 'harp' || voice === 'bell';
  const attack = plucked ? 0.004 : voice === 'strings' ? Math.min(0.3, duration * 0.3) : 0.10;
  const release = voice === 'strings' && duration < 0.2 ? 0.045 : 0.10;
  let phase = 0, air = 0;
  for (let i = 0; i < samples.length; i++) {
    const t = i / rate;
    const vibrato = plucked ? 0 : Math.min(1, t / 0.6) * 0.0025 * Math.sin(2 * Math.PI * 4.7 * t);
    phase += 2 * Math.PI * frequency * (1 + vibrato) / rate;
    const envelope = (1 - Math.exp(-t / attack)) * Math.exp(-Math.max(0, t - duration) / release)
      * (plucked ? Math.exp(-t * (voice === 'bell' ? 2 : 3.5) / Math.max(0.5, duration)) : 1);
    let value = 0;
    for (let h = 0; h < partials.length; h++) {
      const ratio = voice === 'bell' ? [1, 2.756, 5.404, 8.933][h] : h + 1;
      const decay = plucked ? Math.exp(-t * h * 1.5) : 1;
      value += partials[h] * decay * Math.sin(phase * ratio + h * 0.17);
      if (voice === 'strings') value += partials[h] * 0.35 * Math.sin(phase * ratio * 1.003 + 0.7);
    }
    air = air * 0.7 + noise() * 0.3;
    samples[i] = (value + air * (voice === 'flute' ? 0.07 : 0.015)) * envelope * gain;
  }
  mix(out, samples, Math.round(start * rate), pan);
}

function texture(out, start, duration, gain, cutoff, pan = 0, swell = false) {
  const samples = new Float32Array(Math.ceil(duration * rate));
  let low = 0;
  const alpha = 1 - Math.exp(-2 * Math.PI * cutoff / rate);
  for (let i = 0; i < samples.length; i++) {
    const t = i / samples.length;
    low += alpha * (noise() - low);
    const envelope = swell ? Math.sin(Math.PI * t) ** 2 : (1 - Math.exp(-t * 150)) * Math.exp(-t * 9);
    samples[i] = low * envelope * gain;
  }
  mix(out, samples, Math.round(start * rate), pan);
}

// Damped, slightly inharmonic modes provide wood, stone, metal and ice transients.
function impact(out, start, duration, fundamental, gain, material = 'wood', pan = 0) {
  const modes = {
    wood: [1, 2.76, 5.4], stone: [1, 1.47, 2.13, 3.71],
    metal: [1, 2.71, 4.07, 6.8], ice: [1, 1.93, 3.17, 5.29], drum: [1, 1.59, 2.14],
  }[material];
  const samples = new Float32Array(Math.ceil(duration * rate));
  for (let i = 0; i < samples.length; i++) {
    const t = i / rate;
    let value = 0;
    for (let m = 0; m < modes.length; m++) {
      const decay = (material === 'metal' || material === 'ice' ? 5 : 14) * (1 + m * 0.6);
      value += Math.sin(2 * Math.PI * fundamental * modes[m] * t) * Math.exp(-t * decay) / (m + 1);
    }
    samples[i] = gain * value * Math.min(1, t / 0.002);
  }
  mix(out, samples, Math.round(start * rate), pan);
  texture(out, start, Math.min(0.16, duration), gain * 0.9, material === 'drum' ? 450 : 4200, pan);
}

// Неровные природные слои. Небольшие расхождения по времени и панораме убирают машинную периодичность.
function organicWind(out, duration, gain, cutoff) {
  for (let i = 0; i < 13; i++) {
    const start = i * 0.33 + noise() * 0.08;
    const length = 0.55 + (noise() + 1) * 0.18;
    texture(out, Math.max(0, start), length, gain * (0.75 + noise() * 0.2), cutoff, noise() * 0.35, true);
  }
}

function organicCrackle(out, duration, gain, material = 'wood') {
  for (let i = 0; i < 22; i++) {
    const start = (i / 22) * duration + (noise() + 1) * 0.025;
    const length = 0.025 + (noise() + 1) * 0.018;
    texture(out, start, length, gain * (0.7 + (noise() + 1) * 0.25), 5000 + noise() * 1500, noise() * 0.4);
    if (i % 3 === 0) impact(out, start, length, 900 + Math.abs(noise()) * 1300, gain * 0.38, material, noise() * 0.35);
  }
}

function organicWhisper(out, duration, gain) {
  for (let i = 0; i < 9; i++) {
    const start = i * 0.47 + noise() * 0.07;
    texture(out, Math.max(0, start), 0.34 + (noise() + 1) * 0.12, gain, 1000 + noise() * 500, noise() * 0.45, true);
  }
}

function frostArc(out, start, gain, pan) {
  const duration = 0.82;
  const samples = new Float32Array(Math.ceil(duration * rate));
  let phase = 0;
  for (let i = 0; i < samples.length; i++) {
    const t = i / rate;
    const progress = t / duration;
    const frequency = 260 + 580 * progress + 28 * Math.sin(progress * Math.PI * 3);
    phase += 2 * Math.PI * frequency / rate;
    const envelope = Math.sin(Math.PI * progress) ** 0.72;
    const shimmer = Math.sin(phase * 1.003) * 0.28 + Math.sin(phase * 2.01) * 0.13;
    const breath = noise() * 0.08;
    samples[i] = (Math.sin(phase) * 0.48 + shimmer + breath) * envelope * gain;
  }
  mix(out, samples, Math.round(start * rate), pan);
  impact(out, start + duration * 0.58, 0.16, 1450 + Math.abs(noise()) * 500, gain * 0.34, 'ice', pan);
}

function sweep(out, start, duration, from, to, gain, pan = 0, wobble = 0) {
  const samples = new Float32Array(Math.ceil(duration * rate));
  let phase = 0;
  for (let i = 0; i < samples.length; i++) {
    const t = i / rate;
    const p = Math.min(1, t / duration);
    const frequency = from + (to - from) * p + wobble * Math.sin(p * Math.PI * 4);
    phase += 2 * Math.PI * frequency / rate;
    samples[i] = Math.sin(phase) * Math.sin(Math.PI * p) ** 0.7 * gain;
  }
  mix(out, samples, Math.round(start * rate), pan);
}

function electricOrb(out, start, duration, gain, pan = 0) {
  sweep(out, start, duration, 260, 1250, gain, pan, 90);
  for (let i = 0; i < 4; i++) {
    const at = start + 0.025 + i * duration * 0.18;
    impact(out, at, 0.035, 1500 + i * 230, gain * 0.20, 'metal', pan + (i % 2 ? 0.12 : -0.12));
  }
}

function nimbleDart(out, start, gain, pan = 0) {
  sweep(out, start, 0.12, 720, 2100, gain, pan, 45);
  note(out, start + 0.018, 0.10, 91, gain * 0.22, 'bell', pan);
}

// Subdued organic attack layers for the Nordic material palette.
function sowiloArc(out, start, gain, pan = 0) {
  texture(out, start, 0.11, gain * 0.20, 900, pan, false);
  impact(out, start + 0.012, 0.10, 235, gain * 0.16, 'wood', pan);
  note(out, start + 0.018, 0.10, 52, gain * 0.035, 'strings', pan * -0.5);
}

// Gridrvel is a physical Algiz tower: grounded wood, stone and iron with no tonal ring.
function gridrvelBolt(out, start, gain, pan = 0) {
  impact(out, start, 0.13, 105, gain * 0.22, 'wood', pan - 0.05);
  impact(out, start + 0.025, 0.11, 180, gain * 0.14, 'stone', pan + 0.06);
  texture(out, start + 0.01, 0.11, gain * 0.08, 520, pan * -0.4, false);
}

function hammerDrop(out, gain) {
  sweep(out, 0, 0.27, 250, 58, gain * 0.52, -0.08, 12);
  impact(out, 0.20, 0.30, 78, gain * 0.78, 'stone', 0.04);
  impact(out, 0.215, 0.18, 620, gain * 0.18, 'metal', 0.10);
}

function write(file, out, room = 0.18, target = 0.65, loop = false) {
  if (targetVoices && !['sounds/attack_sowilo.wav', 'sounds/impact_sowilo.wav',
    'sounds/attack_gridrvel.wav', 'sounds/impact_gridrvel.wav'].includes(file)) return;
  // Crossed early reflections and a diffuse tail give stereo depth without hard echoes.
  const dry = out.map(channel => channel.slice());
  for (const [delay, level] of [[0.037, 0.45], [0.061, 0.34], [0.113, 0.27], [0.179, 0.19], [0.293, 0.13], [0.431, 0.08]]) {
    const offset = Math.round(delay * rate);
    for (let c = 0; c < 2; c++) {
      let low = 0;
      for (let i = offset; i < out[c].length; i++) {
        low += 0.3 * (dry[1 - c][i - offset] - low);
        out[c][i] += low * room * level;
      }
    }
  }
  if (loop) {
    const overlap = Math.round(rate * 0.25);
    out = out.map(channel => {
      const end = channel.length - overlap;
      for (let i = 0; i < overlap; i++) {
        const blend = i / overlap;
        channel[i] = channel[end + i] * (1 - blend) + channel[i] * blend;
      }
      return channel.slice(0, end);
    });
  }
  let peak = 0, energy = 0;
  for (const channel of out) for (const value of channel) {
    assert(Number.isFinite(value));
    peak = Math.max(peak, Math.abs(value));
    energy += value * value;
  }
  assert(peak > 0.001 && energy > 0);
  const scale = Math.min(2, target / peak);
  const frames = out[0].length;
  const pcm = Buffer.alloc(44 + frames * 4);
  pcm.write('RIFF', 0); pcm.writeUInt32LE(pcm.length - 8, 4); pcm.write('WAVEfmt ', 8);
  pcm.writeUInt32LE(16, 16); pcm.writeUInt16LE(1, 20); pcm.writeUInt16LE(2, 22);
  pcm.writeUInt32LE(rate, 24); pcm.writeUInt32LE(rate * 4, 28);
  pcm.writeUInt16LE(4, 32); pcm.writeUInt16LE(16, 34); pcm.write('data', 36);
  pcm.writeUInt32LE(frames * 4, 40);
  for (let i = 0; i < frames; i++) {
    const edge = loop ? 1 : Math.min(1, i / (rate * 0.003), (frames - 1 - i) / (rate * 0.04));
    for (let c = 0; c < 2; c++) pcm.writeInt16LE(Math.round(out[c][i] * scale * edge * 32767), 44 + i * 4 + c * 2);
  }
  fs.writeFileSync(path.join(__dirname, '..', 'assets', file), pcm);
  console.log(file, (frames / rate).toFixed(1) + 's', 'peak=' + (peak * scale).toFixed(2));
}

// Four-bar phrases with breathing space, answers and a cadence; all themes share A minor.
const phrases = [
  [[69, 1.5], [72, 0.5], [76, 2], [74, 1], [72, 1], [71, 2], [69, 1.5], [67, 0.5], [65, 2], [67, 1], [71, 1], [69, 2]],
  [[76, 2], [74, 1], [72, 1], [71, 1.5], [69, 0.5], [67, 2], [69, 1], [72, 1], [74, 2], [71, 1], [67, 1], [69, 2]],
  [[69, 1], [71, 1], [72, 2], [76, 1.5], [74, 0.5], [72, 2], [74, 1], [76, 1], [79, 2], [76, 1], [71, 1], [69, 2]],
];
function theme(name, variant, boss = false, menu = false) {
  seed = [...name].reduce((value, char) => (value * 31 + char.charCodeAt(0)) >>> 0, 41);
  const beat = 60 / (menu ? 78 : 96);
  const out = canvas(64 * beat + 1.5);
  const chords = [[45, 52, 60, 64], [41, 48, 57, 60], [48, 55, 60, 64], [43, 50, 59, 62]];
  for (let bar = 0; bar < 16; bar++) {
    const start = bar * 4 * beat;
    const chord = chords[bar % 4];
    const lift = bar >= 8 && bar < 12 ? 1.12 : 0.9;
    for (let n = 0; n < chord.length; n++) note(out, start + n * 0.018, 3.7 * beat,
      chord[n], 0.027 * lift, 'strings', (n - 1.5) * 0.3);
    note(out, start, 3.5 * beat, chord[0] - 12, 0.045, 'strings', -0.15);
    for (let n = 0; n < (menu ? 8 : 2); n++) note(out, start + (menu ? n / 2 : n * 2 + 1) * beat + 0.012 * Math.sin(n + bar),
      0.9, chord[[0, 1, 2, 3, 2, 1, 3, 1][n]] + 12, menu ? 0.048 : 0.025, 'harp', -0.4);
    if (!menu) {
      // Alternating war drums and short bowed pulses carry the battle beneath the melody.
      for (const [offset, strength] of [[0, 1], [1.5, 0.48], [2, 0.8], [3.5, 0.55]]) {
        if (boss && bar === 0 && offset < 2) continue;
        impact(out, start + offset * beat, 0.65, boss ? 48 : 65,
          (boss ? 0.22 : 0.15) * strength * lift, 'drum', offset % 2 ? 0.18 : -0.18);
      }
      for (let pulse = 0; pulse < 8; pulse++) {
        if (boss && bar === 0 && pulse < 4) continue;
        note(out, start + pulse * beat / 2, beat * 0.23,
          chord[pulse % 2] + 12, 0.036 * lift, 'strings', pulse % 2 ? 0.3 : -0.3);
        if (pulse === 3 && bar % 2 === 0) texture(out, start + pulse * beat / 2, 0.065, 0.04, 1600, 0.25);
      }
      impact(out, start + beat, 0.22, 160, 0.055, 'wood', 0.3);
      impact(out, start + 3 * beat, 0.22, 160, 0.065, 'wood', -0.3);
      if (bar % 4 === 3) {
        for (let roll = 0; roll < 3; roll++) impact(out, start + (3.25 + roll * 0.25) * beat,
          0.25, 100 + roll * 18, 0.045 + roll * 0.018, 'drum', (roll - 1) * 0.2);
      }
      if (variant === 1 || boss) note(out, start, 1.5 * beat, chord[0] + 12, 0.055, 'horn', -0.15);
    }
    if (boss && bar % 2 === 0) {
      for (const pitch of [chord[0] + 12, chord[1] + 12]) note(out, start, 6.8 * beat, pitch, 0.053, 'horn', 0.25);
    }
  }
  for (let section = 0; section < 4; section++) {
    let position = section * 16;
    const melody = phrases[(variant + (section % 2)) % phrases.length];
    for (let n = 0; n < melody.length; n++) {
      const [pitch, length] = melody[n];
      const transpose = boss && section === 2 ? 12 : 0;
      note(out, position * beat + 0.025, length * beat * 0.87, pitch + transpose,
        menu ? 0.105 : 0.085, boss ? 'horn' : 'flute', 0.18);
      if (!menu && section % 2 === 1) note(out, position * beat + 0.04,
        length * beat * 0.72, pitch - 12, 0.043, 'strings', -0.18);
      if (section === 2) note(out, position * beat + 0.05, length * beat * 0.8,
        pitch - 12, 0.035, 'strings', -0.25);
      position += length;
    }
  }
  write('music/' + name + '.wav', out, 0.65, 0.60);
}
// Music is maintained by tools/generate_music_review.js; keep this SFX generator
// from silently replacing the installed long-form tracks.
if (process.argv.includes('--legacy-music') && !process.argv.includes('--sfx-only')) {
  if (!process.argv.includes('--combat-only')) theme('menu_theme', 0, false, true);
  theme('battle_theme', 0); theme('battle_theme_2', 1); theme('battle_theme_3', 2); theme('boss_theme', 2, true);
}

// The launch contains air/charge; material destruction belongs to the impact.
const launches = {
  uruz: [0.18, 1100, 0.40], eihwaz: [0.22, 650, 0.34], sowilo: [0.14, 2100, 0.16],
  mjoelnir: [0.24, 2300, 0.38], jormungandr: [0.27, 420, 0.42], gridrvel: [0.18, 1500, 0.32],
  plasma: [0.24, 3000, 0.26], ice_hammer: [0.28, 1900, 0.46], squall: [0.20, 3800, 0.40],
  stonebreaker: [0.26, 900, 0.48], fenrir_hunt: [0.17, 2200, 0.42],
};
function poison(out, deep) {
  texture(out, 0, 0.45, 0.27, deep ? 430 : 750, 0, true);
  for (let i = 0; i < (deep ? 6 : 3); i++) {
    // Low damped cavities and wet bursts rather than wooden clicking.
    impact(out, 0.015 + i * 0.045, 0.17, (deep ? 82 : 150) + i * 19, 0.085, 'drum', Math.sin(i) * 0.2);
    texture(out, i * 0.055, 0.07, 0.20, 1200, Math.sin(i) * 0.2);
  }
}
const impacts = {
  uruz(out) { impact(out, 0, 0.35, 115, 0.30, 'stone'); },
  eihwaz(out) { poison(out, false); },
  sowilo(out) { impact(out, 0, 0.11, 210, 0.12, 'wood'); texture(out, 0.018, 0.08, 0.025, 850, -0.08); },
  mjoelnir(out) { hammerDrop(out, 0.30); },
  jormungandr(out) { poison(out, true); },
  gridrvel(out) { impact(out, 0, 0.20, 100, 0.16, 'wood', -0.04); impact(out, 0.018, 0.16, 175, 0.09, 'stone', 0.08); texture(out, 0.03, 0.10, 0.025, 600, -0.10); },
  plasma(out) { electricOrb(out, 0, 0.20, 0.30, 0); texture(out, 0.04, 0.12, 0.10, 4200, 0.15); },
  ice_hammer(out) { impact(out, 0, 0.7, 72, 0.30, 'stone'); for (let i = 0; i < 4; i++) impact(out, 0.01 + i * 0.018, 0.55, 1700 + i * 237, 0.08, 'ice', (i - 1.5) / 5); },
  squall(out) { texture(out, 0, 0.24, 0.28, 2200); texture(out, 0.015, 0.12, 0.16, 5000, 0.15); impact(out, 0.05, 0.12, 150, 0.07, 'drum'); },
  stonebreaker(out) { impact(out, 0, 0.8, 61, 0.32, 'stone'); for (let i = 0; i < 5; i++) impact(out, 0.02 + i * 0.04, 0.25, 220 + i * 72, 0.10, 'stone', Math.sin(i) * 0.35); },
  fenrir_hunt(out) { texture(out, 0, 0.10, 0.25, 1900); for (let i = 0; i < 3; i++) texture(out, 0.012 + i * 0.018, 0.12, 0.16, 1200 + i * 300, (i - 1) * 0.25); impact(out, 0.04, 0.22, 105, 0.10, 'wood'); },
};
const effects = {
  stun(out) { impact(out, 0, 0.25, 390, 0.14, 'metal'); impact(out, 0, 0.15, 78, 0.10, 'drum'); },
  mark(out) { note(out, 0, 0.3, 57, 0.10, 'bell'); note(out, 0.025, 0.3, 64, 0.07, 'bell'); },
  execute(out) { impact(out, 0, 0.42, 48, 0.24, 'drum'); texture(out, 0, 0.22, 0.22, 850); },
};
const enemyHits = {
  small: out => { texture(out, 0, 0.12, 0.18, 1700); impact(out, 0.01, 0.12, 210, 0.10, 'wood'); },
  beast: out => { texture(out, 0, 0.16, 0.20, 900); impact(out, 0.01, 0.16, 105, 0.11, 'drum'); },
  undead: out => { texture(out, 0, 0.18, 0.16, 520); impact(out, 0.01, 0.18, 75, 0.12, 'stone'); },
  large: out => { texture(out, 0, 0.22, 0.18, 650); impact(out, 0.01, 0.22, 58, 0.15, 'drum'); },
};
if (!process.argv.includes('--combat-only')) {
  for (const name of ['wave_start', 'place']) {
    const out = canvas(name === 'place' ? 0.9 : 1.8);
    if (name === 'place') {
      impact(out, 0, 0.3, 170, 0.22, 'stone');
      note(out, 0.04, 0.4, 76, 0.10, 'harp');
    } else {
      note(out, 0, 0.8, 45, 0.17, 'horn');
      note(out, 0.15, 0.8, 52, 0.11, 'horn', 0.2);
    }
    write('sounds/' + name + '.wav', out, 0.24, 0.58);
  }
  for (const [voice, [duration, cutoff, gain]] of Object.entries(launches)) {
    if (targetVoices && !targetVoices.has(voice)) continue;
    const selectedPreview = { sowilo: '01_soft_click', gridrvel: '03_low_pulse', plasma: '20_clean_knock' }[voice];
    if (selectedPreview) {
      // The selected demo contains 0.14 s attack, 0.10 s silence, then 0.20 s impact.
      const preview = fs.readFileSync(path.join(__dirname, '..', 'assets', 'sounds', 'attack_pairs', selectedPreview + '.wav'));
      assert(preview.toString('ascii', 0, 4) === 'RIFF' && preview.readUInt32LE(24) === rate);
      for (const [kind, start, frames] of [['attack', 0, 4480], ['impact', 7680, voice === 'sowilo' ? 5120 : 6400]]) {
        const wav = Buffer.concat([preview.subarray(0, 44), preview.subarray(44 + start * 4, 44 + (start + frames) * 4)]);
        wav.writeUInt32LE(wav.length - 8, 4);
        wav.writeUInt32LE(frames * 4, 40);
        fs.writeFileSync(path.join(__dirname, '..', 'assets', 'sounds', kind + '_' + voice + '.wav'), wav);
      }
      continue;
    }
    seed = [...voice].reduce((value, char) => (value * 31 + char.charCodeAt(0)) >>> 0, 41);
    const out = canvas(duration);
    if (voice === 'plasma') electricOrb(out, 0, duration * 0.82, gain * 0.72, 0);
    else if (voice === 'sowilo') sowiloArc(out, 0, gain, 0);
    else if (voice === 'gridrvel') gridrvelBolt(out, 0, gain, 0);
    else texture(out, 0, duration * 0.85, gain, cutoff, 0, true);
    write('sounds/attack_' + voice + '.wav', out, 0.08, 0.42);
    // Keep the useful transient and release, without reserving a mixer channel
    // for a mostly silent tail during dense combat.
    const hit = canvas(voice === 'sowilo' ? 0.12 : voice === 'gridrvel' ? 0.44 : 0.72);
    impacts[voice](hit);
    write('sounds/impact_' + voice + '.wav', hit, 0.20, 0.55);
  }
  for (const [name, render] of Object.entries(effects)) {
    const out = canvas(0.65);
    render(out);
    write('sounds/effect_' + name + '.wav', out, 0.15, 0.48);
  }
  for (const [name, render] of Object.entries(enemyHits)) {
    const out = canvas(0.28);
    render(out);
    write('sounds/enemy_hit_' + name + '.wav', out, 0.10, 0.34);
  }
  for (const [voice, cutoff, pitch] of [['isa', 2200, 83], ['algiz', 850, 57],
    ['fimbulwinter', 1500, 64], ['rune_mark', 550, 45], ['fire_shield', 1200, 0]]) {
    const out = canvas(4.25);
    if (voice === 'isa') {
      // Холодное заклинание: воздушный подъём, живой кристаллический свист и хруст льда.
      organicWind(out, 4.25, 0.08, 1800);
      frostArc(out, 0.08, 0.18, -0.22);
      frostArc(out, 1.48, 0.15, 0.20);
      frostArc(out, 2.86, 0.17, -0.05);
      organicCrackle(out, 4.1, 0.035, 'ice');
    } else if (voice === 'fimbulwinter') {
      // Обледенение: тяжёлый морозный ветер и глубокие трещины льда.
      organicWind(out, 4.25, 0.19, 680);
      organicCrackle(out, 4.1, 0.10, 'ice');
      for (let i = 0; i < 5; i++) impact(out, 0.35 + i * 0.82, 0.20, 350 + Math.abs(noise()) * 160, 0.065, 'ice', noise() * 0.3);
    } else if (voice === 'fire_shield') {
      // Тлеющий огонь: живое пламя, воздух и неровные древесные щелчки.
      organicWind(out, 4.25, 0.14, 900);
      organicCrackle(out, 4.1, 0.14, 'wood');
    } else if (voice === 'rune_mark') {
      // Проклятие: живой шёпот, низкое дыхание и редкие глухие толчки.
      organicWind(out, 4.25, 0.10, 390);
      organicWhisper(out, 4.1, 0.10);
      for (let i = 0; i < 5; i++) impact(out, 0.55 + i * 0.82, 0.28, 55 + Math.abs(noise()) * 30, 0.08, 'stone', noise() * 0.3);
    } else {
      for (let i = 0; i < 17; i++) texture(out, i * 0.25, 0.6, 0.12, cutoff, Math.sin(i) * 0.25, true);
      if (pitch) {
        note(out, 0, 4, pitch, 0.028, 'strings', -0.15);
        note(out, 0, 4, pitch + 12, 0.015, 'flute', 0.15);
      }
    }
    write('sounds/aura_' + voice + '.wav', out, 0.2, 0.42, true);
  }
}
