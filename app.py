from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
import json
import uuid
from datetime import datetime
from mistral_common.protocol.transcription.request import TranscriptionRequest
from mistral_common.protocol.instruct.messages import RawAudio
from mistral_common.audio import Audio
from openai import OpenAI

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'audio'
TRANSCRIPTION_FOLDER = 'transcription'
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'flac', 'm4a', 'ogg', 'wma', 'aac'}

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TRANSCRIPTION_FOLDER, exist_ok=True)

# VLLM client configuration
openai_api_key = "EMPTY"
openai_api_base = "http://localhost:8000/v1"

client = OpenAI(
    api_key=openai_api_key,
    base_url=openai_api_base,
)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_model():
    """Get the first available model from VLLM server"""
    try:
        models = client.models.list()
        return models.data[0].id
    except Exception as e:
        raise Exception(f"Failed to get model from VLLM server: {str(e)}")

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/transcribe', methods=['POST'])
def transcribe_audio():
    try:
        # Check if file is present
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        file = request.files['audio']
        language = request.form.get('language', 'en')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Supported formats: ' + ', '.join(ALLOWED_EXTENSIONS)}), 400
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_extension = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{file_id}.{file_extension}"
        
        # Save uploaded file
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)
        
        # Get model from VLLM server
        model = get_model()
        
        # Process audio for transcription
        audio = Audio.from_file(file_path, strict=False)
        raw_audio = RawAudio.from_audio(audio)
        
        # Create transcription request
        req = TranscriptionRequest(
            model=model, 
            audio=raw_audio, 
            language=language, 
            temperature=0.0
        ).to_openai(exclude=("top_p", "seed"))
        
        # Call VLLM server for transcription
        response = client.audio.transcriptions.create(**req)
        transcription_text = response.text
        
        # Save transcription result
        transcription_data = {
            'file_id': file_id,
            'original_filename': filename,
            'audio_file_path': file_path,
            'language': language,
            'transcription': transcription_text,
            'timestamp': datetime.now().isoformat(),
            'model': model
        }
        
        transcription_filename = f"{file_id}.json"
        transcription_path = os.path.join(TRANSCRIPTION_FOLDER, transcription_filename)
        
        with open(transcription_path, 'w', encoding='utf-8') as f:
            json.dump(transcription_data, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            'success': True,
            'transcription': transcription_text,
            'file_id': file_id,
            'language': language,
            'transcription_file': transcription_filename
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/transcriptions')
def list_transcriptions():
    """List all transcription files"""
    try:
        transcriptions = []
        for filename in os.listdir(TRANSCRIPTION_FOLDER):
            if filename.endswith('.json'):
                file_path = os.path.join(TRANSCRIPTION_FOLDER, filename)
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    transcriptions.append({
                        'file_id': data['file_id'],
                        'original_filename': data['original_filename'],
                        'language': data['language'],
                        'timestamp': data['timestamp'],
                        'transcription_preview': data['transcription'][:100] + '...' if len(data['transcription']) > 100 else data['transcription']
                    })
        
        transcriptions.sort(key=lambda x: x['timestamp'], reverse=True)
        return jsonify({'transcriptions': transcriptions})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/transcription/<file_id>')
def get_transcription(file_id):
    """Get full transcription by file ID"""
    try:
        transcription_path = os.path.join(TRANSCRIPTION_FOLDER, f"{file_id}.json")
        
        if not os.path.exists(transcription_path):
            return jsonify({'error': 'Transcription not found'}), 404
        
        with open(transcription_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return jsonify(data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)