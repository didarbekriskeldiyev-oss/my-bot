import {Composition} from 'remotion';
import {Test} from './Test';
import {AsylDemo, TitlesDemo} from './demo/AsylDemo';
import {Edit, EditSpec} from './edit/Edit';
import p01 from './edit/p01.json';
import p02 from './edit/p02.json';
import p03 from './edit/p03.json';
import p04 from './edit/p04.json';
import p05 from './edit/p05.json';
import p06 from './edit/p06.json';
import p07 from './edit/p07.json';
import p08 from './edit/p08.json';
import p09 from './edit/p09.json';
import p10 from './edit/p10.json';
import p11 from './edit/p11.json';
import p12 from './edit/p12.json';
import p13 from './edit/p13.json';
import p14 from './edit/p14.json';
import p15 from './edit/p15.json';
import p16 from './edit/p16.json';
import p18 from './edit/p18.json';
import p19 from './edit/p19.json';
import p20 from './edit/p20.json';
import p21 from './edit/p21.json';
import p22 from './edit/p22.json';
import p23 from './edit/p23.json';
import p24 from './edit/p24.json';
import p25 from './edit/p25.json';
import p26 from './edit/p26.json';
import p27 from './edit/p27.json';
import p19m from './edit/p19m.json';
import {Promo, PromoSpec} from './promo/Promo';
import {Massage20, reelLen, ReelProps} from './promo/Massage20';
import {Center, CenterSpec} from './center/Center';
import centerDemo from './center/demo.json';

/** total length with a short (2 s) end card — people swipe away from long outros */
const endLen = (s: EditSpec) => Math.min(s.duration, s.endCard.at + 2.0);
const spec01 = p01 as unknown as EditSpec;
const spec02 = p02 as unknown as EditSpec;
const spec03 = p03 as unknown as PromoSpec;
const spec04 = p04 as unknown as EditSpec;
const spec05 = p05 as unknown as EditSpec;
const spec06 = p06 as unknown as EditSpec;
const spec07 = p07 as unknown as EditSpec;
const spec08 = p08 as unknown as EditSpec;
const spec09 = p09 as unknown as EditSpec;
const spec10 = p10 as unknown as EditSpec;
const spec11 = p11 as unknown as EditSpec;
const spec12 = p12 as unknown as EditSpec;
const spec13 = p13 as unknown as EditSpec;
const spec14 = p14 as unknown as EditSpec;
const spec15 = p15 as unknown as EditSpec;
const spec16 = p16 as unknown as EditSpec;
const spec18 = p18 as unknown as EditSpec;
const spec19 = p19 as unknown as EditSpec;
const spec20 = p20 as unknown as EditSpec;
const spec21 = p21 as unknown as EditSpec;
const spec22 = p22 as unknown as EditSpec;
const spec23 = p23 as unknown as EditSpec;
const spec24 = p24 as unknown as EditSpec;
const spec25 = p25 as unknown as EditSpec;
const spec26 = p26 as unknown as EditSpec;
const spec27 = p27 as unknown as EditSpec;
const spec19m = p19m as unknown as EditSpec;   // minimalist version of p19

const m20: ReelProps = {dir: 'm20', shot: 2.9, phone: '+7 (700) 616-30-00', wish: 'Деніңіз сау болсын!',
  clips: [{src: 'B8098', from: 1.5}, {src: 'B8100', from: 2}, {src: 'B8140', from: 1}, {src: 'B8142', from: 1}, {src: 'B8207', from: 2}, {src: 'B8199', from: 0.4}]};

const n20: ReelProps = {dir: 'n20', shot: 2.5, phone: '+7 (700) 616-30-00', wish: 'Деніңіз сау болсын!',
  clips: ['0c4ceb39', 'c346fd7f', '5e0a50e5', '49dca5f3', '422fa17d', '00f7d6c1', '50647ec9'].map((c, i) => ({src: 'C' + c, from: i === 0 ? 1 : 0.2}))};

