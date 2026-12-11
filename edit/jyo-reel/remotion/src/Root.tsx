import React from 'react';
import {Composition} from 'remotion';
import {Reel} from './Reel';
import {Cover} from './Cover';
import sections from './sections.json';
export const RemotionRoot: React.FC = () => (
  <>
  <Composition id="JyoReel" component={Reel} durationInFrames={Math.round(sections.end * 30)} fps={30} width={1080} height={1920} />
  <Composition id="Cover" component={Cover} durationInFrames={1} fps={30} width={1080} height={1920} />
  </>
);
