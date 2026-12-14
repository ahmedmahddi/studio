import React from 'react';
import {Composition} from 'remotion';
import {Documentary} from './Documentary';
import type {DocumentaryProps} from './types';

const defaults: DocumentaryProps = {fps: 30, width: 1920, height: 1080, duration: 5, shots: [], subtitles: [], cues: []};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Documentary"
    component={Documentary}
    defaultProps={defaults}
    fps={30}
    width={1920}
    height={1080}
    durationInFrames={150}
    calculateMetadata={({props}) => ({
      fps: props.fps,
      width: props.width,
      height: props.height,
      durationInFrames: Math.max(1, Math.round(props.duration * props.fps)),
    })}
  />
);
