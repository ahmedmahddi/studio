// Animated (drawn) style: fast cuts, hand-drawn scenes that draw themselves, kinetic
// subtitles and sound effects on every beat. Timings come from the narration's word times.
import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  Easing,
} from 'remotion';
import {Sketch, Hand, Pop, popK, ink, paper, red, scarf, blue} from './Sketch';
import type {Shape} from './Sketch';
import {kid, old, teacher, adult, stranger, cross} from './Characters';

export type Word = {w: string; start: number; end: number; para: number};
export type AnimatedHookProps = {words: Word[]; duration: number; music?: string};

// ---------------------------------------------------------------- fonts
const FACES: [string, string, string][] = [
  ['Inter', 'fonts/Inter-Bold.otf', '700'],
  ['InterDisplay', 'fonts/InterDisplay-Bold.otf', '700'],
  ['Kalam', 'fonts/kalam-latin-700-normal.woff2', '700'],
  ['Kalam', 'fonts/kalam-latin-400-normal.woff2', '400'],
];
const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(FACES.map(([f, file, w]) => new FontFace(f, `url(${staticFile(file)})`, {weight: w}).load().then((x) => (document.fonts as unknown as {add: (f: FontFace) => void}).add(x))))
      .then(() => continueRender(h))
      .catch(() => continueRender(h));
  }, [h]);
  return null;
};

// ---------------------------------------------------------------- cues
const norm = (s: string) => s.replace(/[^A-Za-z0-9-]/g, '');
function makeCue(words: Word[]) {
  return (w: string, n = 1, fallback = 0) => {
    let k = 0;
    for (const x of words) if (norm(x.w) === w && ++k === n) return x.start;
    return fallback;
  };
}

// ---------------------------------------------------------------- scene wrapper
type Enter = 'whip' | 'punch' | 'drop' | 'slide';
const Scene: React.FC<{from: number; to: number; enter?: Enter; children: React.ReactNode; drift?: number}> = ({from, to, enter = 'whip', children, drift = 0.04}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < from - 0.001 || t >= to) return null;
  const IN = 0.22;
  const OUT = 0.14;
  const pi = interpolate(t, [from, from + IN], [0, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const po = interpolate(t, [to - OUT, to], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)});
  let tx = 0, ty = 0, sc = 1 + drift * interpolate(t, [from, to], [0, 1]), blur = 0, rot = 0;
  if (enter === 'whip') { tx = (1 - pi) * 1920; blur = (1 - pi) * 18; }
  if (enter === 'slide') { tx = (1 - pi) * -1920; blur = (1 - pi) * 18; }
  if (enter === 'drop') { ty = (1 - pi) * -1080; blur = (1 - pi) * 10; rot = (1 - pi) * -4; }
  if (enter === 'punch') { sc *= 1 + (1 - pi) * 0.5; blur = (1 - pi) * 8; }
  tx -= po * 1920; blur += po * 18;
  return (
    <AbsoluteFill style={{transform: `translate(${tx}px, ${ty}px) scale(${sc}) rotate(${rot}deg)`, filter: blur > 0.3 ? `blur(${blur}px)` : undefined}}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">{children}</svg>
    </AbsoluteFill>
  );
};

