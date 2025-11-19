# 🤖 BA1.0 - Building Agent

**Clean Start** - AI-powered agent for building and managing features with local LLMs.

## Overview

BA1.0 is a Gradio-based GUI application that:
- Chats with local Ollama models (qwen2.5:7b, qwen2.5:32b)
- Generates features using Claude API (Feature Builder V3)
- Monitors system resources (RAM, models)
- Switches between chat and build modes

## Features

✅ **Chat with Local LLMs**
- qwen2.5:7b (Chat Mode) - 5GB RAM
- qwen2.5:32b (Build Mode) - 20GB RAM
- Streaming responses

✅ **Feature Generation**
- Powered by Claude API
- Automatic code generation
- Cost tracking

✅ **System Monitoring**
- RAM usage tracking
- Ollama model management
- Feature inventory

## Requirements

- Python 3.13
- [Ollama](https://ollama.ai/) running locally
- Claude API key

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/Richard241060/Building-Agent.git
cd Building-Agent
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt --user
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 4. Start Ollama

Make sure Ollama is running with your desired models:

```bash
ollama pull qwen2.5:7b
ollama pull qwen2.5:32b
```

## Usage

### Start BA1.0

**Windows:**
```bash
python ba1_0.py
```

Access the GUI at: http://localhost:7860

### Chat Tab

1. Select mode: "Chat Mode (7B)" for quick responses or "Build Mode (32B)" for complex tasks
2. Type your message
3. Get streaming responses from local Ollama

### Build Feature Tab

1. Enter feature name (e.g., `calculator`)
2. Describe the feature
3. Select complexity (simple/medium/high)
4. Click "Build Feature"
5. Generated code appears in `features/[name]/`

**Cost estimates:**
- Simple: ~$0.10-0.15
- Medium: ~$0.20-0.30
- High: ~$0.40-0.60

### Status Tab

Monitor system status:
- Current model and mode
- RAM usage (system + Ollama)
- Available models
- Generated features list

## Project Structure

```
Building-Agent/
├── ba1_0.py                      # Main application
├── feature_builder_v3_fixed.py   # Feature generation engine
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment template
├── .gitignore                    # Git ignore rules
├── README.md                     # This file
├── builders/
│   └── quality_gates_simple/     # Code validation
└── features/                     # Generated features (gitignored)
```

## Configuration

### Environment Variables (.env)

```bash
# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b

# Claude API
ANTHROPIC_API_KEY=your-api-key-here
```

## Troubleshooting

### Feature Builder Error

```bash
pip install --upgrade anthropic --user
```

### Ollama Not Responding

Check if Ollama is running:
```bash
ollama list
```

### Python Version Issues

BA1.0 requires Python 3.13. Check your version:
```bash
python --version
```

## License

[To be determined]

## Contact

Repository: https://github.com/Richard241060/Building-Agent

---

**Version:** 1.0  
**Status:** Production Ready  
**Last Updated:** 2024-11-19
