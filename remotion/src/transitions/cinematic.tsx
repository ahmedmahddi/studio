import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';

type P = Record<string, never>;
const inOut = Easing.bezier(0.65, 0, 0.35, 1);

/**
 * Film dissolve: a crossfade with the slight exposure bloom of an optical dissolve.
 * Cheap (opacity + brightness), unlike shader dissolves.
 */
const FilmDissolve: React.FC<TransitionPresentationComponentProps<P>> = ({children, presentationDirection, presentationProgress}) => {
  const p = inOut(presentationProgress);
  const bloom = 1 + 0.28 * Math.sin(Math.PI * presentationProgress);
  const opacity = presentationDirection === 'entering' ? p : 1;
  return <AbsoluteFill style={{opacity, filter: `brightness(${bloom})`}}>{children}</AbsoluteFill>;
};
export const filmDissolve = (): TransitionPresentation<P> => ({component: FilmDissolve, props: {} as P});

/**
 * Selective motion blur: blur proportional to the zoom's speed, so it only appears while
 * the camera moves fast (a cheap stand-in for multi-sample blur: one extra filter, no re-renders).
 */
const speedBlur = (p: number, dir: 'in' | 'out') => {
  const v = dir === 'out' ? Math.pow(p, 2.2) : Math.pow(1 - p, 2.2);
  return Math.round(v * 18 * 10) / 10;
};

/**
 * Zoom-through: the camera pushes hard into the outgoing shot while the incoming
 * one arrives from slightly too close and settles, blurred while it moves fast.
 */
const ZoomThrough: React.FC<TransitionPresentationComponentProps<P>> = ({children, presentationDirection, presentationProgress}) => {
  const p = presentationProgress;
  if (presentationDirection === 'exiting') {
    const s = interpolate(p, [0, 1], [1, 3.2], {easing: Easing.bezier(0.55, 0, 1, 0.45)});
    return <AbsoluteFill style={{transform: `scale(${s})`, filter: `blur(${speedBlur(p, 'out')}px)`, opacity: interpolate(p, [0.45, 0.9], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{children}</AbsoluteFill>;
  }
  const s = interpolate(p, [0, 1], [1.45, 1], {easing: Easing.bezier(0, 0.55, 0.45, 1)});
  return <AbsoluteFill style={{transform: `scale(${s})`, filter: `blur(${speedBlur(p, 'in')}px)`, opacity: interpolate(p, [0.35, 0.75], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{children}</AbsoluteFill>;
};
export const zoomThrough = (): TransitionPresentation<P> => ({component: ZoomThrough, props: {} as P});

/** Mask reveal: a feathered edge sweeps across, revealing the incoming shot (split-screen feel). */
const MaskWipe: React.FC<TransitionPresentationComponentProps<P>> = ({children, presentationDirection, presentationProgress}) => {
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const edge = interpolate(inOut(presentationProgress), [0, 1], [110, -10]);
  const mask = `linear-gradient(90deg, transparent ${edge - 8}%, black ${edge + 8}%)`;
  return <AbsoluteFill style={{WebkitMaskImage: mask, maskImage: mask}}>{children}</AbsoluteFill>;
};
export const maskWipe = (): TransitionPresentation<P> => ({component: MaskWipe, props: {} as P});
