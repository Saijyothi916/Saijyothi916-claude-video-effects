set -e
R=/home/user/Saijyothi916-claude-video-effects
S=/root/.claude/plugins/synced/52f7bbc6-99ac-4723-9941-815f233fecf9_006d56f8-29db-46cb-9d1b-b380fbc32d9c/c1ae3d1a-cbd2-4ee3-be95-a87be163ba1f/skills/it-reelsmaker
cd $R/reel3d && rm -f out/render.mp4 out/render_voice.mov out/master.mp4
npx remotion render Reel3D out/render.mp4 --muted --concurrency=4 --crf=16 --log=error
echo RENDER_OK
# voice on the master clock, padded with silence for the end hold
ffmpeg -v error -y -i out/render.mp4 -i $R/edit/sql-reel/audio/voice_cut.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a pcm_s16le -af apad -shortest out/render_voice.mov
cd $R
python3 $S/scripts/master_audio.py reel3d/out/render_voice.mov -o reel3d/out/master.mp4 --music edit/sql-reel/audio/music.wav --gap 18 --sfx edit/sql-reel/sfx.json
echo MASTER_OK
