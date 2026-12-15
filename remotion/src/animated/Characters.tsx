// Characters drawn in code (owned artwork): simple, expressive figures that keep the
// channel's yellow-scarf motif. Each returns rough.js shapes for <Sketch>.
import type {Shape} from './Sketch';
import {ink, scarf, red} from './Sketch';

const sc = {stroke: ink, fill: scarf, fillStyle: 'hachure' as const, hachureGap: 7, strokeWidth: 4};

/** A fourteen-year-old: standing at (x, y = feet), height ~ 300 * s. */
export function kid(x: number, y: number, s = 1): Shape[] {
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [
    {type: 'circle', cx: x, cy: y - 230 * s, r: 42 * s, o: {strokeWidth: 5}},
    {type: 'path', d: `M ${P(-40, -245)} Q ${P(-20, -290)} ${P(10, -272)} Q ${P(30, -292)} ${P(42, -240)}`, o: {strokeWidth: 5}},
    {type: 'circle', cx: x - 14 * s, cy: y - 232 * s, r: 4 * s, o: {fill: ink, fillStyle: 'solid', strokeWidth: 2}},
    {type: 'circle', cx: x + 14 * s, cy: y - 232 * s, r: 4 * s, o: {fill: ink, fillStyle: 'solid', strokeWidth: 2}},
    {type: 'path', d: `M ${P(-14, -212)} Q ${P(0, -200)} ${P(14, -212)}`, o: {strokeWidth: 4}},
    {type: 'path', d: `M ${P(0, -188)} L ${P(0, -80)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -165)} L ${P(-48, -110)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -165)} L ${P(48, -110)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -80)} L ${P(-34, 0)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -80)} L ${P(34, 0)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-30, -192)} L ${P(30, -192)} L ${P(26, -172)} L ${P(-28, -174)} Z`, o: sc},
    {type: 'path', d: `M ${P(16, -176)} L ${P(30, -120)} L ${P(14, -122)} L ${P(6, -174)} Z`, o: sc},
  ];
}

/** The same person at seventy-seven: stooped, with glasses and a cane. */
export function old(x: number, y: number, s = 1): Shape[] {
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [
    {type: 'circle', cx: x + 18 * s, cy: y - 215 * s, r: 42 * s, o: {strokeWidth: 5}},
    {type: 'path', d: `M ${P(-22, -230)} Q ${P(-34, -262)} ${P(-10, -258)} M ${P(46, -232)} Q ${P(66, -258)} ${P(44, -262)}`, o: {strokeWidth: 4}},
    {type: 'circle', cx: x + 4 * s, cy: y - 216 * s, r: 11 * s, o: {strokeWidth: 3}},
    {type: 'circle', cx: x + 32 * s, cy: y - 216 * s, r: 11 * s, o: {strokeWidth: 3}},
    {type: 'path', d: `M ${P(15, -216)} L ${P(21, -216)}`, o: {strokeWidth: 3}},
    {type: 'path', d: `M ${P(6, -192)} Q ${P(18, -186)} ${P(30, -192)}`, o: {strokeWidth: 4}},
    {type: 'path', d: `M ${P(6, -173)} Q ${P(-14, -130)} ${P(-6, -80)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -150)} L ${P(52, -112)} L ${P(60, -110)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-2, -150)} L ${P(-40, -104)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-6, -80)} L ${P(-36, 0)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-6, -80)} L ${P(26, 0)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(60, -112)} L ${P(66, 0)} M ${P(60, -112)} Q ${P(64, -132)} ${P(80, -124)}`, o: {strokeWidth: 6, stroke: '#7A5230'}},
    {type: 'path', d: `M ${P(-18, -180)} L ${P(34, -176)} L ${P(30, -158)} L ${P(-20, -162)} Z`, o: sc},
    {type: 'path', d: `M ${P(-10, -164)} L ${P(-24, -112)} L ${P(-8, -114)} L ${P(2, -162)} Z`, o: sc},
  ];
}

