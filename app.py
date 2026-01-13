"""
Web UI for Audio Transcription with Speaker Diarization and LLM Interaction

A Flask-based web application for transcribing audio files, managing sessions,
and interacting with transcriptions using a local LLM.
"""

import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import ollama

from transcribe import AudioTranscriber, TranscriptionSegment, generate_summary

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SESSIONS_FOLDER'] = 'sessions'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp3', 'wav', 'm4a', 'ogg', 'flac', 'webm'}

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['SESSIONS_FOLDER'], exist_ok=True)

# Set Ollama host
os.environ['OLLAMA_HOST'] = 'http://localhost:11434'


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def get_session_path(session_id):
    """Get the path to a session file."""
    return os.path.join(app.config['SESSIONS_FOLDER'], f"{session_id}.json")


def load_session(session_id):
    """Load a session from disk."""
    session_path = get_session_path(session_id)
    if os.path.exists(session_path):
        with open(session_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_session(session_data):
    """Save a session to disk."""
    session_path = get_session_path(session_data['id'])
    with open(session_path, 'w', encoding='utf-8') as f:
        json.dump(session_data, f, indent=2, ensure_ascii=False)


def list_sessions():
    """List all sessions."""
    sessions = []
    for filename in os.listdir(app.config['SESSIONS_FOLDER']):
        if filename.endswith('.json'):
            session_id = filename[:-5]
            session = load_session(session_id)
            if session:
                sessions.append({
                    'id': session['id'],
                    'name': session['name'],
                    'title': session.get('title', session['name']),
                    'created_at': session['created_at'],
                    'status': session['status']
                })
    return sorted(sessions, key=lambda x: x['created_at'], reverse=True)


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    """Get list of all sessions."""
    return jsonify(list_sessions())


@app.route('/api/session/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get a specific session."""
    session = load_session(session_id)
    if session:
        return jsonify(session)
    return jsonify({'error': 'Session not found'}), 404


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload and transcribe an audio file."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400
    
    # Save the uploaded file
    filename = secure_filename(file.filename)
    session_id = str(uuid.uuid4())
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{session_id}_{filename}")
    file.save(file_path)
    
    # Create session
    session_data = {
        'id': session_id,
        'name': filename,
        'title': filename.rsplit('.', 1)[0],  # Remove extension for title
        'created_at': datetime.now().isoformat(),
        'status': 'processing',
        'audio_path': file_path,
        'segments': [],
        'speaker_names': {},
        'summary': '',
        'action_points': [],
        'notes': '',
        'chat_history': []
    }
    save_session(session_data)
    
    # Start transcription in background (for now, do it synchronously)
    try:
        model_name = request.form.get('model', 'base')
        language = request.form.get('language', 'en')
        
        transcriber = AudioTranscriber(model_name=model_name)
        segments = transcriber.transcribe(file_path, language=language)
        
        # Convert segments to dict format
        session_data['segments'] = [
            {
                'start': seg.start,
                'end': seg.end,
                'text': seg.text,
                'speaker': seg.speaker
            }
            for seg in segments
        ]
        
        # Generate summary
        summary_data = generate_summary(segments, model='llama3.2')
        session_data['summary'] = summary_data.get('summary', '')
        session_data['action_points'] = summary_data.get('action_points', [])
        
        # Initialize speaker names
        unique_speakers = set(seg['speaker'] for seg in session_data['segments'])
        session_data['speaker_names'] = {speaker: speaker for speaker in unique_speakers}
        
        session_data['status'] = 'completed'
        save_session(session_data)
        
        return jsonify({'session_id': session_id, 'status': 'completed'})
    
    except Exception as e:
        session_data['status'] = 'failed'
        session_data['error'] = str(e)
        save_session(session_data)
        return jsonify({'error': str(e)}), 500


@app.route('/api/session/<session_id>/rename-speaker', methods=['POST'])
def rename_speaker(session_id):
    """Rename a speaker in a session."""
    session = load_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    data = request.json
    old_name = data.get('old_name')
    new_name = data.get('new_name')
    
    if not old_name or not new_name:
        return jsonify({'error': 'Missing old_name or new_name'}), 400
    
    # Update speaker name mapping
    session['speaker_names'][old_name] = new_name
    
    save_session(session)
    return jsonify({'success': True})


@app.route('/api/session/<session_id>/chat', methods=['POST'])
def chat_with_session(session_id):
    """Chat with the LLM about the transcription."""
    session = load_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    data = request.json
    user_message = data.get('message', '')
    
    if not user_message:
        return jsonify({'error': 'No message provided'}), 400
    
    # Build context for the LLM
    transcript_text = "\n".join([
        f"{session['speaker_names'].get(seg['speaker'], seg['speaker'])}: {seg['text']}"
        for seg in session['segments']
    ])
    
    context = f"""You are an AI assistant helping to analyze and modify a transcription.

Current Summary:
{session['summary']}

Action Points:
{chr(10).join('- ' + ap for ap in session['action_points'])}

Notes:
{session['notes']}

Full Transcription:
{transcript_text}

The user can ask you questions about the transcription or request modifications to the summary, action points, or notes.

If the user asks you to modify something, respond with a JSON object in this format:
{{
    "response": "your conversational response",
    "modifications": {{
        "summary": "new summary text (if modified)",
        "action_points": ["list", "of", "action", "points"] (if modified),
        "notes": "new notes text (if modified)"
    }}
}}

Otherwise, just respond conversationally."""

    try:
        # Add to chat history
        session['chat_history'].append({
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Build messages for Ollama
        messages = [
            {'role': 'system', 'content': context},
        ]
        
        # Add recent chat history (last 10 messages)
        for msg in session['chat_history'][-10:]:
            messages.append({
                'role': msg['role'],
                'content': msg['content']
            })
        
        # Call Ollama
        response = ollama.chat(
            model='llama3.2',
            messages=messages
        )
        
        assistant_message = response['message']['content']
        
        # Check if response contains modifications
        modifications = None
        try:
            # Try to parse as JSON
            if assistant_message.strip().startswith('{'):
                parsed = json.loads(assistant_message)
                if 'modifications' in parsed:
                    modifications = parsed['modifications']
                    assistant_message = parsed.get('response', assistant_message)
        except json.JSONDecodeError:
            pass
        
        # Apply modifications if any
        if modifications:
            if 'summary' in modifications:
                session['summary'] = modifications['summary']
            if 'action_points' in modifications:
                session['action_points'] = modifications['action_points']
            if 'notes' in modifications:
                session['notes'] = modifications['notes']
        
        # Add assistant response to chat history
        session['chat_history'].append({
            'role': 'assistant',
            'content': assistant_message,
            'timestamp': datetime.now().isoformat()
        })
        
        save_session(session)
        
        return jsonify({
            'message': assistant_message,
            'modifications': modifications is not None,
            'session': session
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/session/<session_id>/update', methods=['POST'])
def update_session(session_id):
    """Update session summary, action points, notes, or title."""
    session = load_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    data = request.json
    
    if 'summary' in data:
        session['summary'] = data['summary']
    if 'action_points' in data:
        session['action_points'] = data['action_points']
    if 'notes' in data:
        session['notes'] = data['notes']
    if 'title' in data:
        session['title'] = data['title']
    
    save_session(session)
    return jsonify({'success': True})


@app.route('/api/session/<session_id>/download', methods=['GET'])
def download_session(session_id):
    """Download session as markdown."""
    session = load_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    # Generate markdown
    lines = []
    lines.append(f"# {session.get('title', session['name'])}")
    lines.append("")
    lines.append(f"**Date:** {session['created_at'][:10]}")
    lines.append("")
    
    # Speakers
    unique_speakers = set(seg['speaker'] for seg in session['segments'])
    speaker_names = [session['speaker_names'].get(speaker, speaker) for speaker in unique_speakers]
    lines.append(f"**Speakers:** {', '.join(speaker_names)}")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # Summary
    lines.append("## Summary")
    lines.append("")
    lines.append(session['summary'])
    lines.append("")
    
    # Action Points
    if session['action_points']:
        lines.append("## Action Points")
        lines.append("")
        for point in session['action_points']:
            lines.append(f"- [ ] {point}")
        lines.append("")
    
    markdown_content = "\n".join(lines)
    
    # Save to temporary file
    temp_path = os.path.join(app.config['SESSIONS_FOLDER'], f"{session_id}_report.md")
    with open(temp_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    return send_file(
        temp_path,
        as_attachment=True,
        download_name=f"{session['name']}_report.md",
        mimetype='text/markdown'
    )


@app.route('/api/session/<session_id>/delete', methods=['DELETE'])
def delete_session(session_id):
    """Delete a session."""
    session = load_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    # Delete audio file
    if 'audio_path' in session and os.path.exists(session['audio_path']):
        os.remove(session['audio_path'])
    
    # Delete session file
    session_path = get_session_path(session_id)
    if os.path.exists(session_path):
        os.remove(session_path)
    
    return jsonify({'success': True})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5010)
