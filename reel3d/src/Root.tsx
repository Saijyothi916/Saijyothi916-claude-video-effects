import React from 'react';
import {Composition} from 'remotion';
import {Reel} from './Reel';
export const Root: React.FC = () => <Composition id="Reel3D" component={Reel} durationInFrames={1800} fps={30} width={1080} height={1920} />;
