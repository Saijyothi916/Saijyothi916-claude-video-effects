import React from 'react';
import {Composition} from 'remotion';
import {Reel} from './Reel';
import {Cover} from './Cover';
export const Root: React.FC = () => (
  <>
  <Composition id="Cover" component={Cover} durationInFrames={1} fps={30} width={1080} height={1920} />
  <Composition id="Reel" component={Reel} durationInFrames={1243} fps={30} width={1080} height={1920} />
  </>
);
