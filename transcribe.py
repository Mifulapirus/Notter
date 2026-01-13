#!/usr/bin/env python3
"""
Audio Transcription Tool with Speaker Diarization

A basic audio transcription tool that runs locally, identifies different speakers,
and presents their comments with timestamps.

Usage:
    python transcribe.py <audio_file> [options]

Examples:
    python transcribe.py meeting.mp3
    python transcribe.py interview.wav --model medium --output transcript.txt
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass
from typing import Optional

import librosa
import numpy as np


@dataclass
class TranscriptionSegment:
    """Represents a transcription segment with speaker information."""
    start: float
    end: float
    text: str
    speaker: Optional[str] = None


class AudioTranscriber:
    """
    Audio transcription tool with speaker diarization capability.
    
    Uses OpenAI's Whisper for transcription and provides speaker
    diarization based on audio characteristics using MFCC features,
    delta coefficients, and spectral features.
    """
    
    # Audio feature extraction constants
    MIN_SEGMENT_DURATION_SEC = 0.2  # Minimum segment length for feature extraction
    N_MFCC_COEFFICIENTS = 20        # Number of MFCC coefficients to extract (increased for better discrimination)
    MIN_SEGMENTS_FOR_CLUSTERING = 4 # Minimum segments needed for silhouette scoring
    MIN_FRAMES_FOR_FEATURES = 3     # Minimum frames needed for delta computation
    N_SPECTRAL_FEATURES = 8         # Number of spectral features (4 types × 2 statistics)
    MIN_SPEAKER_SWITCH_SEC = 2.0    # Minimum time before allowing speaker switch (temporal smoothing)
    
    def __init__(self, model_name: str = "base"):
        """
        Initialize the transcriber.
        
        Args:
            model_name: Whisper model size (tiny, base, small, medium, large)
        """
        self.model_name = model_name
        self._model = None
        
    def _load_model(self):
        """Lazy load the Whisper model."""
        if self._model is None:
            try:
                import whisper
                import torch
                
                # Detect device
                device = "cuda" if torch.cuda.is_available() else "cpu"
                
                print(f"Loading Whisper model '{self.model_name}' on {device.upper()}...")
                if device == "cuda":
                    print(f"GPU: {torch.cuda.get_device_name(0)}")
                
                self._model = whisper.load_model(self.model_name, device=device)
                print("Model loaded successfully.")
            except ImportError:
                raise ImportError(
                    "Whisper is not installed. Install it with: pip install openai-whisper"
                )
        return self._model
    
    def _extract_audio_features(self, audio_data: np.ndarray, sample_rate: int,
                                  start: float, end: float) -> np.ndarray:
        """
        Extract audio features from a segment for speaker identification.
        
        Uses a combination of features proven effective for speaker recognition:
        - MFCC (Mel-frequency cepstral coefficients): Capture vocal tract characteristics
        - Delta MFCCs: First-order derivatives capturing temporal dynamics
        - Delta-delta MFCCs: Second-order derivatives for acceleration patterns
        - Spectral centroid: Center of mass of the spectrum (brightness)
        - Spectral bandwidth: Spread of the spectrum around centroid
        
        All features are normalized using cepstral mean normalization to reduce
        channel effects and improve speaker discrimination.
        
        Args:
            audio_data: Full audio data array
            sample_rate: Audio sample rate
            start: Segment start time in seconds
            end: Segment end time in seconds
            
        Returns:
            Feature vector for the segment, or None if segment is too short
        """
        # Extract segment audio
        start_sample = int(start * sample_rate)
        end_sample = int(end * sample_rate)
        segment_audio = audio_data[start_sample:end_sample]
        
        # Check minimum duration
        if len(segment_audio) < sample_rate * self.MIN_SEGMENT_DURATION_SEC:
            return None
        
        # Ensure float32 for librosa
        segment_audio = segment_audio.astype(np.float32)
        
        try:
            # Extract MFCCs using librosa (more robust implementation)
            mfccs = librosa.feature.mfcc(
                y=segment_audio,
                sr=sample_rate,
                n_mfcc=self.N_MFCC_COEFFICIENTS,
                n_fft=512,
                hop_length=160,
                n_mels=26
            )
            
            if mfccs.shape[1] < self.MIN_FRAMES_FOR_FEATURES:
                return None
            
            # Apply cepstral mean normalization (CMN) - reduces channel effects
            mfccs = mfccs - np.mean(mfccs, axis=1, keepdims=True)
            
            # Compute delta (first derivative) and delta-delta (second derivative)
            # These capture temporal dynamics of speech, crucial for speaker ID
            delta_mfccs = librosa.feature.delta(mfccs)
            delta2_mfccs = librosa.feature.delta(mfccs, order=2)
            
            # Extract spectral features - help distinguish speaker characteristics
            spectral_centroid = librosa.feature.spectral_centroid(
                y=segment_audio, sr=sample_rate, n_fft=512, hop_length=160
            )
            spectral_bandwidth = librosa.feature.spectral_bandwidth(
                y=segment_audio, sr=sample_rate, n_fft=512, hop_length=160
            )
            spectral_contrast = librosa.feature.spectral_contrast(
                y=segment_audio, sr=sample_rate, n_fft=512, hop_length=160
            )
            spectral_rolloff = librosa.feature.spectral_rolloff(
                y=segment_audio, sr=sample_rate, n_fft=512, hop_length=160
            )
            
            # Extract pitch/fundamental frequency - strong speaker indicator
            # Using piptrack for pitch detection
            pitches, magnitudes = librosa.piptrack(
                y=segment_audio, sr=sample_rate, n_fft=512, hop_length=160
            )
            # Get the pitch with highest magnitude at each frame
            pitch_values = []
            for t in range(pitches.shape[1]):
                index = magnitudes[:, t].argmax()
                pitch = pitches[index, t]
                if pitch > 0:  # Only include voiced frames
                    pitch_values.append(pitch)
            
            # Only use pitch if we have enough voiced frames
            if len(pitch_values) < 3:
                pitch_values = [0.0]  # Fallback for unvoiced/short segments
            
            # Aggregate features across frames using mean and standard deviation
            # This creates a fixed-length feature vector for each segment
            features = []
            
            # MFCC statistics
            features.extend(np.mean(mfccs, axis=1))
            features.extend(np.std(mfccs, axis=1))
            
            # Delta MFCC statistics
            features.extend(np.mean(delta_mfccs, axis=1))
            features.extend(np.std(delta_mfccs, axis=1))
            
            # Delta-delta MFCC statistics
            features.extend(np.mean(delta2_mfccs, axis=1))
            features.extend(np.std(delta2_mfccs, axis=1))
            
            # Spectral features
            features.append(np.mean(spectral_centroid))
            features.append(np.std(spectral_centroid))
            features.append(np.mean(spectral_bandwidth))
            features.append(np.std(spectral_bandwidth))
            features.append(np.mean(spectral_contrast))
            features.append(np.std(spectral_contrast))
            features.append(np.mean(spectral_rolloff))
            features.append(np.std(spectral_rolloff))
            
            # Pitch features - very important for speaker identification
            if len(pitch_values) > 0:
                features.append(np.mean(pitch_values))
                features.append(np.std(pitch_values))
                features.append(np.median(pitch_values))
            else:
                features.extend([0.0, 0.0, 0.0])
            
            return np.array(features)
            
        except Exception:
            return None
    
    def _estimate_speakers(self, segments: list[dict], audio_path: str) -> list[TranscriptionSegment]:
        """
        Estimate speaker labels for transcription segments using audio feature clustering.
        
        This implementation extracts MFCC-based audio features from each segment
        and uses clustering to identify different speakers. This is more accurate
        than simple pause detection as it analyzes actual voice characteristics.
        
        Args:
            segments: Raw segments from Whisper transcription
            audio_path: Path to the audio file
            
        Returns:
            List of TranscriptionSegment objects with speaker labels
        """
        audio_data = None
        sample_rate = 16000
        
        try:
            # Load audio using librosa for better format support (MP3, etc.)
            # librosa.load handles stereo to mono conversion and resampling
            audio_data, sample_rate = librosa.load(audio_path, sr=sample_rate, mono=True)
            
        except Exception:
            # If we can't load audio for analysis, fall back to pause-based detection
            audio_data = None
        
        # Filter out empty segments first
        valid_segments = []
        for segment in segments:
            text = segment.get("text", "").strip()
            if text:
                valid_segments.append(segment)
        
        if not valid_segments:
            return []
        
        # Try to extract features and cluster if we have audio data
        speaker_labels = None
        if audio_data is not None:
            try:
                speaker_labels = self._cluster_speakers(valid_segments, audio_data, sample_rate)
                print("Using audio feature-based speaker diarization.")
            except Exception:
                speaker_labels = None
        
        # Fall back to pause-based detection if clustering fails
        if speaker_labels is None:
            print("Using pause-based speaker detection (fallback).")
            speaker_labels = self._pause_based_detection(valid_segments)
        
        # Build result segments
        result_segments = []
        for i, segment in enumerate(valid_segments):
            start = segment.get("start", 0.0)
            end = segment.get("end", 0.0)
            text = segment.get("text", "").strip()
            speaker = f"Speaker {speaker_labels[i] + 1}"
            
            result_segments.append(TranscriptionSegment(
                start=start,
                end=end,
                text=text,
                speaker=speaker
            ))
        
        return result_segments
    
    def _cluster_speakers(self, segments: list[dict], audio_data: np.ndarray, 
                          sample_rate: int, max_speakers: int = 10) -> list[int]:
        """
        Cluster segments by speaker using audio features.
        
        Uses hierarchical agglomerative clustering with cosine distance,
        which is more effective for speaker embeddings than Euclidean distance.
        Automatically determines the optimal number of speakers using silhouette scoring.
        
        Args:
            segments: List of segment dictionaries
            audio_data: Audio data array
            sample_rate: Audio sample rate
            max_speakers: Maximum number of speakers to detect
            
        Returns:
            List of speaker labels (0-indexed)
        """
        from sklearn.cluster import AgglomerativeClustering
        from sklearn.preprocessing import StandardScaler
        
        # Extract features for each segment
        features = []
        valid_indices = []
        
        for i, segment in enumerate(segments):
            start = segment.get("start", 0.0)
            end = segment.get("end", 0.0)
            
            feat = self._extract_audio_features(audio_data, sample_rate, start, end)
            if feat is not None:
                features.append(feat)
                valid_indices.append(i)
        
        if len(features) < 2:
            # Not enough segments for clustering, use pause-based
            return self._pause_based_detection(segments)
        
        # Normalize features
        features = np.array(features)
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        # Determine optimal number of speakers using silhouette score and gap statistic
        best_n_clusters = 2
        best_score = -1
        
        if len(features) >= self.MIN_SEGMENTS_FOR_CLUSTERING:
            from sklearn.metrics import silhouette_score
            
            # Try different numbers of clusters and evaluate
            silhouette_scores = {}
            for n_clusters in range(2, min(max_speakers + 1, len(features))):
                try:
                    # Use cosine distance which works better for speaker embeddings
                    clustering = AgglomerativeClustering(
                        n_clusters=n_clusters,
                        metric='cosine',
                        linkage='average'  # Average linkage works well with cosine
                    )
                    labels = clustering.fit_predict(features_scaled)
                    
                    # Calculate silhouette score
                    score = silhouette_score(features_scaled, labels, metric='cosine')
                    silhouette_scores[n_clusters] = score
                    
                    # Prefer solutions with good silhouette score
                    # Add penalty for too many speakers (prefer simpler models)
                    adjusted_score = score - (n_clusters - 2) * 0.02
                    
                    if adjusted_score > best_score:
                        best_score = adjusted_score
                        best_n_clusters = n_clusters
                except Exception:
                    continue
            
            # If best score is still poor (< 0.2), try with 2 speakers as fallback
            if silhouette_scores.get(best_n_clusters, -1) < 0.2 and len(features) > 10:
                # Check if 2 clusters has significantly better score
                if silhouette_scores.get(2, -1) > silhouette_scores.get(best_n_clusters, -1) + 0.1:
                    best_n_clusters = 2
        
        # Final clustering with optimal number of speakers
        clustering = AgglomerativeClustering(
            n_clusters=best_n_clusters,
            metric='cosine',
            linkage='average'
        )
        cluster_labels = clustering.fit_predict(features_scaled)
        
        # Map back to all segments
        all_labels = [0] * len(segments)
        for i, idx in enumerate(valid_indices):
            all_labels[idx] = cluster_labels[i]
        
        # Fill in labels for segments that couldn't be clustered
        # using nearest neighbor approach
        for i in range(len(segments)):
            if i not in valid_indices:
                # Find nearest valid segment
                nearest_idx = min(valid_indices, key=lambda x: abs(x - i))
                all_labels[i] = all_labels[nearest_idx]
        
        # Apply temporal smoothing to prevent rapid speaker switches
        all_labels = self._apply_temporal_smoothing(all_labels, segments)
        
        return all_labels
    
    def _apply_temporal_smoothing(self, labels: list[int], segments: list[dict]) -> list[int]:
        """
        Apply temporal smoothing to prevent unrealistic rapid speaker switches.
        
        If a segment is labeled as a different speaker but is very close in time
        to the previous segment, and the segment after returns to the original speaker,
        this is likely a mis-classification. Smooth these out.
        
        Args:
            labels: Initial speaker labels
            segments: List of segment dictionaries
            
        Returns:
            Smoothed speaker labels
        """
        if len(labels) <= 2:
            return labels
        
        smoothed = labels.copy()
        
        for i in range(1, len(labels) - 1):
            # Check if this is a single-segment speaker switch
            if labels[i] != labels[i-1] and labels[i] != labels[i+1] and labels[i-1] == labels[i+1]:
                # Check time gap - if very short, likely a mistake
                time_gap = segments[i].get('start', 0) - segments[i-1].get('end', 0)
                if time_gap < self.MIN_SPEAKER_SWITCH_SEC:
                    # Smooth it out - assign to surrounding speaker
                    smoothed[i] = labels[i-1]
        
        return smoothed
    
    def _pause_based_detection(self, segments: list[dict], pause_threshold: float = 0.5) -> list[int]:
        """
        Fallback speaker detection based on pauses between segments.
        
        Uses a shorter pause threshold (0.5 seconds) for more natural conversation flow.
        
        Args:
            segments: List of segment dictionaries
            pause_threshold: Pause duration in seconds to trigger speaker change
            
        Returns:
            List of speaker labels (0-indexed)
        """
        if not segments:
            return []
        
        labels = [0]  # First segment is Speaker 0
        current_speaker = 0
        last_end = segments[0].get("end", 0.0)
        
        for segment in segments[1:]:
            start = segment.get("start", 0.0)
            pause_duration = start - last_end
            
            # Toggle speaker on pause
            if pause_duration > pause_threshold:
                current_speaker = 1 - current_speaker  # Toggle between 0 and 1
            
            labels.append(current_speaker)
            last_end = segment.get("end", 0.0)
        
        return labels
    
    def transcribe(self, audio_path: str, language: Optional[str] = None) -> list[TranscriptionSegment]:
        """
        Transcribe an audio file with speaker diarization.
        
        Args:
            audio_path: Path to the audio file
            language: Optional language code (e.g., "en", "es", "fr")
            
        Returns:
            List of TranscriptionSegment objects
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        model = self._load_model()
        
        print(f"Transcribing '{audio_path}'...")
        
        # Transcription options
        options = {
            "verbose": False,
            "word_timestamps": False,
        }
        
        if language:
            options["language"] = language
        
        # Perform transcription
        result = model.transcribe(audio_path, **options)
        
        # Get segments and estimate speakers
        segments = result.get("segments", [])
        
        print(f"Found {len(segments)} segments. Analyzing speakers...")
        
        transcription_segments = self._estimate_speakers(segments, audio_path)
        
        print(f"Transcription complete with {len(transcription_segments)} segments.")
        
        return transcription_segments


def format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS.mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def generate_summary(segments: list[TranscriptionSegment], model: str = "llama3.2") -> dict:
    """
    Generate a summary and action points from transcription using local LLM.
    
    Args:
        segments: List of TranscriptionSegment objects
        model: Ollama model to use (default: llama3.2)
        
    Returns:
        Dictionary with 'summary' and 'action_points' keys
    """
    try:
        import ollama
    except ImportError:
        return {
            "summary": f"Summary generation unavailable. Install ollama package: pip install ollama",
            "action_points": []
        }
    
    if not segments:
        return {
            "summary": "No segments to summarize.",
            "action_points": []
        }
    
    # Set default Ollama host if not set
    import os
    if 'OLLAMA_HOST' not in os.environ:
        os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
    
    # Check if Ollama is running
    try:
        ollama.list()
    except Exception as e:
        return {
            "summary": f"Ollama is not running. Please start Ollama service.\nError: {str(e)}",
            "action_points": []
        }
    
    # Prepare transcript text
    transcript_lines = []
    for seg in segments:
        transcript_lines.append(f"{seg.speaker}: {seg.text}")
    
    full_transcript = "\n".join(transcript_lines)
    
    # Create prompt for the LLM
    prompt = f"""You are analyzing a transcription of an audio recording. Please provide:

1. A concise summary (2-3 paragraphs) of the main topics discussed
2. A list of specific action points or key takeaways

Transcription:
{full_transcript}

Please format your response as:

## Summary
[Your summary here]

## Action Points
- [Action point 1]
- [Action point 2]
- etc."""

    try:
        print(f"Generating summary with local LLM (model: {model})...")
        print("This may take a few minutes...")
        response = ollama.chat(
            model=model,
            messages=[
                {
                    'role': 'user',
                    'content': prompt
                }
            ]
        )
        print("Summary generation complete!")
        
        result = response['message']['content']
        
        # Parse the response
        summary = ""
        action_points = []
        
        lines = result.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if '## Summary' in line or line.startswith('Summary'):
                current_section = 'summary'
                continue
            elif '## Action Points' in line or line.startswith('Action Points'):
                current_section = 'action_points'
                continue
            
            if current_section == 'summary' and line:
                summary += line + "\n"
            elif current_section == 'action_points' and line.startswith('-'):
                action_points.append(line[1:].strip())
            elif current_section == 'action_points' and line.startswith('*'):
                action_points.append(line[1:].strip())
            elif current_section == 'action_points' and line and not line.startswith('#'):
                # Handle numbered lists
                import re
                match = re.match(r'^\d+\.\s+(.+)$', line)
                if match:
                    action_points.append(match.group(1))
        
        return {
            "summary": summary.strip() if summary.strip() else "No summary could be generated.",
            "action_points": action_points
        }
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error generating summary: {str(e)}")
        print(error_details)
        return {
            "summary": f"Error generating summary: {str(e)}\n\nMake sure Ollama is running and the model '{model}' is available.\nRun: ollama pull {model}",
            "action_points": []
        }


