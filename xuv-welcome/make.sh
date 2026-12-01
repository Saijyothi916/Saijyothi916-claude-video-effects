set -e
D=$1; cd $D; M=en_US-ryan-high.onnx
say(){ echo "$2" | piper -m $M --length-scale 1.09 --sentence-silence 0.35 -f raw_$1.wav 2>/dev/null
 # deep pitch (-3 semitones, same tempo), bass, warmth, slight robotic flange
 ffmpeg -y -loglevel error -i raw_$1.wav -af "asetrate=22050*0.84,aresample=44100,atempo=1.19,equalizer=f=110:t=q:w=1:g=7,equalizer=f=3000:t=q:w=1:g=2,flanger=delay=1.5:depth=1.2:regen=-30:width=60:speed=0.4,acompressor=threshold=-18dB:ratio=3,volume=1.4" -ar 44100 -ac 2 v_$1.wav; }
say 1 "Well, well... look who's back!"
say 2 "Sravan!"
say 3 "Welcome back, buddy! Your X U V Seven X O is awake, systems are online, and the road is calling! Engine ready... adventure mode activated!"
say 4 "So buckle up, my friend... We've got places to go, and memories to make!"
say 5 "Let's ROLL!"
F="-ar 44100 -ac 2"
# engine idle hum: low pulsing tones + brown rumble
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.5*sin(2*PI*42*t)*(0.75+0.25*sin(2*PI*13*t))+0.25*sin(2*PI*84*t)+0.12*sin(2*PI*126*t)':s=44100:d=40" -f lavfi -i "anoisesrc=c=brown:a=0.5:d=40" -filter_complex "[0][1]amix=2,lowpass=f=260,volume=0.9" $F hum.wav
# startup crank (2.2s): rising starter whine into idle
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.5*sin(2*PI*(30*t+25*t*t))*(0.6+0.4*sin(2*PI*9*t))':s=44100:d=2.2" -f lavfi -i "anoisesrc=c=brown:a=0.6:d=2.2" -filter_complex "[0][1]amix=2,lowpass=f=600,afade=t=in:d=0.3,volume=1.6" $F crank.wav
# radio static bursts
st(){ ffmpeg -y -loglevel error -f lavfi -i "anoisesrc=c=white:a=0.6:d=$2" -af "bandpass=f=2200:width_type=h:w=2600,tremolo=f=23:d=0.8,acrusher=bits=6:mix=0.6,afade=t=in:d=0.05,afade=t=out:st=$(echo "0$2-0.15"|bc -l|sed "s/^\./0./"):d=0.15,volume=0.8" $F $1.wav; }
st static1 1.2; st static2 0.7; st static3 0.5
# final rev VROOOOM: sawtooth sweeping 50->180->90 Hz with distortion
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.6*(2*mod(if(lt(t,1.0),55*t+65*t*t,120*t+60-25*(t-1)*(t-1))\,1)-1)':s=44100:d=2.8" -f lavfi -i "anoisesrc=c=brown:a=0.4:d=2.8" -filter_complex "[0][1]amix=2,lowpass=f=1200,acrusher=bits=8:mix=0.3,equalizer=f=90:t=q:w=1:g=6,afade=t=in:d=0.1,afade=t=out:st=1.8:d=1,volume=1.2" $F rev.wav
# timeline (seconds)
d(){ ffprobe -v error -show_entries format=duration -of csv=p=0 $1; }
t=0; declare -A at
place(){ at[$1]=$2; }
place crank 0; place static1 2.0
c=3.1; place v_1 $c; c=$(echo "$c+$(d v_1.wav)+0.3"|bc)
place static2 $c; c=$(echo "$c+0.75"|bc); place v_2 $c; c=$(echo "$c+$(d v_2.wav)+0.4"|bc)
place v_3 $c; c=$(echo "$c+$(d v_3.wav)+0.5"|bc)
place static3 $(echo "$c-0.3"|bc|sed "s/^\./0./"); place v_4 $c; c=$(echo "$c+$(d v_4.wav)+0.35"|bc)
place v_5 $c; c=$(echo "$c+$(d v_5.wav)+0.05"|bc); place rev $c
END=$(echo "$c+2.9"|bc)
ins=""; fc=""; i=1
for k in crank static1 static2 v_1 v_2 v_3 static3 v_4 v_5 rev; do ins="$ins -i $k.wav"; ms=$(echo "${at[$k]}*1000/1"|bc); fc="$fc[$i]adelay=${ms}|${ms}[a$i];"; i=$((i+1)); done
# hum bed starts after crank, ducks under voice via sidechain
HS=$(echo "2.0*1000/1"|bc)
fc="$fc[0]atrim=0:$END,afade=t=in:d=1,afade=t=out:st=$(echo "$END-1.5"|bc):d=1.5,volume=0.35,adelay=${HS}|${HS}[hum];"
mix=""; for j in $(seq 1 10); do mix="$mix[a$j]"; done
fc="$fc[hum]${mix}amix=inputs=11:normalize=0:duration=longest,atrim=0:$END,alimiter=limit=0.95,loudnorm=I=-14:TP=-1[out]"
ffmpeg -y -loglevel error -i hum.wav $ins -filter_complex "$fc" -map "[out]" -ar 44100 -c:a pcm_s16le xuv_welcome.wav
ffmpeg -y -loglevel error -i xuv_welcome.wav -b:a 192k xuv_welcome.mp3
echo "duration $(d xuv_welcome.wav)"
