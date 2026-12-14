import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import type {TransitionPresentation} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {iris} from '@remotion/transitions/iris';
import {none} from '@remotion/transitions/none';
import {slide} from '@remotion/transitions/slide';
import {wipe} from '@remotion/transitions/wipe';
import {Atmosphere} from './components/Atmosphere';
import {CameraPlate} from './components/Camera';
import {BarsDiagram, DotsDiagram, RibbonDiagram} from './components/Diagrams';
import {Fonts} from './components/Fonts';
import {Subtitles} from './components/Subtitles';
import {Text} from './components/Typography';
import {filmDissolve, maskWipe, zoomThrough} from './transitions/cinematic';
import {fonts, palette} from './theme';
import type {Cue, DocumentaryProps, Shot, TransitionKind} from './types';

const ShotView: React.FC<{shot: Shot}> = ({shot}) => {
  const [c0, c1] = shot.colors ?? [palette.ink, '#1b1f27'];
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 40%, ${c1} 0%, ${c0} 75%)`}}>
      {shot.src ? (
        <CameraPlate src={shot.src} aspect={shot.aspect} focus={shot.focus} camera={shot.camera} layers={shot.layers} grade={shot.grade} tint={shot.tint} blur={shot.blur} dim={shot.dim} />
      ) : null}
      {shot.diagram?.type === 'ribbon' ? <RibbonDiagram d={shot.diagram} /> : null}
      {shot.diagram?.type === 'bars' ? <BarsDiagram d={shot.diagram} /> : null}
      {shot.diagram?.type === 'dots' ? <DotsDiagram d={shot.diagram} /> : null}
      <Atmosphere a={shot.atmosphere} camera={shot.camera} seed={shot.id} />
      {(shot.texts ?? []).map((t, i) => (
        <Text key={i} item={t} />
      ))}
    </AbsoluteFill>
  );
};

const presentation = (kind: TransitionKind, width: number, height: number): TransitionPresentation<any> => {
  switch (kind) {
    case 'fade':
      return fade();
    case 'filmDissolve':
      return filmDissolve();
    case 'zoomThrough':
      return zoomThrough();
    case 'maskWipe':
      return maskWipe();
    case 'slide':
      return slide({direction: 'from-right'});
    case 'wipe':
      return wipe({direction: 'from-left'});
    case 'iris':
      return iris({width, height});
    default:
      return none();
  }
};

/** A brief exposure lift on sound-synchronised "hit" cues (e.g. a title landing on a music accent). */
const CueFlash: React.FC<{cues: Cue[]}> = ({cues}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const hit = cues.filter((c) => c.kind === 'hit').find((c) => t >= c.t && t < c.t + 0.5);
  if (!hit) return null;
  const a = interpolate(t, [hit.t, hit.t + 0.06, hit.t + 0.5], [0, 0.16, 0], {extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: palette.parchment, opacity: a, mixBlendMode: 'soft-light'}} />;
};

const Watermark: React.FC<{text: string}> = ({text}) => (
  <div style={{position: 'absolute', top: 36, right: 48, padding: '8px 14px', background: 'rgba(0,0,0,0.55)', borderLeft: `5px solid ${palette.amber}`, fontFamily: fonts.text, fontWeight: 600, fontSize: 22, letterSpacing: 2, color: palette.parchment}}>
    {text}
  </div>
);

const FadeOut: React.FC<{seconds: number}> = ({seconds}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const a = interpolate(frame, [durationInFrames - seconds * fps, durationInFrames - 1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return a > 0 ? <AbsoluteFill style={{background: '#000', opacity: a}} /> : null;
};

export const Documentary: React.FC<DocumentaryProps> = (props) => {
  const {fps, width, height} = useVideoConfig();
  const items: React.ReactNode[] = [];
  props.shots.forEach((shot, i) => {
    if (i > 0 && shot.transitionIn && shot.transitionIn.kind !== 'cut') {
      const tr = shot.transitionIn;
      items.push(
        <TransitionSeries.Transition
          key={`tr-${shot.id}`}
          presentation={presentation(tr.kind, width, height)}
          timing={linearTiming({durationInFrames: Math.round(tr.duration * fps)})}
        />,
      );
    }
    items.push(
      <TransitionSeries.Sequence key={shot.id} name={`${shot.scene} · ${shot.id}`} durationInFrames={Math.round(shot.duration * fps)}>
        <ShotView shot={shot} />
      </TransitionSeries.Sequence>,
    );
  });
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <Fonts />
      <TransitionSeries>{items}</TransitionSeries>
      <CueFlash cues={props.cues} />
      <Subtitles cues={props.subtitles} />
      {props.watermark ? <Watermark text={props.watermark} /> : null}
      {props.fadeOutSeconds ? <FadeOut seconds={props.fadeOutSeconds} /> : null}
    </AbsoluteFill>
  );
};
