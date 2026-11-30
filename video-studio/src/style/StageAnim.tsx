import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {T} from './tokens';

/** Treatment-stage scenes for when there is no fresh B-roll (drawn on a glass panel, side view of the knee).
 *  kind 'needle': needles go into the knee one by one, then electric current runs from the device.
 *  kind 'physio': a pad on the knee sends warm waves into the joint.
 *  kind 'points': special points on the knee light up one after another (stage «нүктелерден қан алу», shown gently).
 *  kind 'meds':   herbal jar with growing leaves + capsules (additional treatment, herbal remedies); herbsAt = leaves grow.
 *  Times are absolute seconds. */
export type StageKind = 'needle' | 'physio' | 'points' | 'meds' | 'leg' | 'backneedle' | 'massage';
export type StageSpec = {start: number; end: number; kind: StageKind; bold: string; italic: string; herbsAt?: number};

const SKIN = '#EBCDB4', SKIN2 = '#D9B396';
/** Lower back seen from behind (waist + hips) with the spine line. */
const Back: React.FC = () => (
  <g>
    <path d="M110 40 Q200 20 290 40 L300 230 Q305 300 340 360 L350 480 L50 480 L60 360 Q95 300 100 230 Z" fill="#EBCDB4" stroke="#D9B396" strokeWidth="3" />
    <path d="M200 40 L200 420" stroke="#CDB09A" strokeWidth="3" strokeDasharray="3 12" strokeLinecap="round" />
    {[0, 1, 2, 3, 4].map((i) => <ellipse key={i} cx="200" cy={250 + i * 34} rx="16" ry="9" fill="#E3C3AA" stroke="#CDB09A" strokeWidth="2" />)}
  </g>
);
const Knee: React.FC = () => (
  <g>
    <path d="M120 -20 L205 245" stroke={SKIN2} strokeWidth="128" strokeLinecap="round" />
    <path d="M205 245 L185 520" stroke={SKIN2} strokeWidth="104" strokeLinecap="round" />
    <path d="M120 -20 L205 245" stroke={SKIN} strokeWidth="116" strokeLinecap="round" />
    <path d="M205 245 L185 520" stroke={SKIN} strokeWidth="92" strokeLinecap="round" />
    <ellipse cx="252" cy="240" rx="26" ry="36" fill="#F3DCC8" stroke={SKIN2} strokeWidth="3" />
  </g>
);