const Paper: React.FC = () => (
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

const Stamp: React.FC<{at: number; x: number; y: number; text: string; size?: number; rotate?: number; color?: string}> = ({at, x, y, text, size = 120, rotate = -8, color = red}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f = frame - Math.round(at * fps);
  if (f < 0) return null;
  const k = interpolate(f, [0, 4, 7], [2.6, 0.92, 1], {extrapolateRight: 'clamp'});
  const op = interpolate(f, [0, 3], [0, 1], {extrapolateRight: 'clamp'});
  const w = text.length * size * 0.62 + 60;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rotate}) scale(${k})`} opacity={op}>
      <rect x={-w / 2} y={-size * 0.78} width={w} height={size * 1.12} rx={14} fill="none" stroke={color} strokeWidth={10} />
      <text x={0} y={size * 0.2} textAnchor="middle" fontFamily="InterDisplay" fontWeight={700} fontSize={size} fill={color} letterSpacing={4}>
        {text}
      </text>
    </g>
  );
};

const Counter: React.FC<{from: number; to: number; a: number; b: number; x: number; y: number; size: number; suffix?: string; prefix?: string; color?: string}> = ({from, to, a, b, x, y, size, suffix = '', prefix = '', color = ink}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < from) return null;
  const v = Math.round(interpolate(t, [from, to], [a, b], {extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)}));
  const k = 1 + 0.06 * Math.sin(t * 40) * (t < to ? 1 : 0);
  return (
    <text x={x} y={y} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={size * k} fill={color}>
      {prefix}{v.toLocaleString('en-US')}{suffix}
    </text>
  );
};

// ---------------------------------------------------------------- captions
const EMPH = new Set(['1950', 'character', 'Sixty-three', 'seventy-seven', 'six', 'no', 'Not', 'one', 'you', 'today', 'stay', 'nineteen', 'thousand', 'same', 'bet', 'over', 'stranger']);
function groups(words: Word[]) {
  const out: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const end = /[.,?!]$/.test(w.w) || cur.length >= 4 || !next || next.para !== w.para;
    if (end) { out.push(cur); cur = []; }
  });
  return out;
}
const Captions: React.FC<{words: Word[]; hideFrom: number}> = ({words, hideFrom}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t >= hideFrom) return null;
  const gs = groups(words);
  const gi = gs.findIndex((g, i) => t >= g[0].start - 0.08 && (i === gs.length - 1 || t < gs[i + 1][0].start - 0.08));
  if (gi < 0) return null;
  const g = gs[gi];
  const enter = interpolate(t, [g[0].start - 0.08, g[0].start + 0.06], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 70}}>
      <div style={{display: 'flex', gap: 22, transform: `translateY(${(1 - enter) * 30}px) scale(${0.9 + 0.1 * enter})`, opacity: enter}}>
        {g.map((w, i) => {
          const active = t >= w.start - 0.03 && t < (g[i + 1]?.start ?? w.end + 0.4);
          const said = t >= w.start - 0.03;
          const emph = EMPH.has(norm(w.w));
          const pop = active ? interpolate(t, [w.start - 0.03, w.start + 0.07], [1.25, 1.08], {extrapolateRight: 'clamp'}) : 1;
          return (
            <span
              key={i}
              style={{
                fontFamily: 'InterDisplay',
                fontWeight: 700,
                fontSize: 74,
                lineHeight: 1.1,
                padding: '2px 16px 8px',
                borderRadius: 14,
                color: emph && said ? red : ink,
                background: active ? scarf : 'rgba(255,253,246,0.88)',
                boxShadow: '0 6px 0 rgba(38,34,30,0.85)',
                border: `4px solid ${ink}`,
                transform: `scale(${pop}) rotate(${active ? -2 : 0}deg)`,
                opacity: said ? 1 : 0.55,
              }}
            >
              {w.w.replace(/[,]$/, '')}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- sound
type Sfx = {at: number; file: string; vol?: number; sync?: number};
const SoundTrack: React.FC<{sfx: Sfx[]; duration: number; music?: string; duck: [number, number]}> = ({sfx, duration, music, duck}) => {
  const {fps} = useVideoConfig();
  return (
    <>
      <Audio src={staticFile('narration.wav')} />
      {music ? (
        <Audio
          src={staticFile(music)}
          volume={(f) => {
            const t = f / fps;
            const fade = interpolate(t, [0, 0.4, duration - 1.2, duration], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
            const d = interpolate(t, [duck[0] - 0.1, duck[0], duck[1], duck[1] + 0.6], [1, 0, 0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
            return 0.3 * fade * d;
          }}
        />
      ) : null}
      {sfx.map((s, i) => {
        const start = Math.max(0, Math.round((s.at - (s.sync ?? 0)) * fps));
        return (
          <Sequence key={i} from={start} layout="none">
            <Audio src={staticFile(`sfx/${s.file}`)} volume={s.vol ?? 0.5} />
          </Sequence>
        );
      })}
    </>
  );
};

// ---------------------------------------------------------------- the film
export const AnimatedHook: React.FC<AnimatedHookProps> = ({words, duration, music}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cue = makeCue(words);

  // Beats (seconds), read from the narration.
  const bNot = cue('Not', 1, 3.7);
  const bCharacter = cue('character', 1, 4.6);
  const bSixty = cue('Sixty-three', 1, 6.3);
  const bResearchers = cue('researchers', 1, 7.7);
  const bChild = cue('child', 1, 8.9);
  const bNow1 = cue('Now', 1, 10.0);
  const bAnd = cue('And', 1, 11.7);
  const bTwo = cue('two', 1, 12.7);
  const bOn2 = cue('On', 2, 13.9);
  const bNo = cue('no', 1, 16.4);
  const bNotOne = cue('Not', 2, 17.9);
  const bNow2 = cue('Now', 2, 18.7);
  const bToday = cue('today', 1, 19.9);
  const bHere = cue('here', 1, 22.1);
  const bIn2 = cue('In', 2, 23.0);
  const bEvery = cue('every', 1, 25.0);
  const bSame = cue('same', 1, 26.0);
  const bOver = cue('over', 1, 28.0);
  const bThis = cue('This', 1, 29.0);
  const bStranger = cue('stranger', 1, 30.5);

  // Shake after the shock line.
  const sh = t > bNotOne && t < bNotOne + 0.6 ? Math.exp(-(t - bNotOne) * 7) : 0;
  const shx = sh * 26 * Math.sin(t * 90);
  const shy = sh * 18 * Math.cos(t * 77);
  const flash = t < bNotOne ? 0 : interpolate(t, [bNotOne, bNotOne + 0.12], [0.55, 0], {extrapolateRight: 'clamp'});

  // Scene 1: the board, the teacher, the child.
  const board: Shape[] = [{type: 'rect', x: 760, y: 150, w: 900, h: 520, o: {strokeWidth: 9, fill: '#2F4B3F', fillStyle: 'solid'}}];
  // Scene 2: the report card.
  const card: Shape[] = [{type: 'rect', x: 470, y: 90, w: 980, h: 800, o: {strokeWidth: 6, fill: '#FFFDF6', fillStyle: 'solid', roughness: 0.8}}];
  const rows = [0, 1, 2, 3, 4, 5].map((i) => 370 + i * 82);
  const squiggle = (y: number, w: number): Shape => ({type: 'path', d: `M 560 ${y} q 20 -18 40 0 t 40 0 t 40 0 t 40 0 t 40 0 ${w > 300 ? 't 40 0 t 40 0' : ''}`, o: {strokeWidth: 4, roughness: 0.6}});
  const tick = (y: number): Shape => ({type: 'path', d: `M 1262 ${y - 14} l 16 18 l 34 -44`, o: {strokeWidth: 7, stroke: blue}});
  // Scene 4: six links between the teenager and the older adult.
  const linkY = [300, 385, 470, 555, 640, 725];

  return (
    <AbsoluteFill>
      <Fonts />
      <Paper />
      <AbsoluteFill style={{transform: `translate(${shx}px, ${shy}px)`}}>
        {/* 1. In 1950, a teacher in Scotland graded a fourteen-year-old. */}
        <Scene from={0} to={bNot - 0.05} enter="punch" drift={0.05}>
          <Sketch shapes={board} start={0} dur={0.35} seed={3} pencil={false} />
          <Hand id="y1950" text="1950" x={1210} y={500} size={250} start={0.12} dur={0.75} color="#F4F1E8" anchor="middle" />
          <Sketch shapes={teacher(560, 960, 1.15)} start={1.1} dur={1.0} seed={5} />
          <Pop at={1.8} x={250} y={170} rotate={-6}>
            <rect x={-150} y={-58} width={300} height={92} rx={10} fill={scarf} stroke={ink} strokeWidth={5} />
            <text x={0} y={10} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={56} fill={ink}>SCOTLAND</text>
          </Pop>
          <Sketch shapes={kid(1420, 990, 0.95)} start={2.55} dur={0.75} seed={7} />
          <Pop at={3.05} x={1560} y={760} rotate={8}>
            <circle r={62} fill="#FFFDF6" stroke={red} strokeWidth={7} />
            <text y={22} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={64} fill={red}>14</text>
          </Pop>
        </Scene>

        {/* 2. Not on maths. On character. */}
        <Scene from={bNot - 0.05} to={bSixty - 0.05} enter="whip" drift={0.03}>
          <Sketch shapes={card} start={bNot - 0.05} dur={0.01} pencil={false} boil={false} />
          <text x={960} y={190} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={70} fill={ink}>REPORT CARD · 1950</text>
          <text x={560} y={268} fontFamily="Kalam" fontWeight={700} fontSize={56} fill={ink}>Maths ........................ B+</text>
          <Sketch shapes={cross(540, 210, 760, 80)} start={bNot + 0.05} dur={0.35} seed={9} />
          <Stamp at={bCharacter} x={960} y={380} text="CHARACTER" size={130} rotate={-5} />
          {rows.slice(1).map((y, i) => {
            const at = bCharacter + 0.35 + i * 0.17;
            const label = i === 0 ? 'Stability of moods' : i === 1 ? 'Conscientiousness' : null;
            return (
              <g key={i} opacity={t >= at ? 1 : 0}>
                {label ? (
                  <text x={560} y={y + 80} fontFamily="Kalam" fontWeight={400} fontSize={46} fill={ink}>{label}</text>
                ) : (
                  <Sketch shapes={[squiggle(y + 66, 200 + i * 40)]} start={at} dur={0.15} pencil={false} seed={11 + i} />
                )}
                <rect x={1250} y={y + 30} width={60} height={60} fill="none" stroke={ink} strokeWidth={4} />
                <Sketch shapes={[tick(y + 80)]} start={at + 0.05} dur={0.12} pencil={false} seed={20 + i} />
              </g>
            );
          })}
        </Scene>

        {/* 3a. Sixty-three years later... */}
        <Scene from={bSixty - 0.05} to={bResearchers - 0.05} enter="drop" drift={0.08}>
          <Counter from={bSixty} to={bSixty + 1.0} a={0} b={63} x={960} y={600} size={420} prefix="+" />
          <Hand id="ylater" text="years later" x={960} y={800} size={110} start={bSixty + 0.35} dur={0.6} anchor="middle" color={red} />
        </Scene>

        {/* 3b. ...researchers found that child. Now seventy-seven. */}
        <Scene from={bResearchers - 0.05} to={bAnd - 0.05} enter="whip" drift={0.03}>
          {t < bNow1 ? (
            <>
              {Array.from({length: 11}).map((_, i) => {
                const x = 170 + i * 158;
                const found = i === 7;
                const k = popK(frame, fps, bResearchers + i * 0.05);
                return (
                  <g key={i} transform={`translate(${x} 860) scale(${k * 0.62}) translate(${-x} -860)`}>
                    <Sketch shapes={found ? old(x, 860, 1) : adult(x, 860, 0.82, false)} start={0} dur={0} seed={30 + i} pencil={false} />
                  </g>
                );
              })}
              {(() => {
                const mx = interpolate(t, [bResearchers + 0.2, bChild], [200, 170 + 7 * 158], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
                const my = 700 + 30 * Math.sin(t * 6);
                return (
                  <g>
                    <circle cx={mx} cy={my} r={110} fill="rgba(255,255,255,0.35)" stroke={ink} strokeWidth={12} />
                    <line x1={mx + 78} y1={my + 78} x2={mx + 190} y2={my + 190} stroke={ink} strokeWidth={26} strokeLinecap="round" />
                  </g>
                );
              })()}
              <Sketch shapes={[{type: 'ellipse', cx: 170 + 7 * 158, cy: 760, w: 250, h: 300, o: {stroke: red, strokeWidth: 9}}]} start={bChild} dur={0.4} seed={41} />
              <Hand id="found" text="FOUND." x={960} y={240} size={150} start={bChild} dur={0.4} anchor="middle" color={red} />
            </>
          ) : (
            <>
              {(() => {
                const morph = interpolate(t, [bNow1, bNow1 + 0.35], [0, 1], {extrapolateRight: 'clamp'});
                const squash = 1 + 0.25 * Math.sin(Math.min(1, morph) * Math.PI);
                return (
                  <g transform={`translate(960 930) scale(${1.5 / squash} ${1.5 * squash}) translate(-960 -930)`}>
                    <g opacity={1 - morph}><Sketch shapes={kid(960, 930, 1)} start={0} dur={0} seed={50} pencil={false} /></g>
                    <g opacity={morph}><Sketch shapes={old(960, 930, 1)} start={0} dur={0} seed={51} pencil={false} /></g>
                  </g>
                );
              })()}
              <Pop at={bNow1 + 0.35} x={1400} y={420} rotate={-6}>
                <circle r={140} fill="#FFFDF6" stroke={red} strokeWidth={10} />
                <text y={50} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={150} fill={red}>77</text>
              </Pop>
              <Pop at={bNow1 + 0.1} x={520} y={420} rotate={6}>
                <text textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={90} fill={ink} style={{textDecoration: 'line-through'}}>14</text>
              </Pop>
            </>
          )}
        </Scene>

        {/* 3c. And they compared the two. */}
        <Scene from={bAnd - 0.05} to={bOn2 - 0.05} enter="punch" drift={0.04}>
          <Sketch shapes={[{type: 'rect', x: 230, y: 170, w: 560, h: 650, o: {strokeWidth: 7}}, {type: 'rect', x: 1130, y: 170, w: 560, h: 650, o: {strokeWidth: 7}}]} start={bAnd - 0.05} dur={0.35} seed={60} pencil={false} />
          <Sketch shapes={kid(510, 760, 1.2)} start={bAnd + 0.05} dur={0.45} seed={61} />
          <Sketch shapes={old(1410, 760, 1.2)} start={bAnd + 0.3} dur={0.45} seed={62} />
          <text x={510} y={250} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={64} fill={ink}>AGE 14</text>
          <text x={1410} y={250} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={64} fill={ink}>AGE 77</text>
          <Sketch shapes={[{type: 'path', d: 'M 820 500 C 900 420 1020 420 1100 500', o: {stroke: red, strokeWidth: 9}}, {type: 'path', d: 'M 1100 500 l -40 -8 M 1100 500 l -14 -38', o: {stroke: red, strokeWidth: 9}}]} start={bTwo - 0.2} dur={0.35} seed={63} />
          <Pop at={bTwo + 0.1} x={960} y={620}>
            <text textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={200} fill={red}>?</text>
          </Pop>
        </Scene>

        {/* 4. On all six traits... no significant match. Not one. */}
        <Scene from={bOn2 - 0.05} to={bNow2 - 0.05} enter="whip" drift={0.02}>
          <text x={430} y={200} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={66} fill={ink}>14</text>
          <text x={1490} y={200} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={66} fill={ink}>77</text>
          {linkY.map((y, i) => {
            const at = bOn2 + 0.15 + i * 0.16;
            const snap = bNo + i * 0.17;
            const s = interpolate(t, [snap, snap + 0.25], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.back(2))});
            const broken = t >= snap;
            return (
              <g key={i} opacity={t >= at ? 1 : 0}>
                <circle cx={430} cy={y} r={20} fill={scarf} stroke={ink} strokeWidth={5} />
                <circle cx={1490} cy={y} r={20} fill={scarf} stroke={ink} strokeWidth={5} />
                {!broken ? (
                  <Sketch shapes={[{type: 'line', x1: 455, y1: y, x2: 1465, y2: y, o: {stroke: blue, strokeWidth: 8}}]} start={at} dur={0.2} seed={70 + i} pencil={false} />
                ) : (
                  <>
                    <g transform={`rotate(${s * 24} 455 ${y})`}><line x1={455} y1={y} x2={940} y2={y} stroke={red} strokeWidth={8} strokeLinecap="round" /></g>
                    <g transform={`rotate(${-s * 24} 1465 ${y})`}><line x1={980} y1={y} x2={1465} y2={y} stroke={red} strokeWidth={8} strokeLinecap="round" /></g>
                  </>
                )}
              </g>
            );
          })}
          <Stamp at={bNotOne} x={960} y={540} text="0 / 6" size={260} rotate={-6} />
          {t >= bNotOne + 0.15 ? (
            <text x={960} y={210} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={72} fill={red}>no significant match</text>
          ) : null}
          <text x={1880} y={1050} textAnchor="end" fontFamily="Inter" fontWeight={700} fontSize={22} fill="rgba(38,34,30,0.6)">Simple correlations, 174 people re-rated after 63 years (Harris et al., 2016)</text>
        </Scene>

        {/* 5. Now think about who you are today... here to stay. */}
        <Scene from={bNow2 - 0.05} to={bIn2 - 0.05} enter="slide" drift={0.05}>
          <Sketch shapes={[{type: 'ellipse', cx: 960, cy: 500, w: 560, h: 760, o: {strokeWidth: 12, fill: '#DCE8EE', fillStyle: 'hachure', hachureGap: 22}}]} start={bNow2} dur={0.45} seed={80} />
          <Sketch shapes={adult(960, 800, 1.3)} start={bNow2 + 0.35} dur={0.8} seed={81} />
          <Hand id="you" text="YOU, TODAY" x={960} y={110} size={100} start={bToday - 0.05} dur={0.45} anchor="middle" color={red} />
          <Pop at={bHere} x={1330} y={600} rotate={10}>
            <rect x={-70} y={-30} width={140} height={110} rx={14} fill={scarf} stroke={ink} strokeWidth={7} />
            <path d="M -42 -30 V -70 A 42 42 0 0 1 42 -70 V -30" fill="none" stroke={ink} strokeWidth={14} />
            <circle cx={0} cy={22} r={12} fill={ink} />
          </Pop>
          <Stamp at={bHere + 0.25} x={1500} y={300} text="FINAL VERSION" size={80} rotate={7} />
        </Scene>

        {/* 6a. In a study of nineteen thousand people... */}
        <Scene from={bIn2 - 0.05} to={bEvery - 0.05} enter="punch" drift={0.06}>
          <Counter from={bIn2 + 0.4} to={bEvery - 0.4} a={0} b={19000} x={960} y={250} size={190} suffix="+" />
          <text x={960} y={340} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={64} fill={ink}>people · ages 18 to 68</text>
          {Array.from({length: 26 * 7}).map((_, i) => {
            const c = i % 26, r = Math.floor(i / 26);
            const k = popK(frame, fps, bIn2 + 0.3 + c * 0.05 + r * 0.02, 12);
            return <circle key={i} cx={260 + c * 56} cy={480 + r * 66} r={18 * k} fill={i % 9 === 4 ? scarf : '#8FA9C9'} stroke={ink} strokeWidth={3} />;
          })}
        </Scene>

        {/* 6b. ...every age group made the same bet. That their changing was over. */}
        <Scene from={bEvery - 0.05} to={bThis - 0.05} enter="whip" drift={0.03}>
          <line x1={180} y1={820} x2={1740} y2={820} stroke={ink} strokeWidth={7} />
          {[18, 28, 38, 48, 58, 68].map((age, i) => {
            const x = 300 + i * 250;
            const g1 = interpolate(t, [bEvery + i * 0.12, bEvery + i * 0.12 + 0.35], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.back(1.6))});
            const g2 = interpolate(t, [bSame - 0.3 + i * 0.08, bSame + i * 0.08], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.back(1.6))});
            const h1 = 420 * g1, h2 = 120 * g2;
            return (
              <g key={age}>
                <rect x={x - 80} y={820 - h1} width={72} height={h1} fill="#8FA9C9" stroke={ink} strokeWidth={5} />
                <rect x={x + 8} y={820 - h2} width={72} height={h2} fill={scarf} stroke={ink} strokeWidth={5} />
                <text x={x} y={880} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={50} fill={ink}>{age}</text>
              </g>
            );
          })}
          <rect x={200} y={120} width={44} height={44} fill="#8FA9C9" stroke={ink} strokeWidth={4} />
          <text x={262} y={156} fontFamily="Kalam" fontWeight={700} fontSize={44} fill={ink}>how much I changed (last 10 years)</text>
          <rect x={200} y={186} width={44} height={44} fill={scarf} stroke={ink} strokeWidth={4} />
          <text x={262} y={222} fontFamily="Kalam" fontWeight={700} fontSize={44} fill={ink}>how much I'll change (next 10 years)</text>
          <Stamp at={bOver} x={1260} y={420} text="DONE CHANGING" size={92} rotate={-8} />
          <text x={1880} y={1050} textAnchor="end" fontFamily="Inter" fontWeight={700} fontSize={22} fill="rgba(38,34,30,0.6)">Illustration of the pattern in Quoidbach, Gilbert & Wilson (2013); bars not to scale</text>
        </Scene>

        {/* 7. This is the story of the stranger you will become. */}
        <Scene from={bThis - 0.05} to={duration + 1} enter="drop" drift={0.05}>
          <Sketch shapes={adult(620, 760, 1.25)} start={bThis} dur={0.0} seed={90} pencil={false} />
          <Sketch shapes={[{type: 'line', x1: 960, y1: 160, x2: 960, y2: 780, o: {strokeWidth: 6, roughness: 2}}]} start={bThis} dur={0.3} seed={91} pencil={false} />
          <Sketch shapes={stranger(1300, 760, 1.25)} start={bThis + 0.3} dur={0.9} seed={92} />
          <Pop at={bStranger} x={1300} y={395}>
            <text y={40} textAnchor="middle" fontFamily="Kalam" fontWeight={700} fontSize={110} fill={paper}>?</text>
          </Pop>
          <Hand id="title" text="THE STRANGER YOU WILL BECOME" x={960} y={950} size={92} start={bStranger + 0.1} dur={1.1} anchor="middle" color={red} />
        </Scene>
      </AbsoluteFill>

      <AbsoluteFill style={{background: '#fff', opacity: flash, pointerEvents: 'none'}} />
      <Captions words={words} hideFrom={bStranger + 0.1} />
      <SoundTrack
        duration={duration}
        music={music}
        duck={[bNotOne - 0.05, bNotOne + 0.7]}
        sfx={[
          {at: 0.0, file: 'deep-bass-thump.mp3', vol: 0.7},
          {at: 0.12, file: 'scribble.wav', vol: 0.45},
          {at: 1.1, file: 'scribble.wav', vol: 0.35},
          {at: 1.8, file: 'crisp-mouth-pop.mp3', vol: 0.6},
          {at: 2.55, file: 'scribble_short.wav', vol: 0.35},
          {at: 3.05, file: 'plop-2.mp3', vol: 0.6},
          {at: bNot - 0.08, file: 'fast-cloth-whoosh.mp3', vol: 0.55},
          {at: bNot + 0.05, file: 'scribble_short.wav', vol: 0.55},
          {at: bCharacter, file: 'deep-bass-thump.mp3', vol: 0.8},
          ...[0, 1, 2, 3, 4, 5].map((i) => ({at: bCharacter + 0.4 + i * 0.17, file: 'quick-finger-snap.mp3', vol: 0.35})),
          {at: bSixty - 0.08, file: 'whoosh-for-whip-zoom.mp3', vol: 0.5},
          {at: bSixty + 0.05, file: 'book-page-flip.mp3', vol: 0.5, sync: 0.5},
          {at: bSixty + 1.0, file: 'typewriter-ding.mp3', vol: 0.45},
          {at: bResearchers - 0.08, file: 'air-whoosh.mp3', vol: 0.5, sync: 0.07},
          {at: bChild, file: 'cartoon-pop-up-appearance.mp3', vol: 0.55},
          {at: bNow1, file: 'fast-cloth-whoosh.mp3', vol: 0.45},
          {at: bNow1 + 0.35, file: 'camera-shutter-snap.mp3', vol: 0.5},
          {at: bAnd - 0.08, file: 'fast-cloth-whoosh.mp3', vol: 0.45},
          {at: bTwo + 0.1, file: 'plop-2.mp3', vol: 0.6},
          {at: bOn2 - 0.08, file: 'air-whoosh.mp3', vol: 0.5, sync: 0.07},
          {at: bNotOne, file: 'glassy-tension-riser.mp3', vol: 0.45, sync: 1.684},
          ...[0, 2, 4].map((i) => ({at: bNo + i * 0.17, file: 'glitchy-impact.mp3', vol: 0.3})),
          {at: bNotOne, file: 'cinematic-braam.mp3', vol: 0.85, sync: 0.24},
          {at: bNotOne, file: 'deep-sub-drop.mp3', vol: 0.6},
          {at: bNow2 - 0.12, file: 'vinyl-scratch.mp3', vol: 0.45},
          {at: bToday - 0.05, file: 'crisp-mouth-pop.mp3', vol: 0.5},
          {at: bHere, file: 'camera-shutter-snap.mp3', vol: 0.55},
          {at: bHere + 0.25, file: 'deep-bass-thump.mp3', vol: 0.7},
          {at: bIn2 - 0.08, file: 'fast-cloth-whoosh.mp3', vol: 0.45},
          ...[0, 1, 2, 3].map((i) => ({at: bIn2 + 0.3 + i * 0.35, file: 'plop-2.mp3', vol: 0.3})),
          {at: bEvery - 0.08, file: 'air-whoosh.mp3', vol: 0.45, sync: 0.07},
          {at: bSame, file: 'typewriter-ding.mp3', vol: 0.4},
          {at: bOver, file: 'deep-bass-thump.mp3', vol: 0.8},
          {at: bThis - 0.08, file: 'whoosh-for-whip-zoom.mp3', vol: 0.5},
          {at: bStranger, file: 'cinematic-braam.mp3', vol: 0.75, sync: 0.24},
          {at: bStranger, file: 'short-crash-cymbal.mp3', vol: 0.3},
        ]}
      />
    </AbsoluteFill>
  );
};
