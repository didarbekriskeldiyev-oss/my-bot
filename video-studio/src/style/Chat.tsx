import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

/** A messenger-style chat screen (dark theme): incoming bubbles pop in one by one.
 *  Times in seconds, relative to the video start. Used for «patient's message» parts of posts. */
export type ChatSpec = {start: number; end: number; msgs: {text: string; at: number; time?: string}[]};

const FONT = "-apple-system, 'SF Pro Text', 'Helvetica Neue', Roboto, Arial, sans-serif";

/** faint doodle wallpaper (simple generic shapes, tiled) */
const Wallpaper: React.FC = () => {
  const st = {fill: 'none', stroke: 'rgba(255,255,255,0.07)', strokeWidth: 3, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  return (
    <svg width="100%" height="100%" style={{position: 'absolute', inset: 0}}>
      <defs>
        <pattern id="doodle" width="360" height="360" patternUnits="userSpaceOnUse">
          <circle cx="50" cy="50" r="22" {...st} />
          <path d="M140 30 l12 24 26 4 -19 18 5 26 -24 -13 -24 13 5 -26 -19 -18 26 -4z" {...st} />
          <path d="M260 60 c0 -20 30 -20 30 0 c0 -20 30 -20 30 0 c0 25 -30 40 -30 50 c0 -10 -30 -25 -30 -50z" {...st} />
          <rect x="30" y="150" width="70" height="50" rx="10" {...st} />
          <path d="M40 160 l25 20 25 -20" {...st} />
          <path d="M160 170 q30 -40 60 0 t60 0" {...st} />
          <circle cx="300" cy="200" r="12" {...st} />
          <path d="M60 280 l30 -30 30 30 -30 30z" {...st} />
          <path d="M170 260 h50 v50 h-50z M180 270 h30 M180 285 h30 M180 300 h20" {...st} />
          <path d="M280 270 c20 0 30 20 20 35 c-10 15 -35 10 -38 -5 c-3 -15 5 -30 18 -30z" {...st} />
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill="url(#doodle)" />
    </svg>
  );
};

const Bubble: React.FC<{text: string; time: string; first: boolean; t0: number}> = ({text, time, first, t0}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const k = spring({frame: f - t0, fps, config: {damping: 16, stiffness: 180}});
  if (f < t0) return null;
  return (
    <div style={{alignSelf: 'flex-start', maxWidth: '80%', position: 'relative', opacity: Math.min(1, k * 1.4),
      transform: `translateY(${(1 - k) * 30}px) scale(${0.92 + 0.08 * k})`, transformOrigin: 'left bottom'}}>
      {first ? (
        <svg width="26" height="30" style={{position: 'absolute', left: -18, top: 0}}>
          <path d="M26 0 H4 Q0 0 3 4 L26 30z" fill="#1f2c34" />
        </svg>
      ) : null}
      <div style={{background: '#1f2c34', color: '#e9edef', fontFamily: FONT, fontSize: 58, lineHeight: 1.25,
        padding: '22px 30px 18px 34px', borderRadius: 34, borderTopLeftRadius: first ? 8 : 34,
        boxShadow: '0 2px 3px rgba(0,0,0,0.25)', display: 'flex', alignItems: 'flex-end', flexWrap: 'wrap', columnGap: 26}}>
        <span>{text}</span>
        <span style={{fontSize: 34, color: 'rgba(233,237,239,0.6)', marginLeft: 'auto', transform: 'translateY(6px)'}}>{time}</span>
      </div>
    </div>
  );
};

export const Chat: React.FC<ChatSpec> = ({start, end, msgs}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const len = Math.round((end - start) * fps);
  const o = interpolate(f, [0, 6, len - 6, len], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: '#0b141a', opacity: o}}>
      <Wallpaper />
      <AbsoluteFill style={{justifyContent: 'center', padding: '0 70px 0 90px'}}>
        <div style={{display: 'flex', flexDirection: 'column', gap: 22}}>
          {msgs.map((m, i) => (
            <Bubble key={i} text={m.text} time={m.time ?? '11:16'} first={i === 0} t0={Math.round((m.at - start) * fps)} />
          ))}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** A message card over the speaker (grey rounded card, default-avatar circle on top, bold white centred text):
 *  pops in like a notification and stays while the message is read. */
export type NoteSpec = {start: number; end: number; text: string; y?: number};

const Avatar: React.FC<{size: number}> = ({size}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    <circle cx="50" cy="50" r="50" fill="#c9d9f2" />
    <circle cx="50" cy="39" r="17" fill="#3d7be0" />
    <path d="M18 84 C22 62 36 58 50 58 C64 58 78 62 82 84 Q66 92 50 92 Q34 92 18 84z" fill="#3d7be0" />
  </svg>
);

export const NoteCard: React.FC<NoteSpec> = ({start, end, text, y}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const len = Math.round((end - start) * fps);
  const k = spring({frame: f, fps, config: {damping: 14, stiffness: 160}});
  const out = interpolate(f, [len - 8, len], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'flex-start', paddingTop: y ?? 1080, opacity: Math.min(1, k * 1.5) * out}}>
      <div style={{position: 'relative', width: 880, transform: `translateY(${(1 - k) * 60}px) scale(${0.9 + 0.1 * k})`}}>
        <div style={{position: 'absolute', left: '50%', top: -84, transform: 'translateX(-50%)'}}><Avatar size={168} /></div>
        <div style={{background: 'rgba(88,88,88,0.92)', borderRadius: 30, padding: '108px 44px 52px', textAlign: 'center', color: '#fff',
          fontFamily: "'Montserrat User', Montserrat, sans-serif", fontWeight: 700, fontSize: 54, lineHeight: 1.32,
          boxShadow: '0 8px 30px rgba(0,0,0,0.25)'}}>{text}</div>
      </div>
    </AbsoluteFill>
  );
};
