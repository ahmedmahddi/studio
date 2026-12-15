// Storyboard for "You Won the Lottery. Now What?": one finished frame per beat (frame N = panel N),
// drawn with the animated-style primitives, for review before narration and the full build.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Sketch, ink, paper, red, scarf, blue} from './Sketch';
import type {Shape} from './Sketch';
import {adult, cross} from './Characters';
import {Fonts, Paper, StampStatic} from './Common';

const K = (p: Omit<React.SVGProps<SVGTextElement>, 'ref'> & {children: React.ReactNode}) => (
  <text fontFamily="Kalam" fontWeight={700} fill={ink} {...p} />
);
const D = ({shapes, seed = 1}: {shapes: Shape[]; seed?: number}) => <Sketch shapes={shapes} start={0} dur={0} seed={seed} pencil={false} boil={false} />;

/** The character with arms up (cheering). */
function cheer(x: number, y: number, s = 1): Shape[] {
  const base = adult(x, y, s).filter((_, i) => i !== 6); // drop arms-down
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [...base, {type: 'path', d: `M ${P(0, -230)} L ${P(-70, -330)} M ${P(0, -230)} L ${P(70, -330)}`, o: {strokeWidth: 6}}];
}
/** The character with a flat expression (mouth line). */
function flat(x: number, y: number, s = 1): Shape[] {
  const base = adult(x, y, s).filter((_, i) => i !== 4);
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [...base, {type: 'path', d: `M ${P(-14, -278)} L ${P(14, -278)}`, o: {strokeWidth: 4}}];
}
const small = (x: number, y: number, money: boolean, i: number): Shape[] => {
  const s = 0.42;
  const fig = adult(x, y, s, false);
  return money ? [...fig, {type: 'circle', cx: x + 26, cy: y - 70, r: 14, o: {stroke: '#2E7D32', strokeWidth: 3, fill: '#A5D6A7', fillStyle: 'solid'}}] : fig;
};
const confetti = (n: number): Shape[] =>
  Array.from({length: n}).map((_, i) => {
    const a = (i / n) * Math.PI * 2;
    const r = 260 + (i % 3) * 90;
    const x = 960 + Math.cos(a) * r * 1.5, y = 430 + Math.sin(a) * r * 0.9;
    return {type: 'rect', x, y, w: 26, h: 14, o: {fill: [scarf, red, blue][i % 3], fillStyle: 'solid', strokeWidth: 2}} as Shape;
  });
/** A drawn face: big grin or a mild smile. */
const face = (x: number, y: number, r: number, grin: boolean): Shape[] => [
  {type: 'circle', cx: x, cy: y, r, o: {strokeWidth: 8, fill: scarf, fillStyle: 'hachure', hachureGap: 10}},
  {type: 'circle', cx: x - r * 0.35, cy: y - r * 0.25, r: r * 0.08, o: {fill: ink, fillStyle: 'solid', strokeWidth: 3}},
  {type: 'circle', cx: x + r * 0.35, cy: y - r * 0.25, r: r * 0.08, o: {fill: ink, fillStyle: 'solid', strokeWidth: 3}},
  grin
    ? {type: 'path', d: `M ${x - r * 0.55} ${y + r * 0.1} Q ${x} ${y + r * 0.95} ${x + r * 0.55} ${y + r * 0.1} Z`, o: {strokeWidth: 7, fill: '#FFFFFF', fillStyle: 'solid'}}
    : {type: 'path', d: `M ${x - r * 0.4} ${y + r * 0.3} Q ${x} ${y + r * 0.55} ${x + r * 0.4} ${y + r * 0.3}`, o: {strokeWidth: 6}},
];
const chart = (x0: number, y0: number, w: number, h: number): Shape[] => [
  {type: 'line', x1: x0, y1: y0, x2: x0, y2: y0 + h, o: {strokeWidth: 6}},
  {type: 'line', x1: x0, y1: y0 + h, x2: x0 + w, y2: y0 + h, o: {strokeWidth: 6}},
];

type Panel = {time: string; line: string; key: string[]; art: React.ReactNode};

