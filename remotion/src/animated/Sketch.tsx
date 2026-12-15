// Hand-drawn primitives for the animated style: rough.js shapes that draw themselves on,
// with a pencil following the stroke and a gentle "line boil" (re-seeded every few frames).
import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import {getLength, getPointAtLength} from '@remotion/paths';
import rough from 'roughjs';

export const ink = '#26221E';
export const paper = '#F5EBD7';
export const red = '#D9412B';
export const scarf = '#F2B705';
export const blue = '#2F6DB5';

const gen = rough.generator();

export type Opts = {
  stroke?: string;
  strokeWidth?: number;
  roughness?: number;
  bowing?: number;
  fill?: string;
  fillStyle?: 'hachure' | 'solid' | 'zigzag' | 'cross-hatch' | 'dots';
  hachureGap?: number;
  fillWeight?: number;
};

export type Shape =
  | {type: 'path'; d: string; o?: Opts}
  | {type: 'rect'; x: number; y: number; w: number; h: number; o?: Opts}
  | {type: 'circle'; cx: number; cy: number; r: number; o?: Opts}
  | {type: 'ellipse'; cx: number; cy: number; w: number; h: number; o?: Opts}
  | {type: 'line'; x1: number; y1: number; x2: number; y2: number; o?: Opts};

type Stroke = {d: string; stroke: string; width: number; fill?: string; len: number};

const BOIL_FRAMES = 4; // redraw the wobble 7.5 times a second, like hand-drawn animation

function toStrokes(shapes: Shape[], seed: number): Stroke[] {
  const out: Stroke[] = [];
  shapes.forEach((s, i) => {
    const o = s.o ?? {};
    const opts = {
      seed: seed * 97 + i * 13 + 1,
      roughness: o.roughness ?? 1.1,
      bowing: o.bowing ?? 1,
      stroke: o.stroke ?? ink,
      strokeWidth: o.strokeWidth ?? 5,
      fill: o.fill,
      fillStyle: o.fillStyle ?? 'hachure',
      hachureGap: o.hachureGap ?? 9,
      fillWeight: o.fillWeight ?? 3,
      disableMultiStroke: false,
    };
    const drawable =
      s.type === 'path'
        ? gen.path(s.d, opts)
        : s.type === 'rect'
          ? gen.rectangle(s.x, s.y, s.w, s.h, opts)
          : s.type === 'circle'
            ? gen.circle(s.cx, s.cy, s.r * 2, opts)
            : s.type === 'ellipse'
              ? gen.ellipse(s.cx, s.cy, s.w, s.h, opts)
              : gen.line(s.x1, s.y1, s.x2, s.y2, opts);
    // Outline first, then the fill, so the pencil draws the edge before shading it in.
    const parts = gen.toPaths(drawable);
    const ordered = [...parts.filter((p) => p.fill === 'none' || !p.fill), ...parts.filter((p) => p.fill && p.fill !== 'none')];
    for (const p of ordered) {
      const solid = p.fill && p.fill !== 'none';
      let len = 0;
      try {
        len = getLength(p.d);
      } catch {
        len = 1;
      }
      out.push({d: p.d, stroke: solid ? 'none' : p.stroke, width: p.strokeWidth, fill: solid ? p.fill : undefined, len: Math.max(1, len)});
    }
  });
  return out;
}

/** Shapes drawn on in order between `start` and `start + dur` seconds (scene-local time). */
export const Sketch: React.FC<{
  shapes: Shape[];
  start: number;
  dur: number;
  seed?: number;
  pencil?: boolean;
  boil?: boolean;
  opacity?: number;
}> = ({shapes, start, dur, seed = 1, pencil = true, boil = true, opacity = 1}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const s = boil ? seed + (Math.floor(frame / BOIL_FRAMES) % 3) : seed;
  const strokes = useMemo(() => toStrokes(shapes, s), [shapes, s]);
  if (t < start) return null;
  const total = strokes.reduce((a, b) => a + (b.fill ? b.len * 0.15 : b.len), 0);
  const p = dur <= 0 ? 1 : interpolate(t, [start, start + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.quad)});
  let budget = p * total;
  let tip: {x: number; y: number} | null = null;
  const els = strokes.map((st, i) => {
    const cost = st.fill ? st.len * 0.15 : st.len;
    const local = Math.max(0, Math.min(1, budget / cost));
    budget -= cost;
    if (local <= 0) return null;
    if (st.fill) {
      return <path key={i} d={st.d} fill={st.fill} stroke="none" opacity={local} />;
    }
    if (local < 1 && !tip) {
      try {
        tip = getPointAtLength(st.d, st.len * local);
      } catch {
        tip = null;
      }
    }
    return (
      <path
        key={i}
        d={st.d}
        fill="none"
        stroke={st.stroke}
        strokeWidth={st.width}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={`${st.len} ${st.len}`}
        strokeDashoffset={st.len * (1 - local)}
      />
    );
  });
  return (
    <g opacity={opacity}>
      {els}
      {pencil && tip && p < 1 ? <Pencil x={(tip as {x: number}).x} y={(tip as {y: number}).y} /> : null}
    </g>
  );
};

export const Pencil: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x} ${y}) rotate(-35)`}>
    <polygon points="0,0 14,-8 14,8" fill="#E9C9A0" stroke={ink} strokeWidth={2} />
    <polygon points="0,0 5,-3 5,3" fill={ink} />
    <rect x={14} y={-8} width={120} height={16} fill={scarf} stroke={ink} strokeWidth={2} />
    <rect x={134} y={-8} width={18} height={16} fill="#C9C2B8" stroke={ink} strokeWidth={2} />
    <rect x={152} y={-8} width={16} height={16} rx={4} fill="#E58A8A" stroke={ink} strokeWidth={2} />
  </g>
);

/** Spring "pop" in at `at` seconds (pure: safe inside loops and branches). */
export const popK = (frame: number, fps: number, at: number, damping = 9) => {
  const f = frame - Math.round(at * fps);
  if (f < 0) return 0;
  return spring({frame: f, fps, config: {damping, stiffness: 180, mass: 0.6}});
};

/** Spring "pop" in at `at` seconds: scale from 0 with overshoot. */
export const usePop = (at: number, damping = 9) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f = frame - Math.round(at * fps);
  if (f < 0) return 0;
  return spring({frame: f, fps, config: {damping, stiffness: 180, mass: 0.6}});
};

export const Pop: React.FC<{at: number; x: number; y: number; children: React.ReactNode; rotate?: number}> = ({at, x, y, children, rotate = 0}) => {
  const k = usePop(at);
  if (k <= 0) return null;
  return <g transform={`translate(${x} ${y}) scale(${k}) rotate(${rotate})`}>{children}</g>;
};

/** Handwritten text revealed left to right, as if written with the pencil. */
export const Hand: React.FC<{
  text: string;
  x: number;
  y: number;
  size: number;
  start: number;
  dur: number;
  color?: string;
  anchor?: 'start' | 'middle' | 'end';
  weight?: number;
  rotate?: number;
  id: string;
}> = ({text, x, y, size, start, dur, color = ink, anchor = 'start', weight = 700, rotate = 0, id}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < start) return null;
  const p = interpolate(t, [start, start + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const w = text.length * size * 0.56;
  const x0 = anchor === 'middle' ? x - w / 2 : anchor === 'end' ? x - w : x;
  return (
    <g transform={`rotate(${rotate} ${x} ${y})`}>
      <defs>
        <clipPath id={`clip-${id}`}>
          <rect x={x0 - 20} y={y - size * 1.2} width={(w + 40) * p} height={size * 1.7} />
        </clipPath>
      </defs>
      <text x={x} y={y} fontFamily="Kalam" fontWeight={weight} fontSize={size} fill={color} textAnchor={anchor} clipPath={`url(#clip-${id})`}>
        {text}
      </text>
      {p < 1 ? <Pencil x={x0 + w * p} y={y - size * 0.3} /> : null}
    </g>
  );
};
