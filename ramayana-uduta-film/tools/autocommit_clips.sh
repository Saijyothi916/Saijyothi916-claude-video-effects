#!/bin/bash
# Commit + push each finished AI clip as it appears; stop when generation reports ALL DONE.
cd /home/user/Saijyothi916-claude-video-effects || exit 1
while true; do
  new=$(git ls-files --others --exclude-standard ramayana-uduta-film/${CLIPDIR:-clips_ai}/*.mp4 2>/dev/null)
  if [ -n "$new" ]; then
    git add $new && git commit -q -m "AI clips: $(echo $new | xargs -n1 basename | tr '\n' ' ')

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01144RS5UqwzxhYfHjLRa8Cn" && for i in 1 2 3 4; do git push -q origin ccr-7b9b4e84-cq1q1w && break; sleep $((i*10)); done
  fi
  grep -q "ALL DONE" ramayana-uduta-film/${CLIPDIR:-clips_ai}/generate.log && [ -z "$new" ] && exit 0
  sleep 60
done
