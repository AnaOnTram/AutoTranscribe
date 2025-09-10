# Audio Transcription Frontend

A web-based frontend for transcribing audio files using a VLLM server running Voxtral Mini, with automatic file processing service.

## Features

- **Web Interface**: Upload and transcribe audio files manually via browser
- **Automatic Service**: Monitor audio directory and auto-transcribe new files
- **Multiple Formats**: Support for MP3, WAV, FLAC, M4A, OGG, WMA, AAC
- **Language Detection**: Smart language detection from filenames or manual selection
- **JSON Storage**: Store transcriptions with metadata in structured format

## Prerequisites

- Python 3.12
- VLLM server running on `http://localhost:8000` with Voxtral Mini model

## VLLM Server Setup

Set up the VLLM server for audio inference:

```bash
# Create a new python environment
conda create -n vllm python=3.12 -y

# Activate the environment
conda activate vllm

# Install dependencies
uv pip install -U "vllm[audio]" --system

# Start the server
vllm serve mistralai/Voxtral-Mini-3B-2507 --tokenizer_mode mistral --config_format mistral --load_format mistral
```

## Installation

1. Clone the repository and enter the directory:
```bash
cd /home/ross/transcribe
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage Options

### Option 1: Web Interface

Start the Flask web application:
```bash
python app.py
```

Open your browser and navigate to `http://localhost:5000`

1. Select an audio file using the file input
2. Choose the audio language from the dropdown
3. Click "Transcribe Audio" to upload and process the file
4. View the transcription result on the page

### Option 2: Automatic Service

The automatic transcription service monitors the `audio/` directory and transcribes any new files added.

#### Manual Service Run (for testing)

```bash
python transcribe_service.py
```

#### System Service Installation

To install as a system service that runs automatically:

1. Make the service script executable:
```bash
chmod +x transcribe_service.py
```

2. Install Python dependencies (if not already done):
```bash
pip install -r requirements.txt
```

3. Create log directory:
```bash
sudo mkdir -p /var/log
sudo touch /var/log/transcribe-service.log
sudo chown ross:ross /var/log/transcribe-service.log
```

4. Install the systemd service:
```bash
sudo cp transcribe-service.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable transcribe-service
```

5. Start the service:
```bash
sudo systemctl start transcribe-service
```

#### Service Management Commands

- **Start service**: `sudo systemctl start transcribe-service`
- **Stop service**: `sudo systemctl stop transcribe-service`
- **Check status**: `sudo systemctl status transcribe-service`
- **View logs**: `sudo journalctl -u transcribe-service -f`
- **Restart service**: `sudo systemctl restart transcribe-service`

#### Language Detection for Auto Service

The service automatically detects language from filename patterns:
- `audio_en_recording.mp3` → English
- `speech_es_file.wav` → Spanish
- `voice_fr_memo.m4a` → French

Supported patterns: `_en_`, `_es_`, `_fr_`, `_de_`, `_it_`, `_pt_`, `_ru_`, `_ja_`, `_ko_`, `_zh_`, `_ar_`, `_hi_`

Files without language indicators default to English.

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main web interface |
| `/transcribe` | POST | Upload and transcribe audio file |
| `/transcriptions` | GET | List all transcription files |
| `/transcription/<file_id>` | GET | Get specific transcription by ID |

## File Structure

```
transcribe/
├── app.py                      # Flask web server
├── transcribe_service.py       # Automatic transcription service
├── index.html                  # Web frontend
├── transcribe-service.service  # Systemd service file
├── install_service.sh          # Service installation script
├── requirements.txt            # Python dependencies
├── mistral_call.py            # Original VLLM API example
├── audio/                     # Audio files directory
└── transcription/             # Transcription JSON files
```

## Configuration

VLLM server settings in both `app.py` and `transcribe_service.py`:
- API Base: `http://localhost:8000/v1`
- API Key: `EMPTY` (default for local VLLM)

Modify these values if your VLLM server runs on different settings.

## Troubleshooting

- **Service won't start**: Check if VLLM server is running on port 8000
- **Permission errors**: Ensure `ross` user has write access to audio and transcription directories
- **Missing dependencies**: Run `pip install -r requirements.txt`
- **Log location**: Service logs are written to `/var/log/transcribe-service.log`