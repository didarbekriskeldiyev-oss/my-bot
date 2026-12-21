import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ensureFonts} from '../style/fonts';
import {Subtitles, Phrase} from '../style/Subtitle';
import {Title, Stat} from '../style/Title';
import {EndCard} from '../style/EndCard';
import {Exercise, ExerciseSpec} from '../style/Exercise';
import {ListCard, ListSpec, ActivityIcons, IconsSpec} from '../style/ListCard';
import {BrandEnd} from '../promo/Promo';
import {KaspiBanner, KaspiSpec, Bubbles, BubblesSpec} from '../style/KaspiBanner';
import {PointWords, PointGroup} from '../style/PointWords';
import {ReviewClip, ReviewCard, AdvCard, AdvSpec, SlamText, SlamSpec} from '../style/Review';
import {BodyMap, BodyMapSpec} from '../style/BodyMap';
import {CrossSection, XSectionSpec} from '../style/CrossSection';
import {SpineDisc, SpineSpec} from '../style/SpineDisc';
import {StageAnim, StageSpec} from '../style/StageAnim';
import {FaceNerve, FaceSpec} from '../style/FaceNerve';
import {Chat, ChatSpec, NoteCard, NoteSpec} from '../style/Chat';
import {TriTitle, CardStage, cardAmount, Paper, PAPER_CSS} from '../style/V2';

ensureFonts();

/** One piece of the timeline. Times in seconds.
 *  voice: which cleaned audio file + its in/out points.
 *  video: what is on screen (speaker clip with same in-point, or a B-roll clip). */
export type Seg = {
  at: number; dur: number;
  voice?: {src: string; from: number};
  video: {src: string; from: number; zoom?: [number, number]; flip?: boolean; blur?: number; card?: ReviewCard; shake?: boolean; rate?: number;   // rate < 1: slowed so a short B-roll never freezes
    under?: {src: string; from: number}};   // v2: stock footage behind a white-stage animation
  flash?: boolean;  // quick light flash on this cut
  hard?: boolean;   // minimal: a hard cut here (the shot before ends with its clip — no crossfade over a frozen frame)
};
export type TitleSpec = {start: number; end: number; bold: string; italic?: string; icon?: boolean; y?: number; num?: string; pre?: string};
export type EditSpec = {
  fps: number; duration: number; segs: Seg[]; phrases: Phrase[]; titles: TitleSpec[];
  v2?: boolean;   // new look (style-base/ref-DgO9aG5sXDA): 3-tier titles + white stage cards
  minimal?: boolean;   // minimalist cut: crossfades between shots, nothing on screen but subtitles (tools/minimal.py)
  labels?: {text: string; sub?: string; start: number; end: number}[];   // minimal: a calm top label («ЕМГЕ ДЕЙІН» / «ЕМНЕН КЕЙІН»)
  chats?: ChatSpec[];
  notes?: NoteSpec[];   // message card over the speaker (avatar + grey card), subtitles hidden meanwhile   // messenger-style chat screen (patient's message in posts)
  exercises?: ExerciseSpec[];
  lists?: ListSpec[];
  icons?: IconsSpec[];
  kaspi?: KaspiSpec[];
  bubbles?: BubblesSpec[];
  points?: PointGroup[];
  adv?: AdvSpec[];
  slams?: SlamSpec[];
  bodymaps?: BodyMapSpec[];
  xsections?: XSectionSpec[];
  spines?: SpineSpec[];
  hook?: {text: string; sub?: string; end?: number};   // big first-second hook (slam) to stop the scroll
  stages?: StageSpec[];
  faces?: FaceSpec[];
  stats?: {start: number; end: number; from: number; to: number; caption: string}[];
  music: {src: string; volume: number; duckTo?: number; duck?: [number, number][]};
  sfx?: {src: string; at: number; volume: number}[];
  endCard: {at: number; brand: string; tagline: string; line: string; wish: string; logo?: boolean; kaspi?: boolean};
};

const Clip: React.FC<{s: Seg; v2?: boolean}> = ({s, v2}) => {
  const f = useCurrentFrame();
  if (s.video.card) return <ReviewClip src={s.video.src} from={s.video.from} card={s.video.card} shake={s.video.shake} />;
  // 'bg:green' = no footage, branded animated background (used when there is no fresh B-roll left)
  if (s.video.src === 'bg:green' && v2) return <Paper under={s.video.under} />;
  if (s.video.src === 'bg:green') return <AbsoluteFill style={{background: `radial-gradient(circle at ${50 + 10 * Math.sin(f / 40)}% 40%, #22947A 0%, #156E5A 50%, #0B3F33 100%)`}} />;
  const {fps} = useVideoConfig();
  const [z0, z1] = s.video.zoom ?? [1, 1];
  const z = interpolate(f, [0, s.dur * fps], [z0, z1]);
  return (
    <AbsoluteFill style={{transform: `scale(${z})`, filter: s.video.blur ? `blur(${s.video.blur}px) brightness(0.8)` : undefined}}>
      <OffthreadVideo src={staticFile(s.video.src)} startFrom={Math.round(s.video.from * fps)} muted playbackRate={s.video.rate ?? 1}
        style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    </AbsoluteFill>
  );
};

/** One message per screen: a header title is hidden while a list / big word / card / animation panel is on screen. */
const busyWindows = (spec: EditSpec) => [
  ...(spec.lists ?? []), ...(spec.slams ?? []), ...(spec.adv ?? []), ...(spec.bodymaps ?? []), ...(spec.spines ?? []),
  ...(spec.stages ?? []), ...(spec.faces ?? []), ...(spec.xsections ?? []), ...(spec.kaspi ?? []), ...(spec.exercises ?? []),
  ...(spec.icons ?? []),
  ...(spec.hook ? [{start: 0, end: spec.hook.end ?? 1.6}] : []),
] as {start: number; end: number}[];
const QuietTitle: React.FC<{t: TitleSpec; spec: EditSpec}> = ({t, spec}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const now = f / fps;
  if (busyWindows(spec).some((w) => now >= w.start && now < w.end)) return null;
  return spec.v2 ? <TriTitle {...t} /> : <Title {...t} />;
};

/** v2: every other free title (no list/animation on screen) shows the footage as a card on the white stage, max 3.2 s. */
const cardWindows = (spec: EditSpec) => {
  const busy = busyWindows(spec);
  const free = spec.titles.filter((t) => !busy.some((w) => t.start < w.end && w.start < t.end));
  // no card over the white stage itself (a white card on white looks empty)
  const onPaper = (t: number) => spec.segs.some((g) => g.video.src === 'bg:green' && t >= g.at && t < g.at + g.dur);
  return free.filter((_, i) => i % 2 === 0).filter((t) => !onPaper(t.start + 0.3) && !onPaper(Math.min(t.end, t.start + 3.2) - 0.3))
    .map((t) => ({start: t.start, end: Math.min(t.end, t.start + 3.2)}));
};
const Footage: React.FC<{spec: EditSpec; children: React.ReactNode}> = ({spec, children}) => {
  const f = useCurrentFrame();
  if (!spec.v2) return <>{children}</>;
  const t = f / spec.fps;
  // a list over real footage: footage goes into a low card so the panel never covers a face (user 2026-11-30)
  const onPaper = (x: number) => spec.segs.some((g) => g.video.src === 'bg:green' && x >= g.at && x < g.at + g.dur);
  const lists = (spec.lists ?? []).filter((w) => !onPaper((w.start + w.end) / 2));
  const kl = cardAmount(t, spec.fps, lists);
  if (kl > 0) return <CardStage k={kl} low>{children}</CardStage>;
  return <CardStage k={cardAmount(t, spec.fps, cardWindows(spec))}>{children}</CardStage>;
};

