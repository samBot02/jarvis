# JARVIS — local desktop assistant

A native Python/Qt desktop app with a dark teal interface, streaming AI chat, saved conversations, text attachments, JSON export, model selection and optional offline voice. Intended first for Windows 10/11, Python 3.12 and a compatible 12 GB GPU.

## Start on Windows

1. Install **Python 3.12 (64 bit)** from https://www.python.org/downloads/ (include the Python launcher).
2. Install **Ollama** from https://ollama.com/download/windows and leave it running. Update your GPU driver.
3. Extract this project into a normal folder. Double-click **setup.bat**. It creates a virtual environment, installs the UI packages, and downloads the model (about 5.2 GB).
4. Double-click **start.bat**. Use **Check connection**, type a message and click **Send** or press **Ctrl+Enter**.
5. Optional: run **setup-voice.bat** once for microphone input. Click **Record 8 seconds**, wait for “Listening”, speak, then review the transcript before sending. **Speak replies** uses installed OS voices.

Internet is needed for initial package/model downloads. Afterwards inference, speech and history stay local. No cloud API key or subscription is required. Voice recognition uses a cached `base.en` Whisper model on CPU. It will not download automatically during a recording.

## Model choice for 12 GB VRAM

Default: **qwen3:8b-q4_K_M** via Ollama. Its ~5.2 GB weights leave more room for context, runtime overhead and the display than the ~9.3 GB Qwen3 14B. This is a practical balance of capability and headroom, not a hardware benchmark. The app requests 4096 context tokens, disables thinking for responsive chat, and caps output at 1024 tokens. Recent conversation context is bounded; older messages remain in history but may not be sent to the model.

Check `ollama ps` while generating to see actual GPU/CPU placement. GPU support depends on the exact card and driver; 12 GB capacity alone does not guarantee acceleration. 16 GB system RAM minimum, 32 GB preferable. Allow approximately 10 GB disk for the base environment/model, plus extra space for optional voice dependencies.

Model details: https://ollama.com/library/qwen3:8b-q4_K_M
Ollama API: https://docs.ollama.com/api/chat

## Features and boundaries

- Native resizable desktop UI; separate conversation sidebar.
- Streaming replies, cooperative Stop, connection checks and clear errors.
- SQLite chat history outside the source folder; atomic database writes.
- Local `.txt`, `.md`, code, JSON and CSV attachments up to 6 KB; combined request limit 8 KB.
- Export one conversation as JSON; delete with confirmation.
- Installed-model dropdown; changing a model does not download it. Download other models using `ollama pull MODEL`.
- AI text is rendered as escaped plain text: code is readable and never executed.
- The assistant cannot control programs, run shell commands, browse the web, or autonomously open files. Attachments are explicitly chosen by you.
- No wake word or always-on microphone. Speech input records exactly eight seconds. Speech output uses OS voices.
- Stop waits for the next network response chunk; a stalled request may take up to the 120-second socket timeout. Closing while a worker is active asks you to wait.

## Privacy and storage

The only chat endpoint is `http://127.0.0.1:11434`. Proxy environment variables are ignored for chat. History is unencrypted SQLite in `%LOCALAPPDATA%\Jarvis\history.db` (Linux fallback: `~/.local/share/Jarvis/history.db`). Model choice is stored in Qt application settings. No telemetry or external assets. Initial Ollama/pip/Hugging Face downloads contact their providers. Exported conversations contain your message/attachment text; keep them private.

## Troubleshooting

- **Ollama offline:** open the Ollama app, or run `ollama serve` if it is not already running.
- **Model not installed:** run `ollama pull qwen3:8b-q4_K_M` then Check connection.
- **Slow generation:** the first reply loads weights. Use `ollama ps` to check GPU placement; close GPU-heavy programs. Hardware cannot be benchmarked from this build environment.
- **Python not found:** install Python 3.12 with its launcher, then run setup again.
- **Microphone error:** run setup-voice.bat and enable Windows microphone access for desktop apps. Ensure a default input device is selected.
- **No speech output:** ensure an OS voice/audio device is installed. Run `.venv\Scripts\python voice.py` from a terminal to diagnose pyttsx3 errors.
- **Failed reply:** your prompt is still saved. Send “Please answer my previous question” after fixing the connection.

## Development and checks

```
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```

Core tests use a local mock Ollama server, not a real GPU. Qt can be smoke-tested with `QT_QPA_PLATFORM=offscreen`. This source distribution is not a signed Windows installer. Actual Windows audio and GPU inference require on-device testing.

## Publish to the requested private GitHub repository

If the repository has not yet been created, install GitHub CLI, sign in with `gh auth login`, then from this project folder:

```
git init -b main
git add .
git commit -m "Build local JARVIS desktop assistant"
gh repo create samBot02/jarvis --private --source=. --remote=origin --push
```

Do not commit chat exports, model files, credentials or local environments. The supplied `.gitignore` excludes the common environment/database paths.
