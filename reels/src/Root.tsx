import { Composition } from "remotion";
import { KIT_FPS, ReelCover, ReelKit, reelCoverDefaults, reelKitDefaults, reelKitMetadata } from "./ReelKit";
import { GEN } from "./gen/registry";
import { SqlReel } from "./SqlReel";
import { JoinReel } from "./JoinReel";
import { FullJoinReel } from "./FullJoinReel";
import { SelfJoinReel } from "./SelfJoinReel";
import { CheatReel1, CheatReel2 } from "./CheatReel";
import { CheatThumb1, CheatThumb2 } from "./CheatThumb";

// Created by kit.py new. The kit (src/ReelKit.tsx, src/kit/) is updated by kit.py update; this file is yours.
export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* The template for any brand: the data comes as props (visual_plan.py export --props):
          npx remotion render ReelKit out/<name>.mp4 --props=edit/<id>/reelkit-props.json */}
      <Composition
        id="ReelKit"
        component={ReelKit}
        durationInFrames={90}
        fps={KIT_FPS}
        width={1080}
        height={1920}
        defaultProps={reelKitDefaults}
        calculateMetadata={reelKitMetadata}
      />
      {/* The cover (a still): a video frame + the hook, same props as ReelKit:
          npx remotion still ReelCover edit/<id>/cover.png --props=edit/<id>/reelkit-props.json */}
      <Composition id="ReelCover" component={ReelCover} durationInFrames={1} fps={KIT_FPS} width={1080} height={1920}
        defaultProps={reelCoverDefaults} />
      <Composition id="SqlReel" component={SqlReel} durationInFrames={1755} fps={30} width={1080} height={1920} />
      <Composition id="JoinReel" component={JoinReel} durationInFrames={1728} fps={30} width={1080} height={1920} />
      <Composition id="FullJoinReel" component={FullJoinReel} durationInFrames={1657} fps={30} width={1080} height={1920} />
      <Composition id="SelfJoinReel" component={SelfJoinReel} durationInFrames={1605} fps={30} width={1080} height={1920} />
      <Composition id="CheatReel1" component={CheatReel1} durationInFrames={1245} fps={30} width={1080} height={1920} />
      <Composition id="CheatReel2" component={CheatReel2} durationInFrames={1018} fps={30} width={1080} height={1920} />
      <Composition id="CheatThumb1" component={CheatThumb1} durationInFrames={1} fps={30} width={1080} height={1920} />
      <Composition id="CheatThumb2" component={CheatThumb2} durationInFrames={1} fps={30} width={1080} height={1920} />
      {/* Code scenes for B-roll (codescene.py scaffold / render) */}
      {GEN.map((g) => (
        <Composition key={g.id} id={g.id} component={g.component} durationInFrames={g.durationInFrames} fps={30} width={1080} height={1920} />
      ))}
    </>
  );
};