/** v2: marks the overlay layer 'paper' while the footage under it is the white stage, so tagged text turns dark. */
const PaperMark: React.FC<{spec: EditSpec; children: React.ReactNode}> = ({spec, children}) => {
  const f = useCurrentFrame(); const t = f / spec.fps;
  const seg = spec.segs.find((s) => t >= s.at && t < s.at + s.dur);
  // full-screen white cards (AdvCard, Kaspi, cross-section) also need dark subtitles
  const fullWhite = [...(spec.adv ?? []), ...(spec.kaspi ?? []), ...(spec.xsections ?? [])].some((w) => t >= w.start && t < w.end);
  const paper = !!spec.v2 && (fullWhite || (seg?.video.src === 'bg:green' && cardAmount(t, spec.fps, cardWindows(spec)) === 0));
  return <AbsoluteFill className={paper ? 'paper' : undefined}>{children}</AbsoluteFill>;
};

/** minimal subtitles: the user's Montserrat Bold, soft shadow (the dark gradient under them does the rest). */
const MINIMAL_CSS = `.minimal [data-ink] { font-family: 'Montserrat User', Montserrat, sans-serif !important; font-weight: 700 !important; }
.minimal [data-ink] span { text-shadow: 0 2px 10px rgba(0,0,0,0.35) !important; }`;

/** minimal: each shot runs XF frames longer and the next one fades in over it = a soft crossfade. */
const XF = 9;
const FadeIn: React.FC<{children: React.ReactNode}> = ({children}) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{opacity: interpolate(f, [0, XF], [0, 1], {extrapolateRight: 'clamp'})}}>{children}</AbsoluteFill>;
};

const Flash: React.FC = () => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{background: '#E8FFF7', opacity: interpolate(f, [0, 5], [0.5, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}} />;
};

