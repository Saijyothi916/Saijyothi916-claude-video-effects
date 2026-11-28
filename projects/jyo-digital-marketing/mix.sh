#!/usr/bin/env bash
# usage: bash mix.sh original.mp4 video_noaudio.mp4 music.wav sfx.wav out.mp4
set -e
ffmpeg -v error -y -i "$2" -i "$1" -i "$3" -i "$4" -filter_complex \
 "[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=44100,asplit=2[v][vs];\
[2:a]volume=0.16[m];[m][vs]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=350[md];\
[v][md][3:a]amix=inputs=3:normalize=0,alimiter=limit=0.93[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -ar 44100 -shortest -movflags +faststart "$5"
echo "done $5"
