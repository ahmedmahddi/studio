import React from 'react';
import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {fonts} from '../theme';
import type {Subtitle} from '../types';

/** Burned-in subtitles timed from the narration (same cues as the .srt). */
export const Subtitles: React.FC<{cues: Subtitle[]}> = ({cues}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const vertical = height > width;
  const t = frame / fps;
  const cue = cues.find((c) => t >= c.start && t < c.end);
  if (!cue) return null;
  const o = Math.min(
    interpolate(t, [cue.start, cue.start + 0.12], [0, 1], {extrapolateRight: 'clamp'}),
    interpolate(t, [cue.end - 0.12, cue.end], [1, 0], {extrapolateLeft: 'clamp'}),
  );
  return (
    <div
      style={{
        position: 'absolute',
        // Mobile-first: ~58 px at 1080p stays legible on a phone; in 9:16 the captions sit above
        // the Shorts interface (bottom ~25 %) and clear of the right-hand buttons.
        left: vertical ? 70 : 150,
        right: vertical ? 150 : 150,
        bottom: vertical ? Math.round(height * 0.27) : 70,
        textAlign: 'center',
        fontFamily: fonts.text,
        fontWeight: 700,
        fontSize: vertical ? 62 : 58,
        lineHeight: 1.22,
        color: '#fff',
        opacity: o,
        textShadow: '0 0 3px rgba(0,0,0,1), 0 0 10px rgba(0,0,0,0.9), 0 3px 22px rgba(0,0,0,0.85)',
        whiteSpace: 'pre-line',
      }}
    >
      {cue.text}
    </div>
  );
};
