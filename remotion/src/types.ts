/** Props produced by studio/remotion_bridge.py. All times are in seconds. */
export type Keyframe = {
  t: number; // seconds from the start of the shot
  scale?: number;
  x?: number; // pan, in % of frame width (positive = image moves right)
  y?: number; // pan, in % of frame height
};

export type Layer = {
  src: string;
  aspect?: number; // image width / height (from the bridge)
  depth: number;
  opacity?: number;
  // Placement of the cut-out in IMAGE space (applied before parallax), so it stays aligned with
  // its plate in any frame shape: x/y offsets in % of the image, scale about `origin` (% of the image).
  x?: number;
  y?: number;
  scale?: number;
  origin?: string; // CSS transform-origin, default "50% 100%" (feet stay planted)
  drift?: [number, number]; // slow movement in % of frame per second (e.g. a walking figure)
  shadow?: number; // 0..1 soft contact shadow under the figure
};

export type TextStyle = 'title' | 'kicker' | 'label' | 'quote' | 'source' | 'stat';

export type TextItem = {
  text: string;
  style: TextStyle;
  at: number;
  until?: number;
  x?: number; // 0..1 of frame width (anchor = left for align left, centre otherwise)
  y?: number; // 0..1 of frame height
  align?: 'left' | 'center';
  reveal?: 'mask' | 'words' | 'fade';
};

export type Grade = 'none' | 'warm' | 'cool' | 'mono' | 'sepia' | 'faded';

export type Atmosphere = {
  grain?: number; // 0..1
  vignette?: number; // 0..1
  leak?: number; // 0..1 light-leak strength
  dust?: number; // number of foreground dust motes
  pages?: number; // number of tumbling calendar pages flying past
};

export type Ribbon = {
  type: 'ribbon';
  title?: string;
  steps: {at: number; total: number; label: string}[];
};

export type Bars = {
  type: 'bars';
  title?: string;
  unit?: string;
  max: number;
  at: number;
  items: {label: string; value: number; highlight?: boolean}[];
  note?: string;
};

export type Dots = {
  type: 'dots';
  title?: string;
  total: number;
  at: number;
  duration?: number; // seconds for all dots to appear
  counterLabel?: string;
  note?: string;
};

export type Diagram = Ribbon | Bars | Dots;

export type TransitionKind =
  | 'cut' // hard cut (also used for match cuts: plates are framed so the anchors line up)
  | 'fade'
  | 'filmDissolve'
  | 'zoomThrough'
  | 'maskWipe'
  | 'slide'
  | 'wipe'
  | 'iris';

export type Shot = {
  id: string;
  scene: string;
  duration: number;
  kind: 'plate' | 'diagram' | 'color';
  src?: string;
  aspect?: number; // plate image width / height (from the bridge)
  focus?: [number, number]; // image point (0..1) kept as central as the cover crop allows
  layers?: Layer[];
  camera?: Keyframe[];
  blur?: number; // px blur of the plate (e.g. a title card over a defocused plate)
  dim?: number; // 0..1 darkening of the plate
  grade?: Grade;
  tint?: {color: string; strength: number}; // colour wash over the plate (mix-blend: color)
  colors?: [string, string];
  diagram?: Diagram;
  texts?: TextItem[];
  atmosphere?: Atmosphere;
  transitionIn?: {kind: TransitionKind; duration: number; motionBlur?: boolean};
};

export type Subtitle = {start: number; end: number; text: string};

export type Cue = {t: number; kind: 'sentence' | 'beat' | 'hit'; label?: string};

export type DocumentaryProps = {
  fps: number;
  width: number;
  height: number;
  duration: number;
  shots: Shot[];
  subtitles: Subtitle[];
  cues: Cue[];
  watermark?: string;
  fadeOutSeconds?: number;
  frame?: 'landscape' | 'vertical';
};
