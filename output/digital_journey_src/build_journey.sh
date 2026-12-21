#!/bin/bash
# Digital marketing journey reel: 9 clips x 6 s (3 bars at 120 BPM) + 6 s end card, original music.
set -e
S=/tmp/claude-0/s/061906079415/scratchpad
F=/home/user/Saijyothi916-claude-video-effects/fonts
cd $S && mkdir -p seg3
ORDER=(06 11 10 09 08 13 05 12 07)
D=6
CHIP="drawbox=x=60:y=150:w=300:h=64:color=black@0.45:t=fill,drawtext=fontfile=$F/SpaceMono-Bold.ttf:fontsize=30:fontcolor=white:x=84:y=166:text"
ZOOM="scale=w='trunc(1080*(1+0.05*t/$D)/2)*2':h=-2:eval=frame,crop=1080:1920"

i=0
for n in "${ORDER[@]}"; do
  i=$((i+1)); k=$(printf %02d $i)
  VF="fps=30,$ZOOM,setsar=1"
  if [ $i -eq 1 ]; then
    VF="$VF,gblur=sigma=45:enable='lt(t,3.2)',eq=brightness=-0.3:saturation=0.8:enable='lt(t,3.2)'"
    VF="$VF,drawtext=fontfile=$F/SpaceMono-Bold.ttf:fontsize=34:fontcolor=white:x=(w-tw)/2:y=640:text='JYO ANALYTICS':alpha='min(1,t/0.5)':enable='lt(t,3.2)'"
    VF="$VF,drawtext=fontfile=$F/PlayfairDisplay.ttf:fontsize=118:fontcolor=white:x=(w-tw)/2:y=730:text='My Digital':alpha='min(1,max(0,(t-0.3)/0.5))':enable='lt(t,3.2)'"
    VF="$VF,drawtext=fontfile=$F/PlayfairDisplay-Italic.ttf:fontsize=118:fontcolor=0xFFD166:x=(w-tw)/2:y=870:text='Marketing Journey':alpha='min(1,max(0,(t-0.6)/0.5))':enable='lt(t,3.2)'"
    VF="$VF,drawtext=fontfile=$F/Inter.ttf:fontsize=40:fontcolor=white@0.85:x=(w-tw)/2:y=1050:text='9 reels  ·  1 goal  ·  0 giving up':alpha='min(1,max(0,(t-1.0)/0.5))':enable='lt(t,3.2)'"
    VF="$VF,$CHIP='REEL $k / 09':enable='gte(t,3.2)'"
  else
    VF="$VF,fade=t=in:st=0:d=0.18:color=white,$CHIP='REEL $k / 09'"
  fi
  ffmpeg -v error -y -ss 1 -t $D -i src/$n.mp4 -vf "$VF,format=yuv420p" -an -t $D -c:v libx264 -preset fast -crf 18 seg3/$k.mp4
done

# end card from the last frame of the final clip
ffmpeg -v error -y -sseof -0.1 -i seg3/09.mp4 -frames:v 1 -update 1 last.png
EC="gblur=sigma=60,eq=brightness=-0.35:saturation=0.8,fade=t=in:st=0:d=0.25:color=white"
EC="$EC,drawtext=fontfile=$F/PlayfairDisplay.ttf:fontsize=104:fontcolor=white:x=(w-tw)/2:y=700:text='Still learning.':alpha='min(1,max(0,(t-0.3)/0.6))'"
EC="$EC,drawtext=fontfile=$F/PlayfairDisplay-Italic.ttf:fontsize=104:fontcolor=0xFFD166:x=(w-tw)/2:y=830:text='Still growing.':alpha='min(1,max(0,(t-1.0)/0.6))'"
EC="$EC,drawtext=fontfile=$F/Inter.ttf:fontsize=42:fontcolor=white@0.9:x=(w-tw)/2:y=1010:text='This is just the beginning':alpha='min(1,max(0,(t-1.8)/0.6))'"
EC="$EC,drawbox=x=250:y=1150:w=580:h=100:color=0xFFD166@1:t=fill:enable='gte(t,2.6)'"
EC="$EC,drawtext=fontfile=$F/ArchivoBlack-Regular.ttf:fontsize=42:fontcolor=black:x=(w-tw)/2:y=1176:text='Follow Jyo.analytics':enable='gte(t,2.6)'"
ffmpeg -v error -y -loop 1 -t 6 -i last.png -vf "fps=30,$EC,format=yuv420p" -c:v libx264 -preset fast -crf 18 seg3/10.mp4

for f in seg3/*.mp4; do echo "file '$S/$f'"; done > list3.txt
ffmpeg -v error -y -f concat -safe 0 -i list3.txt -c copy journey_video.mp4
# progress bar across the 54 s journey, then music
ffmpeg -v error -y -i journey_video.mp4 -i song.wav -f lavfi -i "color=c=0xFFD166:s=1080x10:r=30" -filter_complex \
 "[0:v][2:v]overlay=x='-W+W*t/54':y=110:shortest=1:enable='lt(t,54)'[v]" \
 -map "[v]" -map 1:a -c:v libx264 -preset medium -crf 20 -c:a aac -b:a 192k -t 60 -movflags +faststart journey_final.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 journey_final.mp4
