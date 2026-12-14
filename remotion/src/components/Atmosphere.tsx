import React from 'react';
import {AbsoluteFill, interpolate, random, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {cameraAt} from './Camera';
import type {Atmosphere as A, Keyframe} from '../types';

/** Film grain: a pre-rendered noise tile shifted every frame (cheap; no per-pixel work). */
const Grain: React.FC<{strength: number}> = ({strength}) => {
  // New grain every 2nd frame (film-like cadence) and kept subtle: per-frame full-screen
  // noise is what makes video files explode in size.
  const step = Math.floor(useCurrentFrame() / 2);
  const x = Math.floor(random(`gx${step}`) * 512);
  const y = Math.floor(random(`gy${step}`) * 512);
  return (
    <AbsoluteFill
      style={{
        backgroundImage: `url(${staticFile('fx/grain.png')})`,
        backgroundPosition: `${x}px ${y}px`,
        opacity: strength * 0.45,
        mixBlendMode: 'soft-light',
      }}
    />
  );
};

const Vignette: React.FC<{strength: number}> = ({strength}) => (
  <AbsoluteFill
    style={{background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(0,0,0,${0.75 * strength}) 100%)`}}
  />
);

/** A slow warm light leak drifting across the frame (screen blend). */
const LightLeak: React.FC<{strength: number; seed: string}> = ({strength, seed}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const p = frame / Math.max(1, durationInFrames);
  const x = interpolate(p, [0, 1], [random(seed) * 30 - 10, 70 + random(seed + 'x') * 30]);
  const breathe = 0.75 + 0.25 * Math.sin((frame / fps) * 1.3);
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at ${x}% 25%, rgba(232,163,61,${0.45 * strength * breathe}) 0%, rgba(181,83,46,${0.18 * strength}) 28%, rgba(0,0,0,0) 60%)`,
        mixBlendMode: 'screen',
      }}
    />
  );
};

/** Out-of-focus dust motes in front of the plate; they move with extra parallax. */
const Dust: React.FC<{count: number; camera?: Keyframe[]}> = ({count, camera}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const c = cameraAt(camera, t);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {new Array(count).fill(0).map((_, i) => {
        const depth = 1.4 + random(`d${i}`) * 1.6; // nearer than the plate
        const size = 3 + random(`s${i}`) * 9 * (depth / 2);
        const baseX = random(`x${i}`) * width;
        const baseY = random(`y${i}`) * height;
        const drift = t * (6 + random(`v${i}`) * 10);
        const px = baseX + drift + c.x * depth * width * 0.01 + (baseX - width / 2) * (c.scale - 1) * depth;
        const py = baseY - drift * 0.4 + c.y * depth * height * 0.01 + (baseY - height / 2) * (c.scale - 1) * depth;
        const twinkle = 0.35 + 0.35 * Math.sin(t * (0.8 + random(`f${i}`)) + i);
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: ((px % width) + width) % width,
              top: ((py % height) + height) % height,
              width: size,
              height: size,
              borderRadius: '50%',
              background: 'rgba(242,230,207,0.9)',
              filter: `blur(${size * 0.35}px)`,
              opacity: twinkle,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

/**
 * Calendar pages torn away by the passing years: paper cards tumbling in 3D across the frame,
 * faster ones nearer and more blurred (cheap DOM; no shader).
 */
const Pages: React.FC<{count: number; clearLeft?: number}> = ({count, clearLeft = 0.5}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', perspective: 1200}}>
      {new Array(count).fill(0).map((_, i) => {
        const near = random(`pn${i}`); // 0 far .. 1 near
        const w = 22 + near * 46;
        const speed = (0.35 + near * 0.6) * width; // px per second, right to left
        const start = random(`ps${i}`) * 1.6 - 0.5; // staggered launch (s)
        const p = t - start;
        if (p < 0) return null;
        const x = width * (0.85 + random(`px${i}`) * 0.3) - p * speed;
        if (x < -w * 2) return null;
        const y = height * (0.08 + random(`py${i}`) * 0.6) - p * (40 + random(`pv${i}`) * 90) + Math.sin(p * 3 + i) * 18;
        const spin = random(`pr${i}`) * 360 + p * (120 + near * 260);
        const blur = 1.2 + near * 3.5;
        // pages live in the background streak and dissolve before reaching the subject
        const fade = interpolate(x / width, [clearLeft, clearLeft + 0.14], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x,
              top: y,
              width: w,
              height: w * 1.15,
              transform: `rotateX(${spin * 0.7}deg) rotateY(${spin}deg) rotateZ(${spin * 0.3}deg)`,
              background: 'linear-gradient(#B5532E 0 16%, #F2E6CF 16% 100%)',
              boxShadow: '0 4px 14px rgba(0,0,0,0.35)',
              borderRadius: 3,
              opacity: (0.45 + near * 0.35) * fade,
              filter: `blur(${blur}px) brightness(0.85)`,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

export const Atmosphere: React.FC<{a?: A; camera?: Keyframe[]; seed: string}> = ({a, camera, seed}) => {
  if (!a) return null;
  return (
    <>
      {a.pages ? <Pages count={a.pages} /> : null}
      {a.dust ? <Dust count={a.dust} camera={camera} /> : null}
      {a.leak ? <LightLeak strength={a.leak} seed={seed} /> : null}
      {a.vignette ? <Vignette strength={a.vignette} /> : null}
      {a.grain ? <Grain strength={a.grain} /> : null}
    </>
  );
};
