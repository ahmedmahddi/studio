import React, {useEffect, useState} from 'react';
import {continueRender, delayRender, staticFile} from 'remotion';

const FACES: [string, string, string][] = [
  ['Inter', 'fonts/Inter-SemiBold.otf', '600'],
  ['Inter', 'fonts/Inter-Bold.otf', '700'],
  ['InterDisplay', 'fonts/InterDisplay-Bold.otf', '700'],
];

/** Loads the bundled OFL Inter fonts before the first frame is captured. */
export const Fonts: React.FC = () => {
  const [handle] = useState(() => delayRender('Loading fonts'));
  useEffect(() => {
    Promise.all(
      FACES.map(([family, file, weight]) => {
        const face = new FontFace(family, `url(${staticFile(file)})`, {weight});
        return face.load().then((f) => (document.fonts as unknown as {add: (f: FontFace) => void}).add(f));
      }),
    )
      .then(() => continueRender(handle))
      .catch((err) => {
        console.error(err);
        continueRender(handle);
      });
  }, [handle]);
  return null;
};
