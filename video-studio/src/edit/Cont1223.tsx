import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate} from 'remotion';
import type {EditSpec} from './Edit';

/** Continuation of a user-made (CapCut) video in ITS look, not ours: yellow condensed title + white subtitle,
 *  short subtitle chunks (white, key words yellow), yellow city / phone lines, darkened footage.
 *  Timing and shots come from a minplan spec (projects/p114). Fonts: Oswald 700 (title), Didact Gothic + stroke (text). */
const Y = '#EFFC00';
const css = ['cyrillic', 'cyrillic-ext', 'latin'].map((s) =>
  `@font-face{font-family:'Oswald CC';src:url(${staticFile(`fonts/oswald-${s}-700-normal.woff2`)});font-weight:700;}` +
  `@font-face{font-family:'Didact CC';src:url(${staticFile(`fonts/didact-gothic-${s}-400-normal.woff2`)});font-weight:400;}`).join('');
const TXT: React.CSSProperties = {fontFamily: "'Didact CC', sans-serif", letterSpacing: '-0.065em', WebkitTextStroke: '2.2px currentColor', whiteSpace: 'nowrap'};

export type ContProps = {spec: EditSpec; title: string; sub: string; lines: string[]; keys: string[]; tail: number; music: string; maxChars?: number};

type Chunk = {start: number; end: number; words: string[]};
function chunks(spec: EditSpec, maxChars: number): Chunk[] {
  const out: Chunk[] = [];
  for (const p of spec.phrases) {
    let cur: Chunk | null = null;
    for (const w of p.words) {
      const t = w.text;
      if (!cur || (cur.words.join(' ') + ' ' + t).length > maxChars) { cur = {start: w.start, end: w.end, words: [t]}; out.push(cur); }
      else { cur.words.push(t); cur.end = w.end; }
    }
  }
  for (let i = 0; i < out.length; i++) out[i].end = i + 1 < out.length ? Math.min(out[i + 1].start, out[i].end + 0.6) : out[i].end + 0.6;
  return out;
}

const Word: React.FC<{w: string; keys: string[]}> = ({w, keys}) => {
  const k = w.toLowerCase().replace(/[.,!?«»]/g, '');
  const hit = keys.some((x) => k.startsWith(x));
  return <span style={{color: hit ? Y : '#fff'}}>{w.replace(/\u00a0/g, ' ')}</span>;
};

export const Cont1223: React.FC<ContProps> = ({spec, title, sub, lines, keys, tail, music, maxChars}) => {
  const fps = spec.fps; const fr = (t: number) => Math.round(t * fps);
  useCurrentFrame(); const total = fr(spec.duration + tail);
  const cs = chunks(spec, maxChars ?? 22);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <style>{css}</style>
      {spec.segs.map((s, i) => (
        <Sequence key={i} from={fr(s.at)} durationInFrames={Math.max(1, fr(s.at + s.dur) - fr(s.at)) + (i === spec.segs.length - 1 ? fr(tail) : 0)}>
          <AbsoluteFill><OffthreadVideo src={staticFile(s.video.src)} startFrom={fr(s.video.from)} muted
            style={{width: '100%', height: '100%', objectFit: 'cover'}} /></AbsoluteFill>
        </Sequence>
      ))}
      <AbsoluteFill style={{background: 'rgba(0,0,0,0.30)'}} />
      <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0.35) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.45) 100%)'}} />
      {spec.segs.map((s, i) => s.voice ? (
        <Sequence key={'v' + i} from={fr(s.at)} durationInFrames={Math.max(1, fr(s.at + s.dur) - fr(s.at))}>
          <Audio src={staticFile(s.voice.src)} startFrom={fr(s.voice.from)} />
        </Sequence>
      ) : null)}
      <Audio src={staticFile(music)} volume={(x) => interpolate(x, [total - fps * 1.0, total], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
      {/* title */}
      <div style={{position: 'absolute', top: 262, width: '100%', textAlign: 'center', fontFamily: "'Oswald CC', sans-serif", fontWeight: 700,
        fontSize: 106, lineHeight: 1, color: Y, letterSpacing: '-0.03em', whiteSpace: 'nowrap', transform: 'scaleX(0.78)'}}>{title}</div>
      <div style={{position: 'absolute', top: 372, width: '100%', textAlign: 'center', fontSize: 60, lineHeight: 1, ...TXT, color: '#fff'}}>{sub}</div>
      {/* subtitle chunks */}
      {cs.map((c, i) => (
        <Sequence key={'c' + i} from={fr(c.start)} durationInFrames={Math.max(1, fr(c.end) - fr(c.start))}>
          <div style={{position: 'absolute', top: 1190, width: '100%', textAlign: 'center', fontSize: 58, lineHeight: 1, ...TXT}}>
            {c.words.map((w, j) => <React.Fragment key={j}>{j ? ' ' : ''}<Word w={w} keys={keys} /></React.Fragment>)}
          </div>
        </Sequence>
      ))}
      {/* city + phone */}
      <div style={{position: 'absolute', top: 1462, width: '100%', textAlign: 'center', fontSize: 50, lineHeight: 1.0, ...TXT, color: Y}}>
        {lines.map((l, i) => <div key={i} style={{marginBottom: 2}}>{l}</div>)}
      </div>
    </AbsoluteFill>
  );
};
