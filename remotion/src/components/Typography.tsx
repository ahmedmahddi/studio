import React from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {curves, fonts, palette} from '../theme';
import type {TextItem} from '../types';

const STYLE: Record<TextItem['style'], React.CSSProperties> = {
  title: {fontFamily: fonts.display, fontWeight: 700, fontSize: 120, lineHeight: 1.02, letterSpacing: -1.5, color: palette.parchment},
  kicker: {fontFamily: fonts.text, fontWeight: 700, fontSize: 38, letterSpacing: 7, textTransform: 'uppercase', color: palette.amber},
  label: {fontFamily: fonts.text, fontWeight: 700, fontSize: 46, letterSpacing: 2.5, textTransform: 'uppercase', color: palette.parchment, textShadow: '0 1px 3px rgba(0,0,0,0.9), 0 0 22px rgba(0,0,0,0.7)'},
  quote: {fontFamily: fonts.display, fontWeight: 700, fontSize: 76, lineHeight: 1.15, color: palette.parchment, fontStyle: 'normal'},
  source: {fontFamily: fonts.text, fontWeight: 600, fontSize: 32, letterSpacing: 0.5, color: 'rgba(242,230,207,0.92)', textShadow: '0 1px 2px rgba(0,0,0,0.9), 0 0 18px rgba(0,0,0,0.75)'},
  stat: {fontFamily: fonts.display, fontWeight: 700, fontSize: 88, color: palette.amber},
};

const reveal = Easing.bezier(...curves.reveal);

/** One on-screen text element with a mask, word-by-word or fade reveal, and an eased exit. */
export const Text: React.FC<{item: TextItem}> = ({item}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const start = item.at;
  if (t < start) return null;
  const out = item.until !== undefined ? interpolate(t, [item.until - 0.35, item.until], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
  if (out <= 0) return null;
  const align = item.align ?? (item.style === 'label' || item.style === 'source' ? 'left' : 'center');
  const x = (item.x ?? 0.5) * width;
  // Keep on-screen text out of the subtitle zone (bottom ~22% of a 16:9 frame; in 9:16 the
  // captions and the Shorts interface take the lower ~40%).
  const y = Math.min(item.y ?? 0.5, height > width ? 0.6 : 0.76) * height;
  const box: React.CSSProperties = {
    position: 'absolute',
    left: align === 'left' ? x : x - width * 0.4,
    width: align === 'left' ? width * 0.8 - x + width * 0.1 : width * 0.8,
    top: y,
    transform: 'translateY(-50%)',
    textAlign: align,
    opacity: out,
    textShadow: '0 2px 18px rgba(0,0,0,0.55)',
    whiteSpace: 'pre-line',
  };
  const mode = item.reveal ?? (item.style === 'title' ? 'mask' : item.style === 'quote' ? 'words' : 'fade');

  if (mode === 'mask') {
    // Each line rises out of a clipping mask with a spring.
    const lines = item.text.split('\n');
    return (
      <div style={box}>
        {lines.map((line, i) => {
          const s = spring({frame: frame - Math.round((start + i * 0.12) * fps), fps, config: {damping: 200, mass: 0.9}});
          return (
            <div key={i} style={{overflow: 'hidden', paddingBottom: 8}}>
              <div style={{...STYLE[item.style], transform: `translateY(${(1 - s) * 110}%)`}}>{line}</div>
            </div>
          );
        })}
      </div>
    );
  }
  if (mode === 'words') {
    let n = 0;
    return (
      <div style={{...box, ...STYLE[item.style]}}>
        {item.text.split('\n').map((line, li) => (
          <div key={li}>
            {line.split(' ').map((w, wi) => {
              const i = n++;
              const p = interpolate(t, [start + i * 0.09, start + i * 0.09 + 0.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: reveal});
              return (
                <span key={wi} style={{display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 14}px)`, filter: `blur(${(1 - p) * 6}px)`}}>
                  {w}&nbsp;
                </span>
              );
            })}
          </div>
        ))}
      </div>
    );
  }
  const p = interpolate(t, [start, start + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: reveal});
  const bar = item.style === 'label';
  return (
    <div style={{...box, opacity: out * p, transform: `translateY(calc(-50% + ${(1 - p) * 16}px))`}}>
      <span style={{...STYLE[item.style], borderLeft: bar ? `6px solid ${palette.amber}` : undefined, paddingLeft: bar ? 18 : 0}}>
        {item.text}
      </span>
    </div>
  );
};
