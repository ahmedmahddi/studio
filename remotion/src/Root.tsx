import React from 'react';
import {Composition} from 'remotion';
import {Documentary} from './Documentary';
import type {DocumentaryProps} from './types';
import {AnimatedHook} from './animated/AnimatedHook';
import type {AnimatedHookProps} from './animated/AnimatedHook';
import {LotteryBoard, LOTTERY_PANELS} from './animated/LotteryBoard';

const defaults: DocumentaryProps = {fps: 30, width: 1920, height: 1080, duration: 5, shots: [], subtitles: [], cues: []};

const animatedDefaults: AnimatedHookProps = {words: [], duration: 5};

export const RemotionRoot: React.FC = () => (
  <>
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

  {/* Animated (drawn) style: separate composition; the Documentary engine above is unchanged. */}
  <Composition
    id="AnimatedHook"
    component={AnimatedHook}
    defaultProps={animatedDefaults}
    fps={30}
    width={1920}
    height={1080}
    durationInFrames={150}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Math.round(props.duration * 30))})}
  />
  {/* Storyboard frames for review: frame N is panel N. */}
  <Composition id="LotteryBoard" component={LotteryBoard} fps={30} width={1920} height={1080} durationInFrames={LOTTERY_PANELS} />
  </>
);
