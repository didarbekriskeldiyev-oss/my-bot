import React from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {FONTS, ensureFonts} from '../style/fonts';
import {LogoAnim} from '../style/LogoAnim';
ensureFonts();

/** A voiceover explainer about one product (e.g. a medicine): white stage, the product photo, info cards that
 *  pop in line by line, a stock shot with a caption, a glucose-style line graph, a warning card, subtitles in a
 *  dark pill, calm music under the voice, green logo end card. All content comes from the spec (JSON). */
const GREEN = '#1A6C56', MINT = '#78CEB7', INK = '#14261F';
type Sub = {start: number; end: number; text: string; accent?: string[]};
type Scene =
  | {kind: 'photo'; start: number; end: number; src: string; title?: string; sub?: string; tag?: string; zoom?: [number, number]}
  | {kind: 'list'; start: number; end: number; title: string; items: {text: string; at: number; strong?: boolean}[]; photo?: string}
  | {kind: 'video'; start: number; end: number; src: string; from?: number; caption?: string; captionSub?: string}
  | {kind: 'graph'; start: number; end: number; title: string; sub?: string}
  | {kind: 'warn'; start: number; end: number; title: string; items: {text: string; at: number}[]};
export type DrugSpec = {voice: string; music: string; musicVol: number; duration: number; end: {line: string; wish: string; len: number}; scenes: Scene[]; subs: Sub[]};

const useIn = (at: number, d = 14) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  return spring({frame: f - Math.round(at * fps), fps, config: {damping: d, stiffness: 160}});
};
const Fade: React.FC<{len: number; children: React.ReactNode}> = ({len, children}) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{opacity: interpolate(f, [0, 8, len - 8, len], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{children}</AbsoluteFill>;
};
const H: React.CSSProperties = {fontFamily: FONTS.montserrat, fontWeight: 800, color: INK, textAlign: 'center'};

const Photo: React.FC<{s: Extract<Scene, {kind: 'photo'}>}> = ({s}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const L = (s.end - s.start) * fps;
  const z = s.zoom ?? [1.0, 1.12]; const t = useIn(0.1); const g = useIn(0.5);
  return <AbsoluteFill style={{background: '#fff'}}>
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', top: 160}}>
      <Img src={staticFile(s.src)} style={{width: 1000, transform: `scale(${interpolate(f, [0, L], z)})`}} />
    </AbsoluteFill>
    {s.title ? <div style={{...H, position: 'absolute', top: 250, width: '100%', fontSize: 104, letterSpacing: '-0.02em',
      opacity: t, transform: `translateY(${(1 - t) * 40}px)`}}>{s.title}</div> : null}
    {s.sub ? <div style={{...H, position: 'absolute', top: 380, width: '100%', fontSize: 46, fontWeight: 700, color: GREEN, opacity: g}}>{s.sub}</div> : null}
    {s.tag ? <div style={{position: 'absolute', top: 470, width: '100%', display: 'flex', justifyContent: 'center', opacity: g}}>
      <div style={{background: GREEN, color: '#fff', fontFamily: FONTS.montserrat, fontWeight: 700, fontSize: 38, padding: '12px 30px', borderRadius: 40}}>{s.tag}</div>
    </div> : null}
  </AbsoluteFill>;
};

const Item: React.FC<{text: string; at: number; strong?: boolean; warn?: boolean}> = ({text, at, strong, warn}) => {
  const p = useIn(at);
  return <div style={{display: 'flex', alignItems: 'center', gap: 26, margin: '14px 0', opacity: p, transform: `translateX(${(1 - p) * -60}px)`}}>
    <div style={{width: 54, height: 54, flex: 'none', borderRadius: 27, background: warn ? '#E9A23B' : strong ? GREEN : MINT, color: '#fff',
      display: 'flex', justifyContent: 'center', alignItems: 'center', fontFamily: FONTS.montserrat, fontWeight: 800, fontSize: 34}}>{warn ? '!' : strong ? '+' : '✓'}</div>
    <div style={{fontFamily: FONTS.montserrat, fontWeight: strong ? 800 : 700, fontSize: strong ? 50 : 44, color: strong ? GREEN : INK, lineHeight: 1.15}}>{text}</div>
  </div>;
};

const List: React.FC<{s: Extract<Scene, {kind: 'list'}> | Extract<Scene, {kind: 'warn'}>; warn?: boolean}> = ({s, warn}) => {
  const t = useIn(0);
  const photo = 'photo' in s ? s.photo : undefined;
  return <AbsoluteFill style={{background: '#fff'}}>
    {photo ? <Img src={staticFile(photo)} style={{position: 'absolute', right: -60, top: 120, width: 520, opacity: 0.9}} /> : null}
    <div style={{position: 'absolute', left: 90, right: 90, top: photo ? 520 : 330}}>
      <div style={{...H, textAlign: 'left', fontSize: 84, color: warn ? '#B4561B' : INK, opacity: t, transform: `translateY(${(1 - t) * 30}px)`, marginBottom: 30}}>
        {s.title}<span style={{color: warn ? '#E9A23B' : MINT}}>.</span></div>
      {s.items.map((it, i) => <Item key={i} text={it.text} at={it.at - s.start} strong={'strong' in it ? it.strong : false} warn={warn} />)}
    </div>
  </AbsoluteFill>;
};

const Video: React.FC<{s: Extract<Scene, {kind: 'video'}>}> = ({s}) => {
  const {fps} = useVideoConfig(); const p = useIn(0.3);
  return <AbsoluteFill>
    <OffthreadVideo src={staticFile(s.src)} startFrom={Math.round((s.from ?? 0) * fps)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0.55), rgba(0,0,0,0) 40%, rgba(0,0,0,0) 60%, rgba(0,0,0,0.5))'}} />
    {s.caption ? <div style={{position: 'absolute', top: 260, width: '100%', textAlign: 'center', opacity: p, transform: `scale(${0.9 + 0.1 * p})`}}>
      <div style={{fontFamily: FONTS.montserrat, fontWeight: 800, fontSize: 96, color: '#fff', textShadow: '0 4px 24px rgba(0,0,0,0.6)'}}>{s.caption}</div>
      {s.captionSub ? <div style={{fontFamily: FONTS.montserrat, fontWeight: 700, fontSize: 46, color: '#fff', marginTop: 16, display: 'inline-block', background: 'rgba(26,108,86,0.9)', padding: '10px 28px', borderRadius: 30}}>{s.captionSub}</div> : null}
    </div> : null}
  </AbsoluteFill>;
};

