// Shared pieces of the animated style: fonts, the paper background, a static rubber stamp.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile} from 'remotion';
import {paper, red} from './Sketch';

const FACES: [string, string, string][] = [
  ['Inter', 'fonts/Inter-Bold.otf', '700'],
  ['InterDisplay', 'fonts/InterDisplay-Bold.otf', '700'],
  ['Kalam', 'fonts/kalam-latin-700-normal.woff2', '700'],
  ['Kalam', 'fonts/kalam-latin-400-normal.woff2', '400'],
];

export const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(FACES.map(([f, file, w]) => new FontFace(f, `url(${staticFile(file)})`, {weight: w}).load().then((x) => (document.fonts as unknown as {add: (f: FontFace) => void}).add(x))))
      .then(() => continueRender(h))
      .catch(() => continueRender(h));
  }, [h]);
  return null;
};

export const Paper: React.FC = () => (
  <AbsoluteFill style={{background: paper}}>
    <svg width={1920} height={1080}>
      <filter id="grain">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={4} />
        <feColorMatrix values="0 0 0 0 0.35  0 0 0 0 0.28  0 0 0 0 0.2  0 0 0 0.10 0" />
      </filter>
      <rect width={1920} height={1080} filter="url(#grain)" />
      <radialGradient id="vig" cx="50%" cy="50%" r="75%">
        <stop offset="60%" stopColor="#000" stopOpacity={0} />
        <stop offset="100%" stopColor="#5a3e1b" stopOpacity={0.22} />
      </radialGradient>
      <rect width={1920} height={1080} fill="url(#vig)" />
    </svg>
  </AbsoluteFill>
);

export const StampStatic: React.FC<{x: number; y: number; text: string; size?: number; rotate?: number; color?: string}> = ({x, y, text, size = 120, rotate = -8, color = red}) => {
  const w = text.length * size * 0.62 + 60;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rotate})`}>
      <rect x={-w / 2} y={-size * 0.78} width={w} height={size * 1.12} rx={14} fill="none" stroke={color} strokeWidth={10} />
      <text x={0} y={size * 0.2} textAnchor="middle" fontFamily="InterDisplay" fontWeight={700} fontSize={size} fill={color} letterSpacing={4}>{text}</text>
    </g>
  );
};
