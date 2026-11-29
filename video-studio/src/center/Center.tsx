import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ensureFonts} from '../style/fonts';

ensureFonts();

/** Animated promo for a Medeu district leisure centre (no footage): computer voice + kinetic cards.
 *  One scene per spoken sentence; times are absolute seconds (from tools/center_video.py). */
export type ClubIcon = 'mic' | 'dance' | 'craft' | 'theatre' | 'karate' | 'judo' | 'wrestle' | 'mma' | 'chess' | 'music' | 'paint' | 'debate' | 'leaf' | 'aikido' | 'star';
export type CenterScene =
  | {type: 'name'; start: number; end: number}
  | {type: 'tag'; start: number; end: number; text: string}
  | {type: 'clubs'; start: number; end: number; count: number; title?: string; clubs: {label: string; icon: ClubIcon; at: number}[]}
  | {type: 'people'; start: number; end: number; count: number; label: string}
  | {type: 'address'; start: number; end: number; lines: string[]; label?: string}
  | {type: 'leader'; start: number; end: number; role: string; name: string}
  | {type: 'end'; start: number; end: number; line: string};
export type CenterSpec = {
  fps: number; duration: number; name: string; district: string; kind: 'creative' | 'sport'; handle: string;
  scenes: CenterScene[]; phrases: {start: number; end: number; text: string}[];
  voice: string; music: string; sfx: {src: string; at: number; volume: number}[];
  footage?: {start: number; end: number; src: string; from: number; rate?: number}[];   // the centre's own reel shots behind some scenes
};

/** One shot of the centre's own video, slowly zooming, darkened and tinted so the cards stay readable. */
const Shot: React.FC<{src: string; from: number; dur: number; kind: 'creative' | 'sport'; rate?: number}> = ({src, from, dur, kind, rate = 1}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const z = interpolate(f, [0, dur * fps], [1.0, 1.08]);
  const fade = interpolate(f, [0, 5], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{opacity: fade}}>
      <AbsoluteFill style={{transform: `scale(${z})`}}>
        <OffthreadVideo src={staticFile(src)} startFrom={Math.round(from * fps)} playbackRate={rate} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: kind === 'sport'
        ? 'linear-gradient(180deg, rgba(11,18,64,0.55) 0%, rgba(11,18,64,0.25) 45%, rgba(11,18,64,0.75) 100%)'
        : 'linear-gradient(180deg, rgba(122,46,142,0.45) 0%, rgba(232,80,91,0.18) 45%, rgba(122,46,142,0.70) 100%)'}} />
    </AbsoluteFill>
  );
};

const PAL = {
  creative: {bg1: '#FFB86B', bg2: '#E8505B', bg3: '#7A2E8E', card: 'rgba(255,255,255,0.16)', accent: '#FFE27A', ink: '#FFFFFF'},
  sport: {bg1: '#1B2A6B', bg2: '#0B1240', bg3: '#E63946', card: 'rgba(255,255,255,0.10)', accent: '#FFC53D', ink: '#FFFFFF'},
};
const FONT = 'Montserrat';

