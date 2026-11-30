import React from 'react';
import {AbsoluteFill, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {T} from './tokens';
import {FONTS} from './fonts';

/** v2 look (reference style-base/ref-DgO9aG5sXDA): light top, handwritten accent word over a heavy tight word + dot,
 *  and a "white stage" where the footage shrinks into a rounded card. */
export const V2 = {ink: '#0F1F1A', accent: '#1FA184', paper: '#F5F8F7'};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** 3-tier title: small plain line (typed) → huge tight word → handwritten continuation (keeps Kazakh reading order). */
export const TriTitle: React.FC<{start: number; end: number; bold: string; italic?: string; pre?: string}> =
  ({start, end, bold, italic, pre}) => {
  const frame = useCurrentFrame();
  const {fps, height} = useVideoConfig();
  const t = frame / fps;
  if (t < start || t >= end) return null;
  const f = frame - Math.round(start * fps);
  const out = interpolate(frame, [Math.round(end * fps) - 5, Math.round(end * fps)], [1, 0], clamp);
  const fog = interpolate(f, [0, 6], [0, 1], clamp) * out;
  const preN = pre ? Math.floor(interpolate(f, [0, pre.length * 0.8], [0, pre.length], clamp)) : 0;
  const d1 = pre ? 4 : 0;   // big word slams in from blur after the small line
  const big = interpolate(f, [d1, d1 + 6], [0, 1], clamp);
  const acc = interpolate(f, [d1 + 5, d1 + 5 + Math.max(8, (italic?.length ?? 0) * 1.2)], [0, 1], clamp);   // handwriting reveal
  const word = bold.toUpperCase();
  const phone = /^\+?\d[\d ()-]{6,}$/.test(word);   // a phone number: bigger digits, no full stop after it
  const size = Math.min(150, 990 / ((phone ? 0.6 : 0.7) * word.length));
  const noDot = phone || /[?!.]$/.test(word);
  return (
    <AbsoluteFill style={{opacity: out}}>
      <AbsoluteFill style={{opacity: fog, background:
        `linear-gradient(180deg, rgba(245,248,247,0.94) 0%, rgba(245,248,247,0.86) ${pre ? 19 : 15}%, rgba(245,248,247,0) ${pre ? 28 : 24}%)`}} />
      {/* fog only over the top ~quarter so it never covers the speaker's face (user 2026-11-30) */}
      <div style={{position: 'absolute', top: height * 0.05, width: '100%', textAlign: 'center', color: V2.ink,
        textShadow: '0 0 24px rgba(245,248,247,0.9)'}}>
        {pre ? <div style={{fontFamily: T.sans, fontWeight: 700, fontSize: 46, letterSpacing: '-0.02em', minHeight: 56}}>
          {pre.slice(0, preN)}</div> : null}
        <div style={{fontFamily: T.sans, fontWeight: 800, fontSize: size, letterSpacing: '-0.045em', lineHeight: 1.05,
          whiteSpace: 'nowrap', opacity: big, filter: `blur(${(1 - big) * 14}px)`, transform: `scale(${1.15 - 0.15 * big})`}}>
          {word}{noDot || italic ? null : <span style={{color: V2.accent}}>.</span>}
        </div>
        {italic ? <div style={{fontFamily: FONTS.script, fontSize: 96, color: V2.accent, lineHeight: 1, position: 'relative', zIndex: 2,
          marginTop: -size * 0.16, transform: `rotate(-4deg) translateY(${(1 - acc) * 20}px)`, opacity: acc,
          clipPath: `inset(-20% ${(1 - acc) * 100}% -20% 0)`}}>{italic}{/[?!.]$/.test(italic) ? null : '.'}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

/** Card amount 0..1 at time t for the given windows (7-frame ramps). */
export const cardAmount = (t: number, fps: number, wins: {start: number; end: number}[]) => {
  const r = 7 / fps;
  return Math.max(0, ...wins.map((w) => Math.min(interpolate(t, [w.start, w.start + r], [0, 1], clamp), interpolate(t, [w.end - r, w.end], [1, 0], clamp))));
};

/** Wraps the footage: at k=0 full screen; at k=1 a rounded card in the lower part of a light "paper" stage. */
/** low: smaller card at the bottom (a list panel sits above it, so it never covers the speaker's face). */
export const CardStage: React.FC<{k: number; low?: boolean; children: React.ReactNode}> = ({k, low, children}) => {
  const frame = useCurrentFrame();
  if (k <= 0) return <>{children}</>;
  const s = 1 - (low ? 0.56 : 0.36) * k;
  const ty = (low ? 510 : 240) * k;
  return (
    <AbsoluteFill style={{background: V2.paper}}>
      <AbsoluteFill style={{background: `radial-gradient(circle at ${85 + 4 * Math.sin(frame / 30)}% 92%, rgba(120,206,183,0.55) 0%, rgba(120,206,183,0) 32%),
        radial-gradient(circle at 8% 8%, rgba(120,206,183,0.25) 0%, rgba(120,206,183,0) 25%)`}} />
      <AbsoluteFill style={{transform: `translateY(${ty}px) scale(${s})`, borderRadius: 64 / s * k, overflow: 'hidden',
        boxShadow: `0 ${30 * k}px ${80 * k}px rgba(15,31,26,${0.25 * k})`, filter: k < 1 ? `blur(${Math.sin(k * Math.PI) * 6}px)` : undefined}}>
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** White "paper" stage used instead of the old green background (user 2026-11-30: «енді бүкіл фондар ақ болады»). */
/** under: topic stock footage behind the animation, seen through a translucent white layer (user 2026-11-30). */
export const Paper: React.FC<{under?: {src: string; from: number}}> = ({under}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: V2.paper}}>
      {under ? <AbsoluteFill style={{transform: `scale(${1.04 + frame / fps * 0.012})`, filter: 'blur(2px)'}}>
        <OffthreadVideo src={staticFile(under.src)} startFrom={Math.round(under.from * fps)} muted
          style={{width: '100%', height: '100%', objectFit: 'cover'}} /></AbsoluteFill> : null}
      <AbsoluteFill style={{background: V2.paper, opacity: under ? 0.55 : 1}} />
      <AbsoluteFill style={{background: `radial-gradient(circle at ${85 + 4 * Math.sin(frame / 30)}% 92%, rgba(120,206,183,0.55) 0%, rgba(120,206,183,0) 32%),
        radial-gradient(circle at 8% 8%, rgba(120,206,183,0.25) 0%, rgba(120,206,183,0) 25%)`}} />
    </AbsoluteFill>
  );
};

/** CSS that recolours tagged text on white: data-ink -> dark, data-accent -> green, data-bg -> paper, data-logo -> dark logo. */
export const PAPER_CSS = `
.v2 [data-bg] { background: ${V2.paper} radial-gradient(circle at 85% 92%, rgba(120,206,183,0.55) 0%, rgba(120,206,183,0) 32%) !important; }
.v2 [data-bg] [data-ink], .v2 .paper [data-ink] { color: ${V2.ink} !important; text-shadow: none !important; }
.v2 .paper [data-ink] span { text-shadow: none !important; }
.v2 [data-bg] [data-accent], .v2 .paper [data-accent] { color: ${V2.accent} !important; text-shadow: none !important; }
.v2 [data-logo] { background: #1A6C56; padding: 56px 64px 48px; border-radius: 24px; box-shadow: 0 24px 60px rgba(15,31,26,0.25); }  /* green box behind the white logo (user 2026-11-30) */
.v2 [data-vignette] { display: none !important; }
.v2 [data-bg] [data-inksvg] { fill: ${V2.ink} !important; }
.v2 [data-bg] [data-inkline] { stroke: ${V2.ink} !important; }
.v2 [data-bg] [data-darkimg] { filter: brightness(0) !important; }
.v2 [data-panel] { background: radial-gradient(circle at 50% 40%, #1F8A70 0%, #0E5A47 70%, #0B4A3C 100%) !important; }
`;
