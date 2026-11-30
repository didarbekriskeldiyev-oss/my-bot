import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {T} from './tokens';

/** Front view of a face with the facial nerve (yellow branches from the ear). The patient's right side (screen left)
 *  is affected: nerveAt — branches turn red and flicker; droopAt — that side of the face sags; smileAt — the smile only
 *  lifts one corner; eyeAt — the eyelid on that side cannot close (blinks only on the healthy side).
 *  labels: pill texts that pop in at given times. Absolute seconds. */
export type FaceSpec = {start: number; end: number; bold: string; italic: string; nerveAt?: number; droopAt?: number;
  smileAt?: number; eyeAt?: number; labels?: {text: string; at: number}[]};

const RED = '#FF4A3D', SKIN = '#EED3BE', SKIN2 = '#D9B396';

export const FaceNerve: React.FC<FaceSpec> = ({start, end, bold, italic, nerveAt, droopAt, smileAt, eyeAt, labels = []}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < start || t >= end) return null;
  const sp = (at: number | undefined, d = 12, st = 160) => at === undefined ? 0 : spring({frame: Math.round((t - at) * fps), fps, config: {damping: d, stiffness: st}});
  const a = sp(start, 14);
  const out = interpolate(t, [end - 0.25, end], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const nerve = sp(nerveAt), droop = sp(droopAt, 16, 90), smile = sp(smileAt, 12), eye = sp(eyeAt);
  const flick = 0.6 + 0.4 * Math.abs(Math.sin(t * 9));
  const blink = Math.abs(Math.sin(t * 2.2)) > 0.97 ? 1 : 0;          // occasional blink
  const smileK = smileAt !== undefined ? 0.5 + 0.5 * Math.sin((t - smileAt) * 2.5) : 0;   // tries to smile again and again
  const hs = Math.min(92, 980 / (0.7 * (bold.length + italic.length + 1)));
  const d = 14 * droop;                                                  // sag of the affected (screen-left) side
  // mouth: healthy corner (screen right) lifts with the smile, affected corner sags
  const mouth = `M130 ${312 + d} Q200 ${330 + 18 * smileK * smile} 270 ${300 - 16 * smileK * smile}`;
  const branches = [
    'M78 170 Q110 120 150 112', 'M78 182 Q115 170 148 168', 'M80 196 Q120 220 150 240',
    'M82 206 Q118 270 140 300', 'M84 214 Q110 320 150 352',
  ];
  const lbl = labels.filter((l) => t >= l.at);
  return (
    <AbsoluteFill style={{opacity: out}}>
      <div style={{position: 'absolute', top: 230, width: '100%', textAlign: 'center', whiteSpace: 'nowrap', opacity: a,
        transform: `scale(${interpolate(a, [0, 1], [1.4, 1])})`, textShadow: '0 4px 20px rgba(0,0,0,0.55)'}}>
        <span data-ink style={{fontFamily: T.sans, fontWeight: 800, fontSize: hs, color: T.white}}>{bold}</span>
        <span data-accent style={{fontFamily: T.serif, fontStyle: 'italic', fontWeight: 700, fontSize: hs, color: T.mint, marginLeft: 22}}>{italic}</span>
      </div>
      <div data-panel style={{position: 'absolute', left: 140, top: 400, width: 800, height: 900, borderRadius: 60, overflow: 'hidden',
        background: 'radial-gradient(circle at 50% 40%, rgba(31,138,112,0.55), rgba(6,40,33,0.88))', border: `4px solid ${T.mint}`,
        transform: `scale(${interpolate(a, [0, 1], [0.85, 1])})`, opacity: a, boxShadow: '0 20px 60px rgba(0,0,0,0.45)'}}>
        <svg viewBox="0 0 400 450" width="800" height="900">
          {/* neck, face, ears, hair */}
          <rect x="160" y="380" width="80" height="80" fill={SKIN2} />
          <ellipse cx="66" cy="200" rx="18" ry="32" fill={SKIN2} />
          <ellipse cx="334" cy="200" rx="18" ry="32" fill={SKIN2} />
          <path d={`M200 40 Q320 40 325 200 Q322 330 200 ${410} Q78 ${330 + d} 75 200 Q80 40 200 40 Z`} fill={SKIN} stroke={SKIN2} strokeWidth="3" />
          <path d="M78 150 Q80 30 200 28 Q320 30 322 150 Q300 70 200 66 Q100 70 78 150 Z" fill="#3B2A22" />
          {/* brows */}
          <path d={`M110 ${148 + d * 0.6} Q140 ${136 + d * 0.6} 170 ${146 + d * 0.5}`} stroke="#3B2A22" strokeWidth="7" fill="none" strokeLinecap="round" />
          <path d="M230 146 Q260 136 290 148" stroke="#3B2A22" strokeWidth="7" fill="none" strokeLinecap="round" />
          {/* eyes: affected eye stays half open (white gap) when the healthy one blinks */}
          <ellipse cx="140" cy={182 + d * 0.5} rx="24" ry={eye > 0.5 ? 13 : 12 * (1 - blink)} fill="#fff" />
          <circle cx="140" cy={182 + d * 0.5} r={eye > 0.5 || !blink ? 7 : 0} fill="#3B2A22" />
          <ellipse cx="260" cy="182" rx="24" ry={12 * (1 - blink * Math.max(eye, blink))} fill="#fff" />
          <circle cx="260" cy="182" r={blink ? 0 : 7} fill="#3B2A22" />
          {/* nose, mouth */}
          <path d={`M200 190 L190 ${255 + d * 0.3} Q200 ${262 + d * 0.3} 212 255`} stroke={SKIN2} strokeWidth="4" fill="none" />
          <path d={mouth} stroke="#B5524A" strokeWidth="9" fill="none" strokeLinecap="round" />
          {/* facial nerve on the affected side */}
          {branches.map((b, i) => (
            <path key={i} d={b} stroke={nerve > 0.05 ? RED : '#F2C94C'} strokeWidth="5" fill="none" strokeLinecap="round"
              opacity={nerve > 0.05 ? 0.4 + 0.6 * flick * nerve : 0.85} strokeDasharray={nerve > 0.05 ? '10 6' : 'none'}
              strokeDashoffset={-t * 40} />
          ))}
          <circle cx="78" cy="190" r={10 + 6 * nerve * flick} fill={nerve > 0.05 ? RED : '#F2C94C'} opacity="0.9" />
          <ellipse cx="135" cy="250" rx="95" ry="140" fill={RED} opacity={0.12 * droop * flick} />
        </svg>
        <div style={{position: 'absolute', bottom: 40, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12}}>
          {lbl.slice(-2).map((l, i) => (
            <span key={l.text} style={{background: i === lbl.slice(-2).length - 1 ? RED : 'rgba(255,74,61,0.55)', color: T.white, borderRadius: 30,
              padding: '10px 30px', fontFamily: T.sans, fontWeight: 800, fontSize: 46, transform: `scale(${sp(l.at, 9)})`}}>{l.text}</span>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
