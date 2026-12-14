import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {curves} from '../theme';
import type {Grade, Keyframe, Layer} from '../types';

const GRADES: Record<Grade, string> = {
  none: '',
  warm: 'sepia(0.18) saturate(1.06) hue-rotate(-6deg) brightness(1.03)',
  cool: 'saturate(0.85) hue-rotate(10deg) brightness(0.98)',
  mono: 'grayscale(1) contrast(1.08)',
  sepia: 'sepia(0.65) contrast(1.04)',
  faded: 'contrast(0.9) brightness(1.05) saturate(0.85)',
};

const ease = Easing.bezier(...curves.camera);

/** Eased camera state at `t` seconds, interpolated between keyframes. */
export const cameraAt = (keys: Keyframe[] | undefined, t: number) => {
  const k = keys && keys.length ? keys : [{t: 0, scale: 1, x: 0, y: 0}];
  if (k.length === 1) return {scale: k[0].scale ?? 1, x: k[0].x ?? 0, y: k[0].y ?? 0};
  const times = k.map((p) => p.t);
  const opt = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease} as const;
  return {
    scale: interpolate(t, times, k.map((p) => p.scale ?? 1), opt),
    x: interpolate(t, times, k.map((p) => p.x ?? 0), opt),
    y: interpolate(t, times, k.map((p) => p.y ?? 0), opt),
  };
};

/**
 * Where an image of `aspect` (w/h) sits when it covers a W x H frame, keeping `focus`
 * (an image point, 0..1) as central as the crop allows. Plates and their cut-out layers share
 * this box, so a layer placed in image space stays aligned in any frame shape (16:9, 9:16).
 */
export const coverBox = (aspect: number, W: number, H: number, focus: [number, number] = [0.5, 0.5]) => {
  const w = aspect > W / H ? H * aspect : W;
  const h = aspect > W / H ? H : W / aspect;
  const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
  return {w, h, left: clamp(W / 2 - focus[0] * w, W - w, 0), top: clamp(H / 2 - focus[1] * h, H - h, 0)};
};

/**
 * A still plate with an eased virtual camera and optional 2.5D parallax layers.
 * Each layer's movement is the camera's movement multiplied by its depth
 * (0 = infinitely far, 1 = the plate, >1 = in front of it).
 */
export const CameraPlate: React.FC<{
  src: string;
  aspect?: number;
  focus?: [number, number];
  camera?: Keyframe[];
  layers?: Layer[];
  grade?: Grade;
  tint?: {color: string; strength: number};
  blur?: number;
  dim?: number;
}> = ({src, aspect, focus, camera, layers, grade = 'none', tint, blur = 0, dim = 0}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const c = cameraAt(camera, t);
  const filter = [GRADES[grade], blur ? `blur(${blur}px)` : '', dim ? `brightness(${1 - dim})` : '']
    .filter(Boolean)
    .join(' ');
  // Never reveal the plate's edge: a pan of x% needs at least 1 + 2x% of zoom.
  const cover = 1 + (2 * Math.max(Math.abs(c.x), Math.abs(c.y))) / 100 + 0.004;
  const transformFor = (depth: number) => {
    const s = Math.max(1 + (c.scale - 1) * depth, depth >= 1 ? cover : 1);
    return `translate(${c.x * depth}%, ${c.y * depth}%) scale(${s})`;
  };
  const box = coverBox(aspect ?? width / height, width, height, focus);
  const boxStyle = (b: typeof box): React.CSSProperties => ({position: 'absolute', left: b.left, top: b.top, width: b.w, height: b.h});
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
      <AbsoluteFill style={{transform: transformFor(1), filter}}>
        <Img src={staticFile(src)} style={{...boxStyle(box), objectFit: 'fill'}} />
      </AbsoluteFill>
      {tint ? <AbsoluteFill style={{backgroundColor: tint.color, opacity: tint.strength, mixBlendMode: 'color'}} /> : null}
      {(layers ?? []).map((l) => {
        const dx = (l.x ?? 0) + (l.drift?.[0] ?? 0) * t;
        const dy = (l.y ?? 0) + (l.drift?.[1] ?? 0) * t;
        const shadow = l.shadow ? `drop-shadow(0 ${18 * l.shadow}px ${26 * l.shadow}px rgba(0,0,0,${0.55 * l.shadow}))` : '';
        const lb = l.aspect && aspect && Math.abs(l.aspect - aspect) > 0.01 ? coverBox(l.aspect, width, height, focus) : box;
        return (
          <AbsoluteFill key={l.src} style={{transform: transformFor(l.depth), opacity: l.opacity ?? 1}}>
            <div
              style={{
                ...boxStyle(lb),
                transform: `translate(${dx}%, ${dy}%) scale(${l.scale ?? 1})`,
                transformOrigin: l.origin ?? '50% 100%',
                filter: [GRADES[grade], shadow].filter(Boolean).join(' ') || undefined,
              }}
            >
              <Img src={staticFile(l.src)} style={{width: '100%', height: '100%', objectFit: 'fill'}} />
            </div>
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};