const PANELS: Panel[] = [
  {time: '0:00', line: 'You just won the lottery.', key: ['won'], art: (
    <>
      <D shapes={confetti(30)} seed={2} />
      <g transform="rotate(-8 960 330)">
        <D shapes={[{type: 'rect', x: 640, y: 210, w: 640, h: 250, o: {strokeWidth: 8, fill: '#FFF3C4', fillStyle: 'solid'}}, {type: 'line', x1: 1120, y1: 210, x2: 1120, y2: 460, o: {strokeWidth: 4}}]} seed={3} />
        <K x={880} y={310} fontSize={60} textAnchor="middle">LOTTERY</K>
        <K x={880} y={400} fontSize={78} textAnchor="middle" fill={red}>WINNER</K>
        <K x={1200} y={350} fontSize={56} textAnchor="middle">★</K>
      </g>
      <D shapes={cheer(960, 860, 0.95)} seed={4} />
    </>
  )},
  {time: '0:01.5', line: 'Millions.', key: ['Millions.'], art: (
    <>
      <D shapes={confetti(30)} seed={5} />
      <K x={960} y={420} fontSize={210} textAnchor="middle" fill="#2E7D32">$10,000,000</K>
      <D shapes={cheer(960, 860, 0.8)} seed={6} />
    </>
  )},
  {time: '0:03', line: "A famous study says a year from now, you'll be no happier.", key: ['no', 'happier.'], art: (
    <>
      <D shapes={[{type: 'rect', x: 1180, y: 180, w: 360, h: 380, o: {strokeWidth: 8, fill: '#FFFDF6', fillStyle: 'solid'}}, {type: 'rect', x: 1180, y: 180, w: 360, h: 90, o: {strokeWidth: 8, fill: red, fillStyle: 'solid'}}]} seed={7} />
      <K x={1360} y={245} fontSize={52} textAnchor="middle" fill={paper}>1 YEAR LATER</K>
      <K x={1360} y={460} fontSize={170} textAnchor="middle">365</K>
      <D shapes={flat(620, 860, 1.1)} seed={8} />
      <StampStatic x={1050} y={700} text="MYTH?" size={150} rotate={-10} />
    </>
  )},
  {time: '0:08', line: 'But in 2020, economists checked. With real winners. For up to 22 years.', key: ['2020,', '22'], art: (
    <>
      <D shapes={[{type: 'rect', x: 560, y: 220, w: 800, h: 520, o: {strokeWidth: 8, fill: '#E9C98B', fillStyle: 'hachure', hachureGap: 14}}, {type: 'rect', x: 560, y: 170, w: 300, h: 70, o: {strokeWidth: 8, fill: '#E9C98B', fillStyle: 'solid'}}]} seed={9} />
      <K x={960} y={440} fontSize={110} textAnchor="middle">REAL WINNERS</K>
      <K x={960} y={600} fontSize={150} textAnchor="middle" fill={red}>22 YEARS</K>
      <circle cx={1460} cy={300} r={110} fill="rgba(255,255,255,0.4)" stroke={ink} strokeWidth={12} />
      <line x1={1540} y1={380} x2={1650} y2={490} stroke={ink} strokeWidth={26} strokeLinecap="round" />
    </>
  )},
  {time: '0:17', line: 'And what they found flips the whole story.', key: ['flips'], art: (
    <>
      <g transform="rotate(12 960 420)"><D shapes={[{type: 'rect', x: 640, y: 290, w: 640, h: 250, o: {strokeWidth: 8, fill: '#FFF3C4', fillStyle: 'solid'}}]} seed={10} /></g>
      <path d="M 520 300 C 480 160 700 90 800 180" fill="none" stroke={red} strokeWidth={10} />
      <path d="M 800 180 l -10 -44 M 800 180 l -44 6" stroke={red} strokeWidth={10} />
      <K x={1500} y={560} fontSize={330} textAnchor="middle" fill={red}>?</K>
    </>
  )},
  {time: '0:21', line: 'The myth starts in 1978. Twenty-two lottery winners. Twenty-two ordinary people.', key: ['1978.'], art: (
    <>
      <D shapes={[{type: 'rect', x: 660, y: 70, w: 600, h: 200, o: {strokeWidth: 8, fill: '#2F4B3F', fillStyle: 'solid'}}]} seed={11} />
      <K x={960} y={215} fontSize={140} textAnchor="middle" fill="#F4F1E8">1978</K>
      {Array.from({length: 22}).map((_, i) => <D key={i} shapes={small(150 + (i % 11) * 58, 610 + Math.floor(i / 11) * 200, true, i)} seed={20 + i} />)}
      {Array.from({length: 22}).map((_, i) => <D key={`c${i}`} shapes={small(1140 + (i % 11) * 58, 610 + Math.floor(i / 11) * 200, false, i)} seed={50 + i} />)}
      <K x={440} y={400} fontSize={56} textAnchor="middle">22 winners</K>
      <K x={1430} y={400} fontSize={56} textAnchor="middle">22 others</K>
      <K x={960} y={620} fontSize={90} textAnchor="middle" fill={red}>vs</K>
    </>
  )},
  {time: '0:33', line: "The winners weren't happier. Ordinary pleasures gave them less joy.", key: ["weren't", 'happier.'], art: (
    <>
      <D shapes={chart(560, 200, 800, 520)} seed={12} />
      <D shapes={[{type: 'rect', x: 680, y: 330, w: 220, h: 390, o: {fill: scarf, fillStyle: 'hachure', strokeWidth: 6}}, {type: 'rect', x: 1020, y: 330, w: 220, h: 390, o: {fill: '#8FA9C9', fillStyle: 'hachure', strokeWidth: 6}}]} seed={13} />
      <K x={790} y={300} fontSize={56} textAnchor="middle">winners</K>
      <K x={1130} y={300} fontSize={56} textAnchor="middle">others</K>
      <K x={960} y={175} fontSize={70} textAnchor="middle" fill={red}>= same happiness</K>
      <g opacity={0.35}><K x={300} y={420} fontSize={110} textAnchor="middle">☕</K><K x={300} y={560} fontSize={110} textAnchor="middle">☀</K><K x={300} y={700} fontSize={110} textAnchor="middle">♫</K></g>
    </>
  )},
  {time: '0:42', line: "Money can't buy happiness. You'll get used to anything. It spread everywhere.", key: ['everywhere.'], art: (
    <>
      {[[300, 260, -8], [960, 200, 4], [1600, 280, -4], [480, 560, 6], [1420, 580, -6], [960, 480, -2]].map(([x, y, r], i) => (
        <g key={i} transform={`rotate(${r} ${x} ${y})`}>
          <D shapes={[{type: 'rect', x: x - 230, y: y - 90, w: 460, h: 160, o: {strokeWidth: 6, fill: '#FFFDF6', fillStyle: 'solid'}}, {type: 'path', d: `M ${x - 120} ${y + 70} l -30 50 l 70 -50`, o: {strokeWidth: 6}}]} seed={60 + i} />
          <K x={x} y={y - 15} fontSize={40} textAnchor="middle">"Money can't buy</K>
          <K x={x} y={y + 40} fontSize={40} textAnchor="middle">happiness."</K>
        </g>
      ))}
    </>
  )},
  {time: '0:52', line: 'But look closer. Twenty-two winners. One snapshot in time.', key: ['closer.', 'One'], art: (
    <>
      <K x={960} y={600} fontSize={460} textAnchor="middle" fill={red}>22</K>
      <D shapes={[{type: 'circle', cx: 960, cy: 450, r: 330, o: {strokeWidth: 12}}]} seed={14} />
      <K x={1500} y={240} fontSize={80} textAnchor="middle">just 22?</K>
      <D shapes={[{type: 'rect', x: 1430, y: 560, w: 200, h: 130, o: {strokeWidth: 7, fill: '#CFD8DC', fillStyle: 'solid'}}, {type: 'circle', cx: 1530, cy: 625, r: 40, o: {strokeWidth: 7}}]} seed={15} />
    </>
  )},
  {time: '0:58', line: 'Now, Sweden. Large-prize winners, compared with matched players who did not win.', key: ['Sweden.'], art: (
    <>
      {Array.from({length: 6}).map((_, i) => <D key={i} shapes={[...adult(260 + i * 130, 620, 0.6, i === 2), {type: 'ellipse', cx: 300 + i * 130, cy: 545, w: 50, h: 60, o: {fill: '#A5D6A7', fillStyle: 'solid', stroke: '#2E7D32', strokeWidth: 4}}]} seed={70 + i} />)}
      {Array.from({length: 6}).map((_, i) => <D key={`o${i}`} shapes={adult(1110 + i * 130, 620, 0.6, false)} seed={80 + i} />)}
      <K x={580} y={260} fontSize={70} textAnchor="middle" fill="#2E7D32">big winners</K>
      <K x={1430} y={260} fontSize={70} textAnchor="middle">matched players</K>
      <line x1={960} y1={200} x2={960} y2={700} stroke={ink} strokeWidth={6} strokeDasharray="16 14" />
    </>
  )},
  {time: '1:07', line: 'Up to twenty-two years later, the big winners were more satisfied with their lives.', key: ['more', 'satisfied'], art: (
    <>
      <D shapes={chart(300, 160, 1300, 560)} seed={16} />
      <D shapes={[{type: 'path', d: 'M 300 560 C 600 420 900 400 1600 380', o: {stroke: '#2E7D32', strokeWidth: 10}}, {type: 'path', d: 'M 300 560 C 600 560 1000 555 1600 560', o: {stroke: '#7F8C8D', strokeWidth: 10}}]} seed={17} />
      <K x={1620} y={360} fontSize={52}>winners</K>
      <K x={1620} y={575} fontSize={52}>others</K>
      <K x={950} y={790} fontSize={52} textAnchor="middle">years after the win: 5 … 10 … 22</K>
      <K x={250} y={150} fontSize={44}>life satisfaction</K>
      <StampStatic x={1050} y={250} text="NOT FADING" size={90} rotate={-6} />
    </>
  )},
  {time: '1:20', line: 'But their day-to-day happiness, their mood, changed much less.', key: ['much', 'less.'], art: (
    <>
      {([[600, 'LIFE SATISFACTION', 150], [1320, 'MOOD', 100]] as [number, string, number][]).map(([x, label, th], i) => (
        <g key={i}>
          <D shapes={[{type: 'path', d: `M ${x - 260} 600 A 260 260 0 0 1 ${x + 260} 600`, o: {strokeWidth: 10}}]} seed={90 + i} />
          <line x1={x} y1={600} x2={x - 220 * Math.cos((th * Math.PI) / 180)} y2={600 - 220 * Math.sin((th * Math.PI) / 180)} stroke={red} strokeWidth={12} strokeLinecap="round" />
          <line x1={x} y1={600} x2={x} y2={380} stroke="#9E9E9E" strokeWidth={10} strokeLinecap="round" strokeDasharray="14 12" />
          <circle cx={x} cy={600} r={18} fill={ink} />
          <K x={x} y={700} fontSize={56} textAnchor="middle">{label}</K>
        </g>
      ))}
      <K x={600} y={250} fontSize={72} textAnchor="middle" fill="#2E7D32">big jump</K>
      <K x={1320} y={250} fontSize={72} textAnchor="middle">small change</K>
      <K x={960} y={800} fontSize={44} textAnchor="middle" fill="#7F8C8D">grey = before the win · red = after</K>
    </>
  )},
  {time: '1:28', line: 'Satisfaction is how your life looks when you step back. Happiness is how today feels.', key: ['step', 'back.', 'today'], art: (
    <>
      <D shapes={[{type: 'rect', x: 180, y: 150, w: 560, h: 420, o: {strokeWidth: 12, fill: '#DCE8EE', fillStyle: 'hachure', hachureGap: 18}}]} seed={18} />
      <D shapes={[{type: 'path', d: 'M 220 520 L 380 340 L 480 450 L 560 360 L 700 520', o: {strokeWidth: 6}}, {type: 'circle', cx: 620, cy: 240, r: 40, o: {fill: scarf, fillStyle: 'solid', strokeWidth: 5}}]} seed={19} />
      <D shapes={adult(860, 860, 0.9)} seed={21} />
      <K x={460} y={650} fontSize={56} textAnchor="middle">my life (judged)</K>
      <D shapes={[{type: 'circle', cx: 1460, cy: 520, r: 300, o: {strokeWidth: 8, fill: '#FFF3C4', fillStyle: 'solid'}}]} seed={22} />
      <D shapes={adult(1460, 760, 0.9)} seed={23} />
      <K x={1460} y={180} fontSize={56} textAnchor="middle">today (felt)</K>
    </>
  )},
  {time: '1:42', line: 'So the myth was wrong. But so was the dream.', key: ['myth', 'dream.'], art: (
    <>
      <K x={560} y={520} fontSize={190} textAnchor="middle">MYTH</K>
      <K x={1360} y={520} fontSize={190} textAnchor="middle">DREAM</K>
      <D shapes={[...cross(330, 340, 460, 230), ...cross(1100, 340, 520, 230)]} seed={24} />
    </>
  )},
  {time: '1:47', line: 'We overestimate how strong, and how long, our future feelings will be.', key: ['overestimate'], art: (
    <>
      <D shapes={[{type: 'circle', cx: 620, cy: 420, r: 260, o: {strokeWidth: 10, fill: '#D1C4E9', fillStyle: 'hachure', hachureGap: 16}}, {type: 'rect', x: 460, y: 680, w: 320, h: 70, o: {strokeWidth: 8, fill: '#7A5230', fillStyle: 'solid'}}]} seed={25} />
      <D shapes={face(620, 420, 150, true)} seed={28} />
      <K x={620} y={830} fontSize={56} textAnchor="middle">what we imagine</K>
      <D shapes={face(1380, 460, 70, false)} seed={29} />
      <K x={1380} y={830} fontSize={56} textAnchor="middle">what we feel</K>
      <StampStatic x={1380} y={240} text="IMPACT BIAS" size={80} rotate={5} />
    </>
  )},
  {time: '2:08', line: "So what will actually make you happy? That's the next story.", key: ['happy?'], art: (
    <>
      <D shapes={[{type: 'path', d: 'M 960 900 L 960 620 L 560 260 M 960 620 L 1360 260', o: {strokeWidth: 40, stroke: '#C9B79C'}}]} seed={26} />
      <D shapes={adult(960, 880, 0.9)} seed={27} />
      <K x={500} y={220} fontSize={70} textAnchor="middle">money?</K>
      <K x={1420} y={220} fontSize={70} textAnchor="middle">something else?</K>
    </>
  )},
];