def format_markdown_report(segments: list[TranscriptionSegment], audio_file: str, 
                          summary_data: dict = None) -> str:
    """
    Format a complete markdown report with transcription, summary, and action points.
    
    Args:
        segments: List of TranscriptionSegment objects
        audio_file: Path to the original audio file
        summary_data: Optional dictionary with 'summary' and 'action_points'
        
    Returns:
        Formatted markdown string
    """
    lines = []
    
    # Header
    lines.append("# Transcription Report")
    lines.append("")
    lines.append(f"**Source:** `{os.path.basename(audio_file)}`  ")
    
    from datetime import datetime
    lines.append(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ")
    
    # Calculate duration
    if segments:
        duration = segments[-1].end
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        lines.append(f"**Duration:** {minutes}m {seconds}s  ")
        lines.append(f"**Segments:** {len(segments)}  ")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # Summary section
    if summary_data:
        lines.append("## Summary")
        lines.append("")
        lines.append(summary_data.get('summary', 'No summary available'))
        lines.append("")
        
        # Action points
        action_points = summary_data.get('action_points', [])
        if action_points:
            lines.append("## Action Points")
            lines.append("")
            for point in action_points:
                lines.append(f"- [ ] {point}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
    
    # Full transcription
    lines.append("## Full Transcription")
    lines.append("")
    
    current_speaker = None
    for seg in segments:
        if seg.speaker != current_speaker:
            if current_speaker is not None:
                lines.append("")
            lines.append(f"### {seg.speaker}")
            lines.append(f"*{format_timestamp(seg.start)}*")
            lines.append("")
            current_speaker = seg.speaker
        lines.append(seg.text)
        lines.append("")
    
    return "\n".join(lines)


def format_output(segments: list[TranscriptionSegment], output_format: str = "text") -> str:
    """
    Format transcription segments for output.
    
    Args:
        segments: List of TranscriptionSegment objects
        output_format: Output format ("text", "json", "srt")
        
    Returns:
        Formatted string
    """
    if output_format == "json":
        data = [
            {
                "start": seg.start,
                "end": seg.end,
                "speaker": seg.speaker,
                "text": seg.text
            }
            for seg in segments
        ]
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    elif output_format == "srt":
        lines = []
        for i, seg in enumerate(segments, 1):
            start_time = format_timestamp(seg.start).replace(".", ",")
            end_time = format_timestamp(seg.end).replace(".", ",")
            lines.append(str(i))
            lines.append(f"{start_time} --> {end_time}")
            lines.append(f"[{seg.speaker}] {seg.text}")
            lines.append("")
        return "\n".join(lines)
    
    else:  # text format
        lines = []
        current_speaker = None
        for seg in segments:
            if seg.speaker != current_speaker:
                if lines:
                    lines.append("")
                lines.append(f"[{seg.speaker}] ({format_timestamp(seg.start)}):")
                current_speaker = seg.speaker
            lines.append(f"  {seg.text}")
        return "\n".join(lines)


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Audio Transcription Tool with Speaker Diarization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s meeting.mp3
    %(prog)s interview.wav --model medium
    %(prog)s recording.m4a --output transcript.txt --format json
    %(prog)s podcast.mp3 --language en --format srt
    %(prog)s meeting.mp3 --format markdown --output report.md

Supported audio formats: mp3, wav, m4a, ogg, flac, and more

Note: Markdown format with summary requires Ollama to be installed and running.
      Install Ollama from https://ollama.ai and pull a model (e.g., 'ollama pull llama3.2')
        """
    )
    
    parser.add_argument(
        "audio_file",
        help="Path to the audio file to transcribe"
    )
    
    parser.add_argument(
        "-m", "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size (default: base). Larger models are more accurate but slower."
    )
    
    parser.add_argument(
        "-l", "--language",
        default=None,
        help="Language code (e.g., 'en', 'es', 'fr'). Auto-detected if not specified."
    )
    
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output file path. If not specified, prints to stdout."
    )
    
    parser.add_argument(
        "-f", "--format",
        default="text",
        choices=["text", "json", "srt", "markdown"],
        help="Output format (default: text). Use 'markdown' for a complete report with summary."
    )
    
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Generate summary and action points using local LLM (requires Ollama)"
    )
    
    parser.add_argument(
        "--summary-model",
        default="llama3.2",
        help="Ollama model to use for summary generation (default: llama3.2)"
    )
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.audio_file):
        print(f"Error: Audio file not found: {args.audio_file}", file=sys.stderr)
        sys.exit(1)
    
    try:
        # Create transcriber and process audio
        transcriber = AudioTranscriber(model_name=args.model)
        segments = transcriber.transcribe(args.audio_file, language=args.language)
        
        # Generate summary if requested or if format is markdown
        summary_data = None
        if args.summary or args.format == "markdown":
            summary_data = generate_summary(segments, model=args.summary_model)
        
        # Format output
        if args.format == "markdown":
            output = format_markdown_report(segments, args.audio_file, summary_data)
        else:
            output = format_output(segments, args.format)
        
        # Write or print output
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Transcription saved to: {args.output}")
        else:
            print("\n" + "=" * 60)
            print("TRANSCRIPTION")
            print("=" * 60 + "\n")
            print(output)
        
    except KeyboardInterrupt:
        print("\nTranscription cancelled.")
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
