set -e
D=$1; cd $D; M=en_US-ryan-high.onnx
say(){ echo "$2" | piper -m $M --length-scale 1.0 --sentence-silence 0.25 -f raw_$1.wav 2>/dev/null
 # giant robot commander: -8 semitones, ring-modulated metal layer, sub-octave growl, grit, steel-chamber echo
 ffmpeg -y -loglevel error -i raw_$1.wav -f lavfi -i "sine=f=55:r=22050" -filter_complex "[0]asetrate=22050*0.63,aresample=22050,atempo=1.587,asplit=3[d][r][o];[r][1]amultiply,volume=0.55[rm];[o]asetrate=22050*0.5,aresample=22050,atempo=2.0,lowpass=f=350,volume=0.75[oct];[d][rm][oct]amix=inputs=3:normalize=0:duration=first,aresample=44100,equalizer=f=75:t=q:w=1:g=9,equalizer=f=2500:t=q:w=1:g=4,acrusher=bits=10:mix=0.25,aecho=0.85:0.6:22|55:0.35|0.2,acompressor=threshold=-20dB:ratio=5,volume=1.5" -ar 44100 -ac 2 v_$1.wav; }
say 1 "Well. Well. Look who's back."
say 2 "Sravan!"
say 3 "Welcome back, soldier. Your X U V Seven X O is awake. Systems. Online. The road is calling. Engine ready. Adventure mode. Activated!"
say 4 "Buckle up. We have places to go. And memories to make."
say 5 "Let's ROLL!"
F="-ar 44100 -ac 2"
# engine idle hum: low pulsing tones + brown rumble
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.5*sin(2*PI*42*t)*(0.75+0.25*sin(2*PI*13*t))+0.25*sin(2*PI*84*t)+0.12*sin(2*PI*126*t)':s=44100:d=40" -f lavfi -i "anoisesrc=c=brown:a=0.5:d=40" -filter_complex "[0][1]amix=2,lowpass=f=260,volume=0.9" $F hum.wav
# startup crank (2.2s): rising starter whine into idle
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.5*sin(2*PI*(30*t+25*t*t))*(0.6+0.4*sin(2*PI*9*t))':s=44100:d=2.2" -f lavfi -i "anoisesrc=c=brown:a=0.6:d=2.2" -filter_complex "[0][1]amix=2,lowpass=f=600,afade=t=in:d=0.3,volume=1.6" $F crank.wav
# final rev VROOOOM: sawtooth sweeping 50->180->90 Hz with distortion
ffmpeg -y -loglevel error -f lavfi -i "aevalsrc='0.6*(2*mod(if(lt(t,1.0),55*t+65*t*t,120*t+60-25*(t-1)*(t-1))\,1)-1)':s=44100:d=2.8" -f lavfi -i "anoisesrc=c=brown:a=0.4:d=2.8" -filter_complex "[0][1]amix=2,lowpass=f=1200,acrusher=bits=8:mix=0.3,equalizer=f=90:t=q:w=1:g=6,afade=t=in:d=0.1,afade=t=out:st=1.8:d=1,volume=1.2" $F rev.wav
# timeline (seconds)
d(){ ffprobe -v error -show_entries format=duration -of csv=p=0 $1; }
t=0; declare -A at
place(){ at[$1]=$2; }
place crank 0
c=2.6; place v_1 $c; c=$(echo "$c+$(d v_1.wav)+0.3"|bc)
place v_2 $c; c=$(echo "$c+$(d v_2.wav)+0.4"|bc)
place v_3 $c; c=$(echo "$c+$(d v_3.wav)+0.5"|bc)
place v_4 $c; c=$(echo "$c+$(d v_4.wav)+0.35"|bc)
place v_5 $c; c=$(echo "$c+$(d v_5.wav)+0.05"|bc); place rev $c
END=$(echo "$c+2.9"|bc)
ins=""; fc=""; i=1
for k in crank v_1 v_2 v_3 v_4 v_5 rev; do ins="$ins -i $k.wav"; ms=$(echo "${at[$k]}*1000/1"|bc); fc="$fc[$i]adelay=${ms}|${ms}[a$i];"; i=$((i+1)); done
# hum bed starts after crank, ducks under voice via sidechain
HS=$(echo "2.0*1000/1"|bc)
fc="$fc[0]atrim=0:$END,afade=t=in:d=1,afade=t=out:st=$(echo "$END-1.5"|bc):d=1.5,volume=0.35,adelay=${HS}|${HS}[hum];"
mix=""; for j in $(seq 1 7); do mix="$mix[a$j]"; done
fc="$fc[hum]${mix}amix=inputs=8:normalize=0:duration=longest,atrim=0:$END,alimiter=limit=0.95,loudnorm=I=-14:TP=-1[out]"
ffmpeg -y -loglevel error -i hum.wav $ins -filter_complex "$fc" -map "[out]" -ar 44100 -c:a pcm_s16le xuv_welcome.wav
ffmpeg -y -loglevel error -i xuv_welcome.wav -b:a 192k xuv_welcome.mp3
echo "duration $(d xuv_welcome.wav)"
