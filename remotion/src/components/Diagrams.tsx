import React from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {curves, fonts, palette} from '../theme';
import type {Bars, Dots, Ribbon} from '../types';

const reveal = Easing.bezier(...curves.reveal);

/**
 * "Ribbon of years": a life drawn as a ribbon of equal cells, one per year.
 * Each step re-divides the ribbon (e.g. 10 cells, then 50) and the first cell,
 * one year, is lit in amber, so the shrinking share is seen rather than read.
 */
export const RibbonDiagram: React.FC<{d: Ribbon}> = ({d}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const steps = d.steps.filter((s) => t >= s.at);
  const step = steps[steps.length - 1] ?? d.steps[0];
  const prev = steps.length > 1 ? steps[steps.length - 2] : null;
  const k = interpolate(t, [step.at, step.at + 1.1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: reveal});
  const total = prev ? prev.total + (step.total - prev.total) * k : step.total;
  const vertical = height > width;
  const W = width * (vertical ? 0.86 : 0.72);
  const H = vertical ? 150 : 120;
  const x0 = (width - W) / 2;
  const y0 = height * (vertical ? 0.4 : 0.46);
  const n = Math.round(total);
  const gap = Math.max(2, 12 - n * 0.2);
  const cellW = (W - gap * (n - 1)) / n;
  const appear = t < d.steps[0].at ? 0 : 1;
  return (
    <div style={{position: 'absolute', inset: 0, opacity: appear}}>
      {d.title ? (
        <div style={{position: 'absolute', left: x0, top: y0 - 150, fontFamily: fonts.text, fontWeight: 600, fontSize: 38, letterSpacing: 4, textTransform: 'uppercase', color: palette.fog}}>
          {d.title}
        </div>
      ) : null}
      {new Array(n).fill(0).map((_, i) => {
        const born = spring({frame: frame - Math.round((d.steps[0].at + i * 0.04) * fps), fps, config: {damping: 18, stiffness: 140}});
        const lit = i === 0;
        const glow = lit ? 0.6 + 0.4 * Math.sin(t * 2.2) : 0;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x0 + i * (cellW + gap),
              top: y0 + (1 - born) * 30,
              width: cellW,
              height: H,
              borderRadius: Math.min(10, cellW / 3),
              background: lit ? palette.amber : 'rgba(169,180,190,0.28)',
              boxShadow: lit ? `0 0 ${30 + glow * 30}px rgba(232,163,61,${0.35 + glow * 0.3})` : 'none',
              opacity: born,
            }}
          />
        );
      })}
      <div
        style={{
          position: 'absolute',
          left: x0,
          top: y0 + H + 40,
          width: W,
          fontFamily: fonts.display,
          fontWeight: 700,
          fontSize: 54,
          color: palette.parchment,
          opacity: interpolate(t, [step.at + 0.3, step.at + 0.9], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}),
        }}
      >
        <span style={{color: palette.amber}}>1 year</span> {step.label}
      </div>
    </div>
  );
};

/** Animated horizontal bars with a highlighted value. */
export const BarsDiagram: React.FC<{d: Bars}> = ({d}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const x0 = width * 0.14;
  const W = width * 0.6;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {d.title ? (
        <div style={{position: 'absolute', left: x0, top: height * 0.22, fontFamily: fonts.text, fontWeight: 600, fontSize: 38, letterSpacing: 4, textTransform: 'uppercase', color: palette.fog}}>
          {d.title}
        </div>
      ) : null}
      {d.items.map((it, i) => {
        const p = interpolate(t, [d.at + i * 0.25, d.at + i * 0.25 + 1.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: reveal});
        const y = height * 0.34 + i * 150;
        return (
          <div key={it.label}>
            <div style={{position: 'absolute', left: x0, top: y, fontFamily: fonts.text, fontWeight: 600, fontSize: 32, color: palette.parchment}}>{it.label}</div>
            <div style={{position: 'absolute', left: x0, top: y + 50, height: 56, width: (W * it.value * p) / d.max, borderRadius: 8, background: it.highlight ? palette.amber : palette.slate}} />
            <div style={{position: 'absolute', left: x0 + (W * it.value * p) / d.max + 20, top: y + 52, fontFamily: fonts.display, fontWeight: 700, fontSize: 46, color: it.highlight ? palette.amber : palette.fog, opacity: p}}>
              {Math.round(it.value * p)}
              {d.unit ?? ''}
            </div>
          </div>
        );
      })}
      {d.note ? (
        <div style={{position: 'absolute', left: x0, top: height * 0.34 + d.items.length * 150 + 20, fontFamily: fonts.text, fontWeight: 600, fontSize: 30, color: 'rgba(242,230,207,0.8)'}}>{d.note}</div>
      ) : null}
    </div>
  );
};

/** One dot per participant, appearing in a fixed shuffled order, with a running count (SVG). */
export const DotsDiagram: React.FC<{d: Dots}> = ({d}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const p = interpolate(t, [d.at, d.at + (d.duration ?? 3)], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.33, 0, 0.2, 1)});
  const shown = Math.round(d.total * p);
  const vertical = height > width;
  const cols = vertical ? Math.ceil(Math.sqrt(d.total * 1.15)) : Math.ceil(Math.sqrt((d.total * 16) / 7));
  const rows = Math.ceil(d.total / cols);
  const W = width * (vertical ? 0.8 : 0.6);
  const cell = W / cols;
  const H = rows * cell;
  const x0 = (width - W) / 2;
  const y0 = height * (vertical ? 0.2 : 0.27);
  // Deterministic shuffle so every render (and re-render) reveals the same order.
  const order = React.useMemo(() => {
    const idx = Array.from({length: d.total}, (_, i) => i);
    let seed = 7;
    for (let i = idx.length - 1; i > 0; i--) {
      seed = (seed * 16807) % 2147483647;
      const j = seed % (i + 1);
      [idx[i], idx[j]] = [idx[j], idx[i]];
    }
    const rank = new Array(d.total);
    idx.forEach((v, r) => (rank[v] = r));
    return rank as number[];
  }, [d.total]);
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {d.title ? (
        <div style={{position: 'absolute', left: x0, top: y0 - 140, fontFamily: fonts.text, fontWeight: 600, fontSize: 38, letterSpacing: 4, textTransform: 'uppercase', color: palette.fog}}>{d.title}</div>
      ) : null}
      <div style={{position: 'absolute', left: x0, top: y0 - 95, fontFamily: fonts.display, fontWeight: 700, fontSize: 84, color: palette.amber}}>
        {shown.toLocaleString('en-US')}
        <span style={{fontFamily: fonts.text, fontWeight: 600, fontSize: 40, color: palette.parchment, marginLeft: 18}}>{d.counterLabel ?? ''}</span>
      </div>
      <svg style={{position: 'absolute', left: x0, top: y0}} width={W} height={H}>
        {order.map((r, i) =>
          r < shown ? (
            <circle key={i} cx={(i % cols) * cell + cell / 2} cy={Math.floor(i / cols) * cell + cell / 2} r={cell * 0.36} fill={palette.parchment} opacity={0.85} />
          ) : null,
        )}
      </svg>
      {d.note ? (
        <div style={{position: 'absolute', left: x0, top: y0 + H + 24, fontFamily: fonts.text, fontWeight: 600, fontSize: 32, color: 'rgba(242,230,207,0.8)'}}>{d.note}</div>
      ) : null}
    </div>
  );
};