const Icon: React.FC<{k: ClubIcon; size: number; color: string}> = ({k, size, color}) => {
  const s = {stroke: color, strokeWidth: 2.4, fill: 'none', strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  const head = (x: number, y: number) => <circle cx={x} cy={y} r="2.4" fill={color} />;
  return (
    <svg viewBox="0 0 32 32" width={size} height={size}>
      {k === 'mic' && <><rect x="12" y="4" width="8" height="14" rx="4" {...s} /><path d="M8 15 Q8 23 16 23 Q24 23 24 15 M16 23 L16 28 M11 28 L21 28" {...s} /></>}
      {k === 'dance' && <>{head(17, 5)}<path d="M17 8 L15 17 L20 22 L18 29 M15 17 L10 25 M16 11 L23 7 M16 11 L9 12" {...s} /></>}
      {k === 'craft' && <><circle cx="9" cy="23" r="4" {...s} /><circle cx="23" cy="23" r="4" {...s} /><path d="M12 20 L24 5 M20 20 L8 5" {...s} /></>}
      {k === 'theatre' && <><path d="M5 6 Q12 9 19 6 L18 17 Q12 24 6 17 Z" {...s} /><path d="M14 13 Q20 16 27 13 L26 24 Q20 31 14 24" {...s} /><path d="M9 11 L10 11 M14 11 L15 11 M9 15 Q12 18 15 15" {...s} /></>}
      {k === 'karate' && <>{head(16, 5)}<path d="M16 8 L16 18 L10 28 M16 18 L22 28 M16 11 L27 9 M16 11 L8 15" {...s} /><path d="M12 16 L20 16" {...s} strokeWidth={3.5} /></>}
      {k === 'judo' && <><path d="M9 6 L16 13 L23 6 M9 6 L7 28 L25 28 L23 6 M16 13 L16 28" {...s} /><path d="M8 18 L24 18" {...s} strokeWidth={3.5} /></>}
      {k === 'wrestle' && <>{head(9, 7)}{head(23, 7)}<path d="M9 10 L11 19 L8 28 M11 19 L14 28 M23 10 L21 19 L24 28 M21 19 L18 28 M10 13 L22 13" {...s} /></>}
      {k === 'mma' && <><path d="M8 12 Q8 6 14 6 L22 6 Q26 6 26 11 L26 18 Q26 22 22 22 L12 22 Q8 22 8 18 Z M8 14 L14 14 M12 22 L12 27 L22 27 L22 22" {...s} /></>}
      {k === 'chess' && <><path d="M10 28 L24 28 M12 25 L22 25 L20 17 Q24 13 20 7 Q16 4 12 9 L15 12 L11 15 L14 17 Z" {...s} /></>}
      {k === 'music' && <><path d="M12 24 L12 7 L25 4 L25 21" {...s} /><circle cx="9" cy="24" r="3.5" {...s} /><circle cx="22" cy="21" r="3.5" {...s} /></>}
      {k === 'paint' && <><path d="M16 4 Q4 4 4 16 Q4 28 15 28 Q18 28 17 24 Q16 21 20 21 L24 21 Q28 21 28 16 Q28 4 16 4 Z" {...s} /><circle cx="10" cy="14" r="1.8" fill={color} /><circle cx="15" cy="9" r="1.8" fill={color} /><circle cx="21" cy="10" r="1.8" fill={color} /></>}
      {k === 'debate' && <><path d="M4 6 L18 6 L18 15 L10 15 L6 19 L6 15 L4 15 Z" {...s} /><path d="M14 18 L14 24 L22 24 L26 28 L26 24 L28 24 L28 12 L22 12" {...s} /></>}
      {k === 'leaf' && <><path d="M6 26 Q6 8 26 6 Q26 24 8 26 Z M6 26 L18 14" {...s} /></>}
      {k === 'aikido' && <><circle cx="16" cy="16" r="11" {...s} /><path d="M16 5 Q22 10 16 16 Q10 22 16 27" {...s} /></>}
      {k === 'star' && <path d="M16 4 L19.5 12 L28 12.8 L21.5 18.5 L23.5 27 L16 22.5 L8.5 27 L10.5 18.5 L4 12.8 L12.5 12 Z" {...s} />}
    </svg>
  );
};

const Bg: React.FC<{kind: 'creative' | 'sport'}> = ({kind}) => {
  const f = useCurrentFrame();
  const p = PAL[kind];
  const blobs = [0, 1, 2, 3, 4, 5];
  return (
    <AbsoluteFill style={{background: `linear-gradient(${160 + Math.sin(f / 90) * 12}deg, ${p.bg1} 0%, ${p.bg2} 55%, ${p.bg3} 100%)`}}>
      {blobs.map((i) => (
        <div key={i} style={{position: 'absolute', left: `${(i * 37 + f * (0.12 + i * 0.03)) % 120 - 10}%`, top: `${(i * 23 + 10) % 90}%`,
          width: 180 + i * 60, height: 180 + i * 60, borderRadius: '50%', background: i % 2 ? 'rgba(255,255,255,0.08)' : 'rgba(255,255,255,0.05)',
          filter: 'blur(2px)', transform: `scale(${1 + 0.1 * Math.sin(f / 30 + i)})`}} />
      ))}
      {kind === 'sport' ? <div style={{position: 'absolute', inset: 0, background: `repeating-linear-gradient(115deg, transparent 0 60px, rgba(255,255,255,0.035) 60px 64px)`,
        transform: `translateX(${(f * 2) % 64}px)`}} /> : null}
    </AbsoluteFill>
  );
};

const useScene = (start: number, end: number) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const inn = spring({frame: Math.round((t - start) * fps), fps, config: {damping: 14, stiffness: 160}});
  const out = interpolate(t, [end - 0.25, end], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const sp = (at: number, d = 12, st = 200) => spring({frame: Math.round((t - at) * fps), fps, config: {damping: d, stiffness: st}});
  return {t, inn, out, sp, on: t >= start && t < end};
};

const Scene: React.FC<{s: CenterScene; spec: CenterSpec}> = ({s, spec}) => {
  const {t, inn, out, sp, on} = useScene(s.start, s.end);
  if (!on) return null;
  const p = PAL[spec.kind];
  const box: React.CSSProperties = {position: 'absolute', left: 70, right: 70, borderRadius: 48, background: p.card,
    border: '3px solid rgba(255,255,255,0.35)', backdropFilter: 'blur(8px)', boxShadow: '0 30px 80px rgba(0,0,0,0.25)'};
  const shadow = '0 8px 30px rgba(0,0,0,0.35)';
  if (s.type === 'name') {
    const fs = Math.min(190, 1180 / Math.max(4, spec.name.length));  // wide Kazakh letters must fit with the quotes
    return (
      <AbsoluteFill style={{opacity: out, alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 30}}>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 46, color: p.accent, letterSpacing: 6, opacity: sp(s.start + 0.1),
          transform: `translateY(${(1 - sp(s.start + 0.1)) * -40}px)`}}>{spec.district.toUpperCase()}</div>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: fs, color: p.ink, lineHeight: 1, textShadow: shadow, textAlign: 'center',
          transform: `scale(${interpolate(inn, [0, 1], [2.2, 1])}) rotate(${interpolate(inn, [0, 1], [-8, 0])}deg)`, opacity: inn}}>«{spec.name}»</div>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 58, color: p.ink, opacity: sp(s.start + 0.45),
          transform: `translateY(${(1 - sp(s.start + 0.45)) * 50}px)`, borderTop: `5px solid ${p.accent}`, paddingTop: 20}}>демалыс орталығы</div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'tag') {
    return (
      <AbsoluteFill style={{opacity: out, alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 40}}>
        <div style={{width: 260, height: 260, borderRadius: 130, background: p.accent, display: 'flex', alignItems: 'center', justifyContent: 'center',
          transform: `scale(${inn}) rotate(${(1 - inn) * -90}deg)`, boxShadow: shadow}}>
          <Icon k={spec.kind === 'sport' ? 'star' : 'paint'} size={150} color={spec.kind === 'sport' ? '#1B2A6B' : '#E8505B'} /></div>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 84, color: p.ink, textAlign: 'center', lineHeight: 1.15, padding: '0 60px',
          opacity: sp(s.start + 0.25), transform: `translateY(${(1 - sp(s.start + 0.25)) * 60}px)`, textShadow: shadow}}>{s.text}</div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'clubs') {
    const n = Math.round(interpolate(t - s.start, [0, 0.5], [0, s.count], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
    const cols = s.clubs.length > 4 ? 2 : 1;
    return (
      <AbsoluteFill style={{opacity: out}}>
        <div style={{position: 'absolute', top: 230, width: '100%', display: 'flex', alignItems: 'baseline', justifyContent: 'center', gap: 24,
          opacity: inn, transform: `scale(${interpolate(inn, [0, 1], [1.6, 1])})`}}>
          {s.count ? <span style={{fontFamily: 'Rubik', fontWeight: 800, fontSize: 220, color: p.accent, lineHeight: 1, textShadow: shadow}}>{n}</span> : null}
          <span style={{fontFamily: FONT, fontWeight: 900, fontSize: s.count ? 80 : 96, color: s.count ? p.ink : p.accent, textShadow: shadow}}>{s.title ?? 'ҮЙІРМЕ'}</span>
        </div>
        <div style={{position: 'absolute', top: 560, left: 70, right: 70, display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: 28}}>
          {s.clubs.map((c, i) => {
            const k = sp(c.at, 10, 220);
            return (
              <div key={i} style={{display: 'flex', alignItems: 'center', gap: 26, padding: cols === 2 ? '26px 24px' : '28px 36px', borderRadius: 36,
                background: p.card, border: '3px solid rgba(255,255,255,0.35)', opacity: k,
                transform: `translateX(${(1 - k) * (i % 2 ? 260 : -260)}px) scale(${interpolate(k, [0, 1], [0.8, 1])})`}}>
                <div style={{width: cols === 2 ? 96 : 120, height: cols === 2 ? 96 : 120, flex: 'none', borderRadius: 30, background: p.accent,
                  display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Icon k={c.icon} size={cols === 2 ? 70 : 88} color={spec.kind === 'sport' ? '#1B2A6B' : '#C2185B'} /></div>
                <span style={{fontFamily: FONT, fontWeight: 800, fontSize: cols === 2 ? 44 : 62, color: p.ink, lineHeight: 1.1}}>{c.label}</span>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'people') {
    const n = Math.round(interpolate(t - s.start, [0.1, 1.4], [0, s.count], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
    const dots = 40;
    return (
      <AbsoluteFill style={{opacity: out, alignItems: 'center', justifyContent: 'center', flexDirection: 'column'}}>
        <div style={{fontFamily: 'Rubik', fontWeight: 800, fontSize: 300, color: p.accent, lineHeight: 1, textShadow: shadow,
          transform: `scale(${interpolate(inn, [0, 1], [0.5, 1])})`}}>{n}<span style={{fontSize: 140}}>+</span></div>
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 64, color: p.ink, marginTop: 10, textAlign: 'center', padding: '0 70px', textShadow: shadow}}>{s.label}</div>
        <div style={{display: 'flex', flexWrap: 'wrap', width: 800, gap: 14, justifyContent: 'center', marginTop: 60}}>
          {[...Array(dots)].map((_, i) => {
            const k = sp(s.start + 0.2 + i * 0.03, 9, 260);
            return <div key={i} style={{transform: `scale(${k})`}}>
              <svg width="44" height="44" viewBox="0 0 24 24"><circle cx="12" cy="7" r="4.5" fill={i % 3 ? p.ink : p.accent} />
                <path d="M3 23 Q3 13 12 13 Q21 13 21 23 Z" fill={i % 3 ? p.ink : p.accent} /></svg></div>;
          })}
        </div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'address') {
    const drop = sp(s.start + 0.1, 8, 180);
    return (
      <AbsoluteFill style={{opacity: out}}>
        <div style={{position: 'absolute', top: 250, width: '100%', display: 'flex', justifyContent: 'center'}}>
          <svg width="230" height="300" viewBox="0 0 24 32" style={{transform: `translateY(${(1 - drop) * -500}px)`, filter: 'drop-shadow(0 20px 20px rgba(0,0,0,0.3))'}}>
            <path d="M12 31 Q2 18 2 11 A10 10 0 0 1 22 11 Q22 18 12 31 Z" fill={p.accent} /><circle cx="12" cy="11" r="4" fill={spec.kind === 'sport' ? '#1B2A6B' : '#E8505B'} />
          </svg>
        </div>
        <div style={{...box, top: 640, padding: '50px 54px', opacity: inn, transform: `translateY(${(1 - inn) * 120}px)`}}>
          <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 40, color: p.accent, letterSpacing: 4, marginBottom: 18}}>{s.label ?? 'МЕКЕНЖАЙЫ'}</div>
          {s.lines.map((l, i) => (
            <div key={i} style={{fontFamily: FONT, fontWeight: i === s.lines.length - 1 ? 900 : 700, fontSize: i === s.lines.length - 1 ? 66 : 50,
              color: p.ink, lineHeight: 1.25, opacity: sp(s.start + 0.3 + i * 0.25), transform: `translateX(${(1 - sp(s.start + 0.3 + i * 0.25)) * 80}px)`}}>{l}</div>
          ))}
        </div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'leader') {
    return (
      <AbsoluteFill style={{opacity: out, alignItems: 'center', justifyContent: 'center', flexDirection: 'column'}}>
        <div style={{width: 300, height: 300, borderRadius: 150, background: p.card, border: `6px solid ${p.accent}`, display: 'flex',
          alignItems: 'center', justifyContent: 'center', transform: `scale(${inn})`}}>
          <svg width="190" height="190" viewBox="0 0 24 24"><circle cx="12" cy="8" r="5" fill={p.ink} /><path d="M2 24 Q2 14 12 14 Q22 14 22 24 Z" fill={p.ink} /></svg>
        </div>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 46, color: p.accent, letterSpacing: 5, marginTop: 50, opacity: sp(s.start + 0.2)}}>{s.role.toUpperCase()}</div>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: Math.min(84, 1700 / s.name.length), color: p.ink, textAlign: 'center', padding: '0 60px',
          marginTop: 20, lineHeight: 1.15, textShadow: shadow, opacity: sp(s.start + 0.35), transform: `translateY(${(1 - sp(s.start + 0.35)) * 60}px)`}}>{s.name}</div>
      </AbsoluteFill>
    );
  }
  // end card
  return (
    <AbsoluteFill style={{opacity: interpolate(t, [s.start, s.start + 0.3], [0, 1], {extrapolateRight: 'clamp'}), alignItems: 'center', justifyContent: 'center',
      flexDirection: 'column', gap: 34}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: Math.min(150, 1400 / spec.name.length), color: p.ink, textShadow: shadow,
        transform: `scale(${interpolate(inn, [0, 1], [0.6, 1])})`}}>«{spec.name}»</div>
      <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 66, color: p.accent, opacity: sp(s.start + 0.3), maxWidth: 900, textAlign: 'center',
        lineHeight: 1.2}}>{s.line}</div>
      <div style={{marginTop: 30, padding: '18px 40px', borderRadius: 40, background: 'rgba(0,0,0,0.25)', fontFamily: FONT, fontWeight: 700, fontSize: 46,
        color: p.ink, opacity: sp(s.start + 0.6)}}>Instagram: {spec.handle}</div>
    </AbsoluteFill>
  );
};

const Captions: React.FC<{spec: CenterSpec}> = ({spec}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const cur = spec.phrases.find((p) => t >= p.start && t < p.end);
  const sc = spec.scenes.find((x) => t >= x.start && t < x.end);
  if (!cur || !sc || sc.type === 'name' || sc.type === 'end') return null;   // the big title already says it
  const k = spring({frame: Math.round((t - cur.start) * fps), fps, config: {damping: 14, stiffness: 240}});
  return (
    <div style={{position: 'absolute', bottom: 200, width: '100%', display: 'flex', justifyContent: 'center', opacity: k}}>
      <span style={{maxWidth: 940, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 54, color: '#fff', lineHeight: 1.25,
        background: 'rgba(0,0,0,0.38)', padding: '12px 28px', borderRadius: 22, transform: `translateY(${(1 - k) * 20}px)`}}>{cur.text}</span>
    </div>
  );
};

export const Center: React.FC<{spec: CenterSpec}> = ({spec}) => {
  const {fps} = useVideoConfig();
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Bg kind={spec.kind} />
      {(spec.footage ?? []).map((x, i) => (
        <Sequence key={i} from={Math.round(x.start * fps)} durationInFrames={Math.max(1, Math.round((x.end - x.start) * fps))}>
          <Shot src={x.src} from={x.from} dur={x.end - x.start} kind={spec.kind} rate={x.rate} />
        </Sequence>
      ))}
      {spec.scenes.map((s, i) => <Scene key={i} s={s} spec={spec} />)}
      <Captions spec={spec} />
      {spec.voice ? <Audio src={staticFile(spec.voice)} /> : null}
      {spec.music ? <Audio src={staticFile(spec.music)} volume={(fr) => 0.10 * interpolate(fr, [Math.round(spec.duration * fps) - fps, Math.round(spec.duration * fps)], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} /> : null}
      {spec.sfx.map((x, i) => <Sequence key={i} from={Math.round(x.at * fps)}><Audio src={staticFile(x.src)} volume={x.volume} /></Sequence>)}
      <AbsoluteFill style={{background: '#fff', opacity: interpolate(f % Math.round(fps * 1000), [0, 4], [0.5, 0], {extrapolateRight: 'clamp'})}} />
    </AbsoluteFill>
  );
};