export const Root = () => (
  <>
    <Composition id="N20" component={Massage20 as unknown as React.FC<Record<string, unknown>>} defaultProps={n20}
      durationInFrames={reelLen(n20)} fps={30} width={1080} height={1920} />
    <Composition id="M20" component={Massage20 as unknown as React.FC<Record<string, unknown>>} defaultProps={m20}
      durationInFrames={reelLen(m20)} fps={30} width={1080} height={1920} />
    <Composition id="Test" component={Test} durationInFrames={60} fps={30} width={1080} height={1920} />
    <Composition id="AsylDemo" component={AsylDemo} durationInFrames={486} fps={30} width={1080} height={1920} />
    <Composition id="TitlesDemo" component={TitlesDemo} durationInFrames={180} fps={30} width={1080} height={1920} />
    <Composition id="P01" component={Edit} defaultProps={{spec: spec01}}
      durationInFrames={Math.round(endLen(spec01) * spec01.fps)} fps={spec01.fps} width={1080} height={1920} />
    <Composition id="P02" component={Edit} defaultProps={{spec: spec02}}
      durationInFrames={Math.round(endLen(spec02) * spec02.fps)} fps={spec02.fps} width={1080} height={1920} />
    <Composition id="P03" component={Promo} defaultProps={{spec: spec03}}
      durationInFrames={Math.round(spec03.duration * spec03.fps)} fps={spec03.fps} width={1080} height={1920} />
    <Composition id="P04" component={Edit} defaultProps={{spec: spec04}}
      durationInFrames={Math.round(endLen(spec04) * spec04.fps)} fps={spec04.fps} width={1080} height={1920} />
    <Composition id="P05" component={Edit} defaultProps={{spec: spec05}}
      durationInFrames={Math.round(endLen(spec05) * spec05.fps)} fps={spec05.fps} width={1080} height={1920} />
    <Composition id="P06" component={Edit} defaultProps={{spec: spec06}}
      durationInFrames={Math.round(endLen(spec06) * spec06.fps)} fps={spec06.fps} width={1080} height={1920} />
    <Composition id="P07" component={Edit} defaultProps={{spec: spec07}}
      durationInFrames={Math.round(endLen(spec07) * spec07.fps)} fps={spec07.fps} width={1080} height={1920} />
    <Composition id="P08" component={Edit} defaultProps={{spec: spec08}}
      durationInFrames={Math.round(endLen(spec08) * spec08.fps)} fps={spec08.fps} width={1080} height={1920} />
    <Composition id="P09" component={Edit} defaultProps={{spec: spec09}}
      durationInFrames={Math.round(endLen(spec09) * spec09.fps)} fps={spec09.fps} width={1080} height={1920} />
    <Composition id="P10" component={Edit} defaultProps={{spec: spec10}}
      durationInFrames={Math.round(endLen(spec10) * spec10.fps)} fps={spec10.fps} width={1080} height={1920} />
    <Composition id="P11" component={Edit} defaultProps={{spec: spec11}}
      durationInFrames={Math.round(endLen(spec11) * spec11.fps)} fps={spec11.fps} width={1080} height={1920} />
    <Composition id="P12" component={Edit} defaultProps={{spec: spec12}}
      durationInFrames={Math.round(endLen(spec12) * spec12.fps)} fps={spec12.fps} width={1080} height={1920} />
    <Composition id="P13" component={Edit} defaultProps={{spec: spec13}}
      durationInFrames={Math.round(endLen(spec13) * spec13.fps)} fps={spec13.fps} width={1080} height={1920} />
    <Composition id="P14" component={Edit} defaultProps={{spec: spec14}}
      durationInFrames={Math.round(endLen(spec14) * spec14.fps)} fps={spec14.fps} width={1080} height={1920} />
    <Composition id="P15" component={Edit} defaultProps={{spec: spec15}}
      durationInFrames={Math.round(endLen(spec15) * spec15.fps)} fps={spec15.fps} width={1080} height={1920} />
    <Composition id="P16" component={Edit} defaultProps={{spec: spec16}}
      durationInFrames={Math.round(endLen(spec16) * spec16.fps)} fps={spec16.fps} width={1080} height={1920} />
    <Composition id="Center" component={Center} defaultProps={{spec: centerDemo as unknown as CenterSpec}}
      calculateMetadata={({props}) => ({durationInFrames: Math.round(props.spec.duration * props.spec.fps), fps: props.spec.fps})}
      durationInFrames={300} fps={30} width={1080} height={1920} />
    <Composition id="P18" component={Edit} defaultProps={{spec: spec18}}
      durationInFrames={Math.round(endLen(spec18) * spec18.fps)} fps={spec18.fps} width={1080} height={1920} />
    <Composition id="P19" component={Edit} defaultProps={{spec: spec19}}
      durationInFrames={Math.round(endLen(spec19) * spec19.fps)} fps={spec19.fps} width={1080} height={1920} />
    <Composition id="P20" component={Edit} defaultProps={{spec: spec20}}
      durationInFrames={Math.round(endLen(spec20) * spec20.fps)} fps={spec20.fps} width={1080} height={1920} />
    <Composition id="P21" component={Edit} defaultProps={{spec: spec21}}
      durationInFrames={Math.round(endLen(spec21) * spec21.fps)} fps={spec21.fps} width={1080} height={1920} />
    <Composition id="P22" component={Edit} defaultProps={{spec: spec22}}
      durationInFrames={Math.round(endLen(spec22) * spec22.fps)} fps={spec22.fps} width={1080} height={1920} />
    <Composition id="P23" component={Edit} defaultProps={{spec: spec23}}
      durationInFrames={Math.round(endLen(spec23) * spec23.fps)} fps={spec23.fps} width={1080} height={1920} />
    <Composition id="P24" component={Edit} defaultProps={{spec: spec24}}
      durationInFrames={Math.round(endLen(spec24) * spec24.fps)} fps={spec24.fps} width={1080} height={1920} />
    <Composition id="P25" component={Edit} defaultProps={{spec: spec25}}
      durationInFrames={Math.round(endLen(spec25) * spec25.fps)} fps={spec25.fps} width={1080} height={1920} />
    <Composition id="P26" component={Edit} defaultProps={{spec: spec26}}
      durationInFrames={Math.round(endLen(spec26) * spec26.fps)} fps={spec26.fps} width={1080} height={1920} />
    <Composition id="P27" component={Edit} defaultProps={{spec: spec27}}
      durationInFrames={Math.round(endLen(spec27) * spec27.fps)} fps={spec27.fps} width={1080} height={1920} />
    <Composition id="P19M" component={Edit} defaultProps={{spec: spec19m}}
      durationInFrames={Math.round(endLen(spec19m) * spec19m.fps)} fps={spec19m.fps} width={1080} height={1920} />
  </>
);