export const StageAnim: React.FC<StageSpec> = ({start, end, kind, bold, italic, herbsAt}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < start || t >= end) return null;
  const sp = (at: number, d = 12, st = 180) => spring({frame: Math.round((t - at) * fps), fps, config: {damping: d, stiffness: st}});
  const a = sp(start, 14);
  const out = interpolate(t, [end - 0.25, end], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const hs = Math.min(92, 980 / (0.7 * (bold.length + italic.length + 1)));
  const d = t - start;
  let scene: React.ReactNode = null;

  if (kind === 'needle') {
    const pts = [[238, 196], [252, 244], [236, 294], [196, 184]];
    const on = d > 0.4 + pts.length * 0.35;                // all needles in -> current on
    const dash = -(t * 260) % 100;
    scene = (
      <g>
        <Knee />
        <rect x="300" y="30" width="80" height="56" rx="10" fill="#0B3F33" stroke={T.mint} strokeWidth="3" />
        <circle cx="322" cy="58" r="8" fill={on ? '#FFE066' : '#355'} /><rect x="338" y="50" width="30" height="6" rx="3" fill={T.mint} />
        {pts.map(([x, y], i) => {
          const p = sp(start + 0.4 + i * 0.35, 11, 220);
          const top = [x + 28, y - 52];
          return (
            <g key={i} opacity={p} transform={`translate(0 ${(1 - p) * -70})`}>
              {on ? <path d={`M340 86 Q${(340 + top[0]) / 2 + 30} ${(86 + top[1]) / 2} ${top[0]} ${top[1]}`} stroke="#FFE066" strokeWidth="3" fill="none"
                strokeDasharray="14 10" strokeDashoffset={dash} /> : null}
              <line x1={x} y1={y} x2={top[0]} y2={top[1]} stroke="#C9D2D6" strokeWidth="3.5" strokeLinecap="round" />
              <rect x={top[0] - 4} y={top[1] - 14} width="8" height="16" rx="3" fill={T.mint} transform={`rotate(28 ${top[0]} ${top[1]})`} />
              {on ? <circle cx={x} cy={y} r={8 + 5 * Math.abs(Math.sin(t * 9 + i))} fill="#FFE066" opacity="0.45" /> : null}
            </g>
          );
        })}
      </g>
    );
  } else if (kind === 'leg') {
    // pain travels from the lower back down the leg (shown on the side view of the leg)
    const run = interpolate(d, [0.3, 2.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    const path = 'M150 -10 Q190 110 214 236 Q205 360 188 500';
    return (
      <AbsoluteFill style={{opacity: out}}>
        <div data-panel style={{position: 'absolute', left: 140, top: 440, width: 800, height: 960, borderRadius: 60, overflow: 'hidden',
          background: 'radial-gradient(circle at 50% 40%, rgba(31,138,112,0.55), rgba(6,40,33,0.88))', border: `4px solid ${T.mint}`,
          transform: `scale(${interpolate(a, [0, 1], [0.85, 1])})`, opacity: a, boxShadow: '0 20px 60px rgba(0,0,0,0.45)'}}>
          <svg viewBox="0 0 400 480" width="800" height="960">
            <Knee />
            <path d={path} stroke="#FF4A3D" strokeWidth="16" fill="none" strokeLinecap="round" pathLength={1}
              strokeDasharray={`${run} 1`} opacity={0.35 + 0.25 * Math.sin(t * 7)} />
            <path d={path} stroke="#FFB4A8" strokeWidth="5" fill="none" strokeLinecap="round" pathLength={1}
              strokeDasharray="0.06 0.14" strokeDashoffset={-t * 0.5} opacity={run} />
            <circle cx="150" cy="10" r={26 + 6 * Math.sin(t * 7)} fill="#FF4A3D" opacity="0.35" />
          </svg>
        </div>
      </AbsoluteFill>
    );
  } else if (kind === 'backneedle') {
    const pts = [[160, 262], [240, 262], [156, 314], [244, 314], [168, 362], [232, 362]];
    scene = (
      <g>
        <Back />
        <ellipse cx="200" cy="310" rx="110" ry="90" fill="#FF4A3D" opacity={0.3 * (1 - sp(start + 2.6, 20, 60)) * (0.7 + 0.3 * Math.sin(t * 6))} />
        {pts.map(([x, y], i) => {
          const p = sp(start + 0.3 + i * 0.3, 11, 220);
          return (
            <g key={i} opacity={p} transform={`translate(0 ${(1 - p) * -60})`}>
              <line x1={x} y1={y} x2={x} y2={y - 46} stroke="#C9D2D6" strokeWidth="3.5" strokeLinecap="round" />
              <rect x={x - 4} y={y - 60} width="8" height="16" rx="3" fill={T.mint} />
              <circle cx={x} cy={y} r={6 + 4 * Math.abs(Math.sin(t * 5 + i))} fill={T.mint} opacity="0.5" />
            </g>
          );
        })}
      </g>
    );
  } else if (kind === 'massage') {
    // two hands knead around the knee in slow circles, the area warms up (mint glow)
    const p = sp(start + 0.2, 12);
    const hand = (cx: number, cy: number, ph: number) => {
      const x = cx + 22 * Math.cos(t * 3 + ph), y = cy + 14 * Math.sin(t * 3 + ph);
      return (
        <g transform={`translate(${x} ${y}) rotate(${-20 + 10 * Math.sin(t * 3 + ph)})`} opacity={p}>
          <rect x="-34" y="-22" width="68" height="44" rx="22" fill="#F3D2BA" stroke="#C89A7A" strokeWidth="3" />
          {[0, 1, 2, 3].map((i) => <rect key={i} x={20 + (i === 3 ? -6 : 0)} y={-20 + i * 11} width="26" height="10" rx="5" fill="#F3D2BA" stroke="#C89A7A" strokeWidth="2" />)}
        </g>
      );
    };
    scene = (
      <g>
        <Knee />
        <ellipse cx="240" cy="245" rx="85" ry="110" fill={T.mint} opacity={0.18 * p * (0.7 + 0.3 * Math.sin(t * 4))} />
        {hand(275, 200, 0)}
        {hand(262, 298, Math.PI)}
      </g>
    );
  } else if (kind === 'physio') {
    const p = sp(start + 0.3, 12);
    scene = (
      <g>
        <Knee />
        {[0, 1, 2, 3].map((i) => {
          const k = ((d * 0.8 + i / 4) % 1);
          return <circle key={i} cx="240" cy="242" r={30 + 150 * k} fill="none" stroke={T.mint} strokeWidth={6 * (1 - k)} opacity={p * (1 - k)} />;
        })}
        <ellipse cx="225" cy="245" rx="70" ry="90" fill="#FFB070" opacity={0.25 * p * (0.7 + 0.3 * Math.sin(t * 5))} />
        <g opacity={p} transform={`translate(${(1 - p) * 120} 0)`}>
          <rect x="268" y="205" width="34" height="80" rx="10" fill="#0B3F33" stroke={T.mint} strokeWidth="3" />
          <path d="M302 245 Q340 245 350 200 L360 120" stroke="#9FB" strokeWidth="4" fill="none" />
          <rect x="330" y="80" width="56" height="44" rx="8" fill="#0B3F33" stroke={T.mint} strokeWidth="3" />
          <path d={`M336 104 ${[...Array(8)].map((_, j) => `L${340 + j * 6} ${104 + (j % 2 ? -1 : 1) * 10 * Math.abs(Math.sin(t * 6 + j))}`).join(' ')}`} stroke="#FFE066" strokeWidth="2.5" fill="none" />
        </g>
      </g>
    );
  } else if (kind === 'points') {
    // gentle bloodletting scheme: points light up -> a lancet taps three of them -> vacuum cups go on, a little red rises inside
    const pts = [[232, 192], [252, 250], [230, 302], [198, 172], [194, 322]];
    const tapAt = (i: number) => start + 2.6 + i * 0.6;
    const cups = [[232, 192], [230, 302]];
    const cupAt = (i: number) => start + 4.6 + i * 0.5;
    const tapping = [0, 2, 1].find((i) => t >= tapAt(i) - 0.25 && t < tapAt(i) + 0.3);
    scene = (
      <g>
        <Knee />
        {pts.map(([x, y], i) => {
          const p = sp(start + 0.35 + i * 0.4, 9, 220);
          const glow = 0.6 + 0.4 * Math.sin(t * 6 + i);
          const tapped = i < 3 && t >= tapAt(i);
          return (
            <g key={i} opacity={p}>
              <circle cx={x} cy={y} r={20 * glow} fill={tapped ? '#E0564A' : T.mint} opacity="0.3" />
              <circle cx={x} cy={y} r={7 * p} fill={tapped ? '#C0392B' : T.mint} stroke="#fff" strokeWidth="2" />
            </g>
          );
        })}
        {tapping !== undefined ? (() => {
          const [x, y] = pts[tapping];
          const k = interpolate(t, [tapAt(tapping) - 0.25, tapAt(tapping), tapAt(tapping) + 0.3], [40, 0, 40], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return (
            <g transform={`translate(${x + 6 + k} ${y - 6 - k}) rotate(45)`}>
              <rect x="-6" y="-70" width="12" height="52" rx="5" fill="#E8F6FF" stroke="#9FB" strokeWidth="2" />
              <path d="M-3 -18 L0 0 L3 -18 Z" fill="#C9D2D6" />
            </g>
          );
        })() : null}
        {cups.map(([x, y], i) => {
          const c = sp(cupAt(i), 12);
          const fill = interpolate(t, [cupAt(i) + 0.4, cupAt(i) + 2.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return (
            <g key={i} opacity={c} transform={`translate(${x - 8} ${y}) translate(${(1 - c) * 70} 0)`}>
              <path d="M0 -30 L44 -36 Q58 -36 58 -22 L58 22 Q58 36 44 36 L0 30 Z" fill="rgba(200,235,255,0.28)" stroke="#E8F6FF" strokeWidth="3" />
              <path d={`M4 ${30 - 8 * fill} L${4 + 14 * fill} ${30 - 10 * fill} L${4 + 14 * fill} 30 Z`} fill="#B0342A" opacity={0.85} />
              <ellipse cx="6" cy="0" rx="5" ry="22" fill="#E0564A" opacity={0.25 * fill} />
            </g>
          );
        })}
      </g>
    );
  } else {
    const leaves = herbsAt !== undefined ? sp(herbsAt, 12, 120) : 0;
    const caps = [[110, 360, -30], [300, 380, 25], [80, 250, 15], [330, 270, -20]];
    scene = (
      <g>
        {/* jar */}
        <rect x="140" y="200" width="120" height="170" rx="22" fill="rgba(255,255,255,0.12)" stroke="#E8F6FF" strokeWidth="4" />
        <rect x="150" y="178" width="100" height="30" rx="8" fill="#8A5A2B" />
        <rect x="155" y="260" width="90" height="56" rx="8" fill={T.mint} />
        <text x="200" y="296" textAnchor="middle" fontFamily={T.sans} fontWeight={800} fontSize="22" fill={T.green}>Asyl Ine</text>
        {/* leaves grow out of the jar */}
        {[[-40, 0], [0, -14], [40, -4], [-20, -30], [22, -36]].map(([dx, dy], i) => {
          const g = leaves * (1 - i * 0.08);
          return (
            <g key={i} transform={`translate(${200 + dx} ${170 + dy}) rotate(${-50 + i * 25 + Math.sin(t * 2 + i) * 4}) scale(${Math.max(0, g)})`}>
              <path d="M0 0 Q20 -40 0 -80 Q-20 -40 0 0" fill={i % 2 ? '#5FBF7F' : '#3FA866'} />
              <path d="M0 -4 L0 -72" stroke="#2E7D4F" strokeWidth="2" />
            </g>
          );
        })}
        {caps.map(([x, y, r], i) => {
          const p = sp(start + 0.3 + i * 0.25, 9, 220);
          return (
            <g key={i} opacity={p} transform={`translate(${x} ${y + (1 - p) * 40}) rotate(${r + Math.sin(t * 2 + i) * 6})`}>
              <rect x="-30" y="-13" width="60" height="26" rx="13" fill="#F4F4F4" />
              <path d="M0 -13 L17 -13 A13 13 0 0 1 17 13 L0 13 Z" fill={i % 2 ? T.mint : '#F2C94C'} transform="translate(13 0)" />
            </g>
          );
        })}
      </g>
    );
  }

  return (
    <AbsoluteFill style={{opacity: out}}>
      <div style={{position: 'absolute', top: 230, width: '100%', textAlign: 'center', whiteSpace: 'nowrap', opacity: a,
        transform: `scale(${interpolate(a, [0, 1], [1.4, 1])})`, textShadow: '0 4px 20px rgba(0,0,0,0.55)'}}>
        <span data-ink style={{fontFamily: T.sans, fontWeight: 800, fontSize: hs, color: T.white}}>{bold}</span>
        <span data-accent style={{fontFamily: T.serif, fontStyle: 'italic', fontWeight: 700, fontSize: hs, color: T.mint, marginLeft: 22}}>{italic}</span>
      </div>
      <div data-panel style={{position: 'absolute', left: 140, top: 440, width: 800, height: 960, borderRadius: 60, overflow: 'hidden',
        background: 'radial-gradient(circle at 50% 40%, rgba(31,138,112,0.55), rgba(6,40,33,0.88))', border: `4px solid ${T.mint}`,
        transform: `scale(${interpolate(a, [0, 1], [0.85, 1])})`, opacity: a, boxShadow: '0 20px 60px rgba(0,0,0,0.45)'}}>
        <svg viewBox="0 0 400 480" width="800" height="960">{scene}</svg>
      </div>
    </AbsoluteFill>
  );
};
