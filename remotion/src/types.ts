/** Props produced by studio/remotion_bridge.py. All times are in seconds. */
export type Keyframe = {
  t: number; // seconds from the start of the shot
  scale?: number;
  x?: number; // pan, in % of frame width (positive = image moves right)
  y?: number; // pan, in % of frame height
};

export type Layer = {src: string; depth: number; opacity?: number};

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
  layers?: Layer[];
  camera?: Keyframe[];
  blur?: number; // px blur of the plate (e.g. a title card over a defocused plate)
  dim?: number; // 0..1 darkening of the plate
  grade?: Grade;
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
};