export const LOTTERY_PANELS = PANELS.length;

const Caption: React.FC<{line: string; keys: string[]}> = ({line, keys}) => (
  <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 56}}>
    <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 14, maxWidth: 1700}}>
      {line.split(' ').map((w, i) => {
        const k = keys.includes(w);
        return (
          <span key={i} style={{fontFamily: 'InterDisplay', fontWeight: 700, fontSize: 52, padding: '0 12px 4px', borderRadius: 12, border: `4px solid ${ink}`, boxShadow: '0 5px 0 rgba(38,34,30,0.85)', background: k ? scarf : 'rgba(255,253,246,0.9)', color: k ? red : ink}}>
            {w}
          </span>
        );
      })}
    </div>
  </AbsoluteFill>
);

export const LotteryBoard: React.FC = () => {
  const frame = useCurrentFrame();
  const p = PANELS[Math.min(frame, PANELS.length - 1)];
  return (
    <AbsoluteFill>
      <Fonts />
      <Paper />
      <AbsoluteFill>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">{p.art}</svg>
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 30, top: 24, fontFamily: 'InterDisplay', fontWeight: 700, fontSize: 40, color: paper, background: ink, padding: '4px 16px', borderRadius: 10}}>
        {String(frame + 1).padStart(2, '0')} · {p.time}
      </div>
      <Caption line={p.line} keys={p.key} />
    </AbsoluteFill>
  );
};