const Graph: React.FC<{s: Extract<Scene, {kind: 'graph'}>}> = ({s}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = useIn(0);
  const pts = [0.55, 0.35, 0.62, 0.3, 0.58, 0.45, 0.5, 0.47, 0.5, 0.49, 0.5];
  const W = 860, Hh = 520; const prog = interpolate(f, [8, (s.end - s.start) * fps - 20], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const d = pts.map((y, i) => `${i ? 'L' : 'M'}${(i / (pts.length - 1)) * W},${y * Hh}`).join(' ');
  return <AbsoluteFill style={{background: '#fff'}}>
    <div style={{...H, position: 'absolute', top: 300, width: '100%', fontSize: 70, opacity: t}}>{s.title}<span style={{color: MINT}}>.</span></div>
    {s.sub ? <div style={{...H, position: 'absolute', top: 410, width: '100%', fontSize: 44, fontWeight: 700, color: GREEN, opacity: t}}>{s.sub}</div> : null}
    <svg width={W} height={Hh} style={{position: 'absolute', left: 110, top: 600, overflow: 'visible'}}>
      <rect x={0} y={Hh * 0.4} width={W} height={Hh * 0.2} fill={MINT} opacity={0.25} rx={16} />
      {[0, 0.25, 0.5, 0.75, 1].map((y) => <line key={y} x1={0} x2={W} y1={y * Hh} y2={y * Hh} stroke="#E3ECE8" strokeWidth={3} />)}
      <path d={d} fill="none" stroke={GREEN} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - prog} />
      <text x={W - 10} y={Hh * 0.4 - 18} textAnchor="end" fontFamily={FONTS.montserrat} fontWeight={700} fontSize={34} fill={GREEN}>норма</text>
    </svg>
  </AbsoluteFill>;
};

const Subs: React.FC<{subs: Sub[]}> = ({subs}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = f / fps;
  const s = subs.find((x) => t >= x.start && t < x.end + 0.15);
  if (!s) return null;
  const acc = (w: string) => (s.accent ?? []).some((a) => w.toLowerCase().replace(/[.,!?]/g, '').startsWith(a));
  return <div style={{position: 'absolute', bottom: 330, width: '100%', display: 'flex', justifyContent: 'center'}}>
    <div style={{maxWidth: 920, background: 'rgba(20,38,31,0.82)', borderRadius: 28, padding: '18px 34px', textAlign: 'center',
      fontFamily: FONTS.montserrat, fontWeight: 800, fontSize: 52, lineHeight: 1.2, color: '#fff'}}>
      {s.text.split(' ').map((w, i) => <React.Fragment key={i}>{i ? ' ' : ''}<span style={{color: acc(w) ? MINT : '#fff'}}>{w}</span></React.Fragment>)}
    </div>
  </div>;
};

export const drugLen = (s: DrugSpec, fps = 30) => Math.round((s.duration + s.end.len) * fps);

export const DrugInfo: React.FC<DrugSpec> = (s) => {
  const {fps, durationInFrames: D} = useVideoConfig(); const f = useCurrentFrame();
  const fr = (t: number) => Math.round(t * fps); const endAt = fr(s.duration);
  return <AbsoluteFill style={{background: '#fff'}}>
    {s.scenes.map((c, i) => <Sequence key={i} from={fr(c.start)} durationInFrames={fr(c.end) - fr(c.start)}>
      <Fade len={fr(c.end) - fr(c.start)}>
        {c.kind === 'photo' ? <Photo s={c} /> : c.kind === 'video' ? <Video s={c} /> : c.kind === 'graph' ? <Graph s={c} />
          : c.kind === 'warn' ? <List s={c} warn /> : <List s={c} />}
      </Fade>
    </Sequence>)}
    <Subs subs={s.subs} />
    <Sequence from={endAt}>
      <AbsoluteFill style={{background: GREEN, justifyContent: 'center', alignItems: 'center', flexDirection: 'column',
        opacity: interpolate(f, [endAt, endAt + 8], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
        <LogoAnim width={820} startFrame={4} />
        <div style={{marginTop: 70, fontFamily: FONTS.montserrat, fontWeight: 800, fontSize: 64, color: '#fff'}}>{s.end.line}</div>
        <div style={{marginTop: 26, fontFamily: FONTS.cormorant, fontStyle: 'italic', fontWeight: 700, fontSize: 70, color: '#A8E6D3'}}>{s.end.wish}</div>
      </AbsoluteFill>
    </Sequence>
    <Audio src={staticFile(s.voice)} />
    <Audio src={staticFile(s.music)} volume={(x) => interpolate(x, [0, 10, endAt, endAt + 6, D - 20, D], [0, s.musicVol, s.musicVol, s.musicVol * 2.5, s.musicVol * 2.5, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
  </AbsoluteFill>;
};
