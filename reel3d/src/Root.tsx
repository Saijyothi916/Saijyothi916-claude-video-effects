import React from 'react';
import {Composition} from 'remotion';
import {Reel} from './Reel';
import {DURATION} from './data';
import {Cover} from './Cover';
export const Root: React.FC = () => (
  <>
    <Composition id="Cover" component={Cover} durationInFrames={1500} fps={30} width={1080} height={1920} />
    <Composition id="Reel3D" component={Reel} durationInFrames={Math.ceil((DURATION + 1.6) * 30)} fps={30} width={1080} height={1920} />
  </>
);
