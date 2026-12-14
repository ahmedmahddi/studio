import React from 'react';
import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {fonts} from '../theme';
import type {Subtitle} from '../types';

/** Burned-in subtitles timed from the narration (same cues as the .srt). */
export const Subtitles: React.FC<{cues: Subtitle[]}> = ({cues}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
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
        left: 160,
        right: 160,
        bottom: 84,
        textAlign: 'center',
        fontFamily: fonts.text,
        fontWeight: 600,
        fontSize: 44,
        lineHeight: 1.25,
        color: '#fff',
        opacity: o,
        textShadow: '0 0 4px rgba(0,0,0,0.9), 0 2px 12px rgba(0,0,0,0.8)',
        whiteSpace: 'pre-line',
      }}
    >
      {cue.text}
    </div>
  );
};
