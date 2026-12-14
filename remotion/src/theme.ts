// "Lantern of Memory" identity (mirrors image_manifest.json -> identity.palette)
export const palette = {
  amber: '#E8A33D',
  ember: '#B5532E',
  parchment: '#F2E6CF',
  slate: '#5B6B7A',
  fog: '#A9B4BE',
  ink: '#0E1116',
};

export const fonts = {
  display: 'InterDisplay',
  text: 'Inter',
};

// Shared easing curves: cinematic moves start and settle gently.
export const curves = {
  camera: [0.45, 0, 0.2, 1] as const, // slow in, long settle
  reveal: [0.16, 1, 0.3, 1] as const, // fast start, soft landing
  exit: [0.7, 0, 0.84, 0] as const,
};
