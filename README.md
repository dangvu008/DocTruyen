# NarrateStudio

Phần mềm đọc truyện desktop với nhiều giọng nhân vật, tự động phân tích hội thoại và tổng hợp giọng AI chất lượng cao.

## Architecture

- **Frontend**: Electron + React + TypeScript + Vite + Zustand
- **Backend**: Python FastAPI (localhost:9876)
- **TTS**: Fish Speech API (local server or cloud)
- **Database**: SQLite via SQLModel
- **NLP**: underthesea (Vietnamese) + spaCy (EN/ZH)

## Project Structure

```
├── app/                    Electron + React frontend
│   ├── main/               Electron main process
│   └── renderer/           React UI (3-panel layout)
│       ├── components/     Library, Reader, VoicePanel, PlayBar
│       └── store/          Zustand state + API client
├── engine/                 Python FastAPI backend
│   ├── api/                REST API routes
│   ├── content/            EPUB, PDF, TXT, web parsers
│   ├── db/                 SQLModel models + repository
│   ├── nlp/                Dialogue detection, NER, emotion tagging
│   └── tts/                Fish Speech client, audio queue, cache
├── docs/                   Design document
└── resources/              Voice presets, icons
```

## Getting Started

### Prerequisites

- Node.js 18+
- Python 3.10+
- Fish Speech server (optional, for TTS)

### Setup

```bash
# Install Node dependencies
npm install

# Install Python dependencies
pip install -r engine/requirements.txt

# Download spaCy model (optional)
python -m spacy download en_core_web_sm

# Start development
npm run dev
```

### Run Python engine standalone

```bash
python -m engine.main
# API available at http://127.0.0.1:9876
# Docs at http://127.0.0.1:9876/docs
```

## Features

- Import books from EPUB, PDF, TXT, or web scraping
- Automatic dialogue detection (quotation marks, speech verbs)
- Named Entity Recognition for character extraction
- Emotion tagging mapped to Fish Speech markers
- Multi-voice TTS with per-character voice profiles
- Audio caching (SHA256-based)
- 3-panel dark sepia UI with text highlighting