/** A teacher pointing at a board on her left. */
export function teacher(x: number, y: number, s = 1): Shape[] {
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [
    {type: 'circle', cx: x, cy: y - 300 * s, r: 40 * s, o: {strokeWidth: 5}},
    {type: 'circle', cx: x + 4 * s, cy: y - 352 * s, r: 18 * s, o: {strokeWidth: 4, fill: ink, fillStyle: 'hachure', hachureGap: 5}},
    {type: 'circle', cx: x - 14 * s, cy: y - 302 * s, r: 10 * s, o: {strokeWidth: 3}},
    {type: 'circle', cx: x + 14 * s, cy: y - 302 * s, r: 10 * s, o: {strokeWidth: 3}},
    {type: 'path', d: `M ${P(-12, -278)} L ${P(12, -278)}`, o: {strokeWidth: 4}},
    {type: 'path', d: `M ${P(0, -260)} L ${P(0, -120)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-50, -120)} L ${P(50, -120)} L ${P(30, -230)} L ${P(-30, -230)} Z`, o: {strokeWidth: 5, fill: '#8FA9C9', fillStyle: 'hachure', hachureGap: 10}},
    {type: 'path', d: `M ${P(0, -230)} L ${P(-70, -270)} L ${P(-190, -330)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -230)} L ${P(40, -170)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(-20, -120)} L ${P(-26, 0)} M ${P(20, -120)} L ${P(26, 0)}`, o: {strokeWidth: 6}},
  ];
}

/** An adult viewer ("you"), arms down, wearing the scarf. */
export function adult(x: number, y: number, s = 1, withScarf = true): Shape[] {
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  const body: Shape[] = [
    {type: 'circle', cx: x, cy: y - 300 * s, r: 44 * s, o: {strokeWidth: 5}},
    {type: 'path', d: `M ${P(-44, -310)} Q ${P(-30, -360)} ${P(0, -346)} Q ${P(36, -362)} ${P(44, -306)}`, o: {strokeWidth: 5}},
    {type: 'circle', cx: x - 15 * s, cy: y - 302 * s, r: 4 * s, o: {fill: ink, fillStyle: 'solid', strokeWidth: 2}},
    {type: 'circle', cx: x + 15 * s, cy: y - 302 * s, r: 4 * s, o: {fill: ink, fillStyle: 'solid', strokeWidth: 2}},
    {type: 'path', d: `M ${P(-14, -280)} Q ${P(0, -270)} ${P(14, -280)}`, o: {strokeWidth: 4}},
    {type: 'path', d: `M ${P(0, -256)} L ${P(0, -110)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -230)} L ${P(-46, -140)} M ${P(0, -230)} L ${P(46, -140)}`, o: {strokeWidth: 6}},
    {type: 'path', d: `M ${P(0, -110)} L ${P(-38, 0)} M ${P(0, -110)} L ${P(38, 0)}`, o: {strokeWidth: 6}},
  ];
  if (!withScarf) return body;
  return [
    ...body,
    {type: 'path', d: `M ${P(-34, -262)} L ${P(34, -262)} L ${P(30, -240)} L ${P(-32, -242)} Z`, o: sc},
    {type: 'path', d: `M ${P(18, -244)} L ${P(34, -180)} L ${P(16, -182)} L ${P(8, -242)} Z`, o: sc},
  ];
}

/** The stranger: the same outline, filled dark, no face. */
export function stranger(x: number, y: number, s = 1): Shape[] {
  const dark = {fill: ink, fillStyle: 'solid' as const, strokeWidth: 6};
  const P = (dx: number, dy: number) => `${x + dx * s} ${y + dy * s}`;
  return [
    {type: 'circle', cx: x, cy: y - 300 * s, r: 46 * s, o: dark},
    {type: 'path', d: `M ${P(-40, -250)} L ${P(40, -250)} L ${P(52, -110)} L ${P(-52, -110)} Z`, o: dark},
    {type: 'path', d: `M ${P(-20, -110)} L ${P(-38, 0)} M ${P(20, -110)} L ${P(38, 0)}`, o: {strokeWidth: 9}},
    {type: 'path', d: `M ${P(-36, -262)} L ${P(36, -262)} L ${P(32, -240)} L ${P(-34, -242)} Z`, o: sc},
  ];
}

export const cross = (x: number, y: number, w: number, h: number): Shape[] => [
  {type: 'path', d: `M ${x} ${y} L ${x + w} ${y + h}`, o: {stroke: red, strokeWidth: 9, roughness: 1.6}},
  {type: 'path', d: `M ${x + w} ${y} L ${x} ${y + h}`, o: {stroke: red, strokeWidth: 9, roughness: 1.6}},
];
