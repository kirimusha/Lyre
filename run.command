#!/bin/zsh
cd "$(dirname "$0")"
# Reuse the author's voice_assistant environment when present.
voice_root="${LYRE_VOICE_ASSISTANT:-$HOME/projects/voice_assistant}"
lyre_python="${LYRE_PYTHON:-python3}"
if [[ -x "$voice_root/.venv/bin/python" ]]; then
 lyre_python="$voice_root/.venv/bin/python"
elif [[ -x .venv/bin/python ]]; then
 lyre_python=.venv/bin/python
fi
export LYRE_VOSK_MODEL="${LYRE_VOSK_MODEL:-$voice_root/models/vosk-model-small-ru-0.22}"
export LYRE_DEFAULT_REPO="${LYRE_DEFAULT_REPO:-$voice_root}"
exec "$lyre_python" server.py