/** minimal: a calm label at the top (user 2026-12-07: «Емге дейін» / «Емнен кейін»), soft fade in/out. */
const TopLabel: React.FC<{text: string; sub?: string; len: number}> = ({text, sub, len}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 8, len - 8, len], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const y = interpolate(f, [0, 10], [-18, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'flex-start', paddingTop: 210, opacity: o}}>
      <div style={{transform: `translateY(${y}px)`, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14}}>
        <div style={{fontFamily: "'Montserrat User', Montserrat, sans-serif", fontWeight: 700, fontSize: 64, letterSpacing: 2, color: '#fff',
          background: 'rgba(0,0,0,0.42)', padding: '14px 38px', borderRadius: 18, textShadow: '0 2px 10px rgba(0,0,0,0.35)'}}>{text}</div>
        {sub ? <div style={{fontFamily: "'Montserrat User', Montserrat, sans-serif", fontWeight: 700, fontSize: 44, color: '#fff',
          background: 'rgba(0,0,0,0.32)', padding: '8px 26px', borderRadius: 14}}>{sub}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

export const Edit: React.FC<{spec: EditSpec}> = ({spec}) => {
  const {fps} = spec;
  const fr = (t: number) => Math.round(t * fps);
  return (
    <AbsoluteFill style={{background: '#000'}} className={[spec.v2 ? 'v2' : '', spec.minimal ? 'minimal' : ''].join(' ').trim() || undefined}>
      {spec.v2 ? <style>{PAPER_CSS}</style> : null}
      {spec.minimal ? <style>{MINIMAL_CSS}</style> : null}
      <Footage spec={spec}>
      {spec.segs.map((s, i) => (
        <Sequence key={i} from={fr(s.at)} durationInFrames={Math.max(1, fr(s.at + s.dur) - fr(s.at)) + (spec.minimal ? XF : 0)}>
          {spec.minimal && i > 0 && spec.segs[i - 1].video.src !== s.video.src && !s.hard ? <FadeIn><Clip s={s} v2={spec.v2} /></FadeIn> : <Clip s={s} v2={spec.v2} />}
          {s.flash ? <Flash /> : null}
        </Sequence>
      ))}
      </Footage>
      {spec.segs.map((s, i) => s.voice ? (
        <Sequence key={'v' + i} from={fr(s.at)} durationInFrames={Math.max(1, fr(s.at + s.dur) - fr(s.at))}>
          <Audio src={staticFile(s.voice.src)} startFrom={fr(s.voice.from)} />
        </Sequence>
      ) : null)}
      <Sequence durationInFrames={fr(spec.endCard.at)}>
      <PaperMark spec={spec}>
        {(spec.stats ?? []).map((st, i) => <Stat key={i} {...st} />)}
        {spec.titles.map((t, i) => <QuietTitle key={i} t={t} spec={spec} />)}
        {spec.hook ? <SlamText start={0} end={spec.hook.end ?? 1.6} text={spec.hook.text} sub={spec.hook.sub} /> : null}
        {(spec.exercises ?? []).map((x, i) => <Exercise key={i} {...x} />)}
        {(spec.lists ?? []).map((x, i) => <ListCard key={i} {...x} />)}
        {(spec.icons ?? []).map((x, i) => <ActivityIcons key={i} {...x} />)}
        {(spec.bubbles ?? []).map((x, i) => <Bubbles key={i} {...x} />)}
        {(spec.points ?? []).map((x, i) => <PointWords key={i} {...x} />)}
        {(spec.adv ?? []).map((x, i) => <AdvCard key={i} {...x} />)}
        {(spec.slams ?? []).map((x, i) => <SlamText key={i} {...x} />)}
        {(spec.bodymaps ?? []).map((x, i) => <BodyMap key={i} {...x} />)}
        {(spec.xsections ?? []).map((x, i) => <CrossSection key={i} {...x} />)}
        {(spec.spines ?? []).map((x, i) => <SpineDisc key={i} {...x} />)}
        {(spec.stages ?? []).map((x, i) => <StageAnim key={i} {...x} />)}
        {(spec.faces ?? []).map((x, i) => <FaceNerve key={i} {...x} />)}
        {(spec.kaspi ?? []).map((x, i) => <KaspiBanner key={i} {...x} />)}
        {spec.minimal ? <AbsoluteFill style={{background: 'linear-gradient(to top, rgba(0,0,0,0.78) 0%, rgba(0,0,0,0.5) 22%, rgba(0,0,0,0.18) 38%, rgba(0,0,0,0) 52%)'}} /> : null}
        <Subtitles phrases={spec.phrases} />
        {(spec.chats ?? []).map((c, i) => (
          <Sequence key={`chat${i}`} from={fr(c.start)} durationInFrames={Math.max(1, fr(c.end) - fr(c.start))}><Chat {...c} /></Sequence>
        ))}
        {(spec.notes ?? []).map((n, i) => (
          <Sequence key={`note${i}`} from={fr(n.start)} durationInFrames={Math.max(1, fr(n.end) - fr(n.start))}><NoteCard {...n} /></Sequence>
        ))}
        {(spec.labels ?? []).map((l, i) => (
          <Sequence key={`lab${i}`} from={fr(l.start)} durationInFrames={Math.max(1, fr(l.end) - fr(l.start))}>
            <TopLabel text={l.text} sub={l.sub} len={Math.max(1, fr(l.end) - fr(l.start))} />
          </Sequence>
        ))}
      </PaperMark>
      </Sequence>
      <Sequence from={fr(spec.endCard.at)}>
        {spec.endCard.logo ? <BrandEnd line={spec.endCard.line} wish={spec.endCard.wish} kaspi={spec.endCard.kaspi} /> : <EndCard {...spec.endCard} />}
      </Sequence>
      <Audio src={staticFile(spec.music.src)} volume={(f) => {
        // duck under the voice (0.15 s ramps), fade out at the end
        const t = f / fps; const ramp = 0.15; const c = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
        let d = 0;
        for (const [a0, b0] of spec.music.duck ?? []) d = Math.max(d, Math.min(interpolate(t, [a0 - ramp, a0], [0, 1], c), interpolate(t, [b0, b0 + ramp], [1, 0], c)));
        return spec.music.volume * (1 - d * (1 - (spec.music.duckTo ?? 1))) * interpolate(f, [fr(spec.duration) - fps * 1.2, fr(spec.duration)], [1, 0], c);
      }} />
      {(spec.sfx ?? []).map((x, i) => (
        <Sequence key={i} from={fr(x.at)}><Audio src={staticFile(x.src)} volume={x.volume} /></Sequence>
      ))}
    </AbsoluteFill>
  );
};
