import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoAnim} from '../style/LogoAnim';
import {FONTS, ensureFonts} from '../style/fonts';
ensureFonts();

/** ~20 s silent B-roll reel: logo intro on green over a blurred shot -> B-roll with soft crossfades and a small logo
 *  that builds in at the top -> green logo outro with phone + wish. Calm generated music. Clips: public/<dir>/B*.mp4. */
const GREEN = '#1A6C56';
export type ReelProps = {dir: string; clips: {src: string; from?: number}[]; phone: string; wish: string; intro?: number; outro?: number; shot?: number; xf?: number};

const Fade: React.FC<{len: number; xf: number; children: React.ReactNode}> = ({len, xf, children}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, xf, len - xf, len], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};

const Clip: React.FC<{src: string; from?: number; blur?: number}> = ({src, from = 0, blur = 0}) => {
  const {fps} = useVideoConfig(); const f = useCurrentFrame();
  return <AbsoluteFill style={{transform: `scale(${1.04 + f / 900})`}}>
    <OffthreadVideo src={staticFile(src)} startFrom={Math.round(from * fps)} muted
      style={{width: '100%', height: '100%', objectFit: 'cover', filter: blur ? `blur(${blur}px)` : undefined}} />
  </AbsoluteFill>;
};

export const reelLen = (p: ReelProps, fps = 30) => {
  const xf = p.xf ?? 0.45; return Math.round(((p.intro ?? 2.6) + p.clips.length * ((p.shot ?? 3.0) - xf) + xf + (p.outro ?? 3.0) - xf) * fps);
};

export const Massage20: React.FC<ReelProps> = (p) => {
  const {fps, durationInFrames: D} = useVideoConfig(); const f = useCurrentFrame();
  const fr = (t: number) => Math.round(t * fps);
  const xf = p.xf ?? 0.45, intro = p.intro ?? 2.6, shot = p.shot ?? 3.0, outro = p.outro ?? 3.0;
  const starts = p.clips.map((_, i) => intro - xf + i * (shot - xf));
  const outAt = starts[starts.length - 1] + shot - xf;
  const bugIn = fr(intro - xf), bugOut = fr(outAt);
  return (
    <AbsoluteFill style={{background: GREEN}}>
      {/* intro: blurred first shot + green veil + big logo build */}
      <Sequence durationInFrames={fr(intro)}>
        <Fade len={fr(intro)} xf={1}><Clip src={`${p.dir}/${p.clips[0].src}.mp4`} from={p.clips[0].from} blur={18} />
          <AbsoluteFill style={{background: GREEN, opacity: 0.72}} />
          <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}><LogoAnim width={860} startFrame={4} /></AbsoluteFill>
        </Fade>
      </Sequence>
      {p.clips.map((c, i) => (
        <Sequence key={i} from={fr(starts[i])} durationInFrames={fr(shot)}>
          <Fade len={fr(shot)} xf={fr(xf)}><Clip src={`${p.dir}/${c.src}.mp4`} from={c.from} /></Fade>
        </Sequence>
      ))}
      {/* small logo that builds in at the top over the B-roll */}
      <Sequence from={bugIn} durationInFrames={bugOut - bugIn + fr(xf)}>
        <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0.45), rgba(0,0,0,0) 22%)',
          opacity: interpolate(f, [bugIn, bugIn + 10, bugOut, bugOut + fr(xf)], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
          <div style={{position: 'absolute', top: 150, width: '100%', display: 'flex', justifyContent: 'center'}}>
            <LogoAnim width={420} startFrame={6} tagline={false} />
          </div>
        </AbsoluteFill>
      </Sequence>
      {/* outro */}
      <Sequence from={fr(outAt)}>
        <Fade len={D - fr(outAt) + 30} xf={fr(xf)}>
          <AbsoluteFill style={{background: GREEN, justifyContent: 'center', alignItems: 'center', flexDirection: 'column'}}>
            <LogoAnim width={820} startFrame={4} />
            <div style={{marginTop: 70, fontFamily: FONTS.montserrat, fontWeight: 800, fontSize: 64, color: '#fff',
              opacity: interpolate(f, [fr(outAt) + 22, fr(outAt) + 34], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{p.phone}</div>
            <div style={{marginTop: 26, fontFamily: FONTS.cormorant, fontStyle: 'italic', fontWeight: 700, fontSize: 70, color: '#A8E6D3',
              opacity: interpolate(f, [fr(outAt) + 30, fr(outAt) + 44], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{p.wish}</div>
          </AbsoluteFill>
        </Fade>
      </Sequence>
      <Audio src={staticFile(`${p.dir}/music.wav`)}
        volume={(x) => interpolate(x, [0, 15, D - 45, D], [0, 0.9, 0.9, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
    </AbsoluteFill>
  );
};
