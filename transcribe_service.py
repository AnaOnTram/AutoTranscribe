#!/usr/bin/env python3
"""
Audio Transcription Service
Monitors the audio directory for new files and automatically transcribes them.
"""

import os
import sys
import time
import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from mistral_common.protocol.transcription.request import TranscriptionRequest
from mistral_common.protocol.instruct.messages import RawAudio
from mistral_common.audio import Audio
from openai import OpenAI

# Configuration
AUDIO_FOLDER = '/home/ross/transcribe/audio'
TRANSCRIPTION_FOLDER = '/home/ross/transcribe/transcription'
LOG_FILE = '/var/log/transcribe-service.log'
SUPPORTED_EXTENSIONS = {'.mp3', '.wav', '.flac', '.m4a', '.ogg', '.wma', '.aac'}
DEFAULT_LANGUAGE = 'en'

# VLLM client configuration
OPENAI_API_KEY = "EMPTY"
OPENAI_API_BASE = "http://localhost:8000/v1"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class TranscriptionService:
    def __init__(self):
        self.client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_API_BASE,
        )
        self.model = None
        self._get_model()
        
    def _get_model(self):
        """Get the first available model from VLLM server"""
        try:
            models = self.client.models.list()
            self.model = models.data[0].id
            logger.info(f"Using model: {self.model}")
        except Exception as e:
            logger.error(f"Failed to get model from VLLM server: {e}")
            raise
    
    def transcribe_file(self, file_path, language=DEFAULT_LANGUAGE):
        """Transcribe an audio file"""
        try:
            logger.info(f"Starting transcription of {file_path}")
            
            # Generate unique ID
            file_id = str(uuid.uuid4())
            
            # Process audio for transcription
            audio = Audio.from_file(file_path, strict=False)
            raw_audio = RawAudio.from_audio(audio)
            
            # Create transcription request
            req = TranscriptionRequest(
                model=self.model,
                audio=raw_audio,
                language=language,
                temperature=0.0
            ).to_openai(exclude=("top_p", "seed"))
            
            # Call VLLM server for transcription
            response = self.client.audio.transcriptions.create(**req)
            transcription_text = response.text
            
            # Save transcription result
            transcription_data = {
                'file_id': file_id,
                'original_filename': os.path.basename(file_path),
                'audio_file_path': file_path,
                'language': language,
                'transcription': transcription_text,
                'timestamp': datetime.now().isoformat(),
                'model': self.model,
                'source': 'auto_service'
            }
            
            transcription_filename = f"{file_id}.json"
            transcription_path = os.path.join(TRANSCRIPTION_FOLDER, transcription_filename)
            
            with open(transcription_path, 'w', encoding='utf-8') as f:
                json.dump(transcription_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Transcription completed: {transcription_path}")
            return transcription_data
            
        except Exception as e:
            logger.error(f"Error transcribing {file_path}: {e}")
            return None

class AudioFileHandler(FileSystemEventHandler):
    def __init__(self, transcription_service):
        self.transcription_service = transcription_service
        self.processing = set()  # Track files being processed
        
    def on_created(self, event):
        if event.is_directory:
            return
            
        file_path = event.src_path
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext in SUPPORTED_EXTENSIONS:
            # Wait a moment to ensure file is fully written
            time.sleep(2)
            
            if file_path not in self.processing:
                self.processing.add(file_path)
                try:
                    self._process_file(file_path)
                finally:
                    self.processing.discard(file_path)
    
    def _process_file(self, file_path):
        """Process a single audio file"""
        if not os.path.exists(file_path):
            logger.warning(f"File disappeared before processing: {file_path}")
            return
            
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            logger.warning(f"Empty file detected: {file_path}")
            return
            
        logger.info(f"New audio file detected: {file_path}")
        
        # Try to detect language from filename or use default
        language = self._detect_language(file_path)
        
        result = self.transcription_service.transcribe_file(file_path, language)
        if result:
            logger.info(f"Successfully transcribed: {file_path}")
        else:
            logger.error(f"Failed to transcribe: {file_path}")
    
    def _detect_language(self, file_path):
        """Try to detect language from filename patterns"""
        filename = os.path.basename(file_path).lower()
        
        # Look for language codes in filename
        language_codes = {
            'en': ['_en_', '_english_', '_eng_'],
            'es': ['_es_', '_spanish_', '_esp_'],
            'fr': ['_fr_', '_french_', '_fra_'],
            'de': ['_de_', '_german_', '_deu_'],
            'it': ['_it_', '_italian_', '_ita_'],
            'pt': ['_pt_', '_portuguese_', '_por_'],
            'ru': ['_ru_', '_russian_', '_rus_'],
            'ja': ['_ja_', '_japanese_', '_jpn_'],
            'ko': ['_ko_', '_korean_', '_kor_'],
            'zh': ['_zh_', '_chinese_', '_chi_'],
            'ar': ['_ar_', '_arabic_', '_ara_'],
            'hi': ['_hi_', '_hindi_', '_hin_']
        }
        
        for lang_code, patterns in language_codes.items():
            if any(pattern in filename for pattern in patterns):
                logger.info(f"Detected language {lang_code} from filename: {file_path}")
                return lang_code
                
        return DEFAULT_LANGUAGE

def main():
    """Main service function"""
    logger.info("Starting Audio Transcription Service")
    
    # Ensure directories exist
    os.makedirs(AUDIO_FOLDER, exist_ok=True)
    os.makedirs(TRANSCRIPTION_FOLDER, exist_ok=True)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    
    try:
        # Initialize transcription service
        transcription_service = TranscriptionService()
        
        # Setup file watcher
        event_handler = AudioFileHandler(transcription_service)
        observer = Observer()
        observer.schedule(event_handler, AUDIO_FOLDER, recursive=False)
        
        # Start monitoring
        observer.start()
        logger.info(f"Monitoring directory: {AUDIO_FOLDER}")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Service interrupted by user")
        finally:
            observer.stop()
            observer.join()
            logger.info("Service stopped")
            
    except Exception as e:
        logger.error(f"Service error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()