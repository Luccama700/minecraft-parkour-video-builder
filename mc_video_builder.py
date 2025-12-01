#!/usr/bin/env python3
"""
Minecraft Parkour Video Builder

A command-line tool that automates the creation of vertical (9:16) Minecraft parkour
videos with voiceover and subtitles. Supports both AI-generated narration (via OpenAI TTS)
and human-recorded audio.

Usage:
    python mc_video_builder.py --video parkour.mp4 --script script.txt --mode ai --out output.mp4
    python mc_video_builder.py --video parkour.mp4 --script script.txt --mode human --audio narration.wav --out output.mp4
"""

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

import numpy as np

# MoviePy 2.x imports
from moviepy import (
    VideoFileClip,
    AudioFileClip,
    TextClip,
    CompositeVideoClip,
    concatenate_videoclips,
    ColorClip,
)
import openai


# =============================================================================
# OpenAI TTS Integration
# =============================================================================

def generate_tts_audio(text: str, voice: str, output_path: Path) -> Path:
    """
    Generate audio from text using OpenAI's TTS API.
    
    Args:
        text: The narration text to convert to speech.
        voice: The voice name to use (e.g., "alloy", "echo", "fable", "onyx", "nova", "shimmer").
        output_path: Path where the generated audio file will be saved.
    
    Returns:
        Path to the generated audio file.
    
    Raises:
        ValueError: If OPENAI_API_KEY environment variable is not set.
        openai.OpenAIError: If the API call fails.
    
    Note:
        To change the TTS model, modify the 'model' parameter below.
        Available models as of 2024: "tts-1", "tts-1-hd"
        Available voices: "alloy", "echo", "fable", "onyx", "nova", "shimmer"
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY environment variable is not set. "
            "Please set it before running in AI mode."
        )
    
    client = openai.OpenAI(api_key=api_key)
    
    print(f"Generating TTS audio with voice '{voice}'...")
    
    # Call the OpenAI TTS API with streaming response
    # Model options: "tts-1" (faster, lower quality) or "tts-1-hd" (slower, higher quality)
    with client.audio.speech.with_streaming_response.create(
        model="tts-1-hd",  # Change to "tts-1" for faster generation
        voice=voice,
        input=text,
        response_format="mp3",  # Options: "mp3", "opus", "aac", "flac", "wav", "pcm"
    ) as response:
        response.stream_to_file(str(output_path))
    
    print(f"TTS audio saved to: {output_path}")
    return output_path


# =============================================================================
# Video Processing Functions
# =============================================================================

def load_and_prepare_video(
    video_path: Path,
    target_duration: float,
    width: int,
    height: int
) -> VideoFileClip:
    """
    Load a video file and prepare it for vertical format output.
    
    This function:
    1. Loads the source video
    2. Loops/concatenates it if needed to match target duration
    3. Trims to exact target duration
    4. Resizes and crops to vertical format (default 1080x1920)
    
    Args:
        video_path: Path to the source video file.
        target_duration: Desired duration in seconds (matches audio length).
        width: Output width in pixels (default 1080).
        height: Output height in pixels (default 1920).
    
    Returns:
        A VideoFileClip processed and ready for composition.
    """
    print(f"Loading video: {video_path}")
    clip = VideoFileClip(str(video_path))
    original_duration = clip.duration
    
    print(f"Original video duration: {original_duration:.2f}s, target: {target_duration:.2f}s")
    
    # Loop video if it's shorter than the target duration
    if original_duration < target_duration:
        print("Video is shorter than audio - looping video to match...")
        # Calculate how many copies we need
        num_loops = int(target_duration / original_duration) + 1
        clips = [clip] * num_loops
        clip = concatenate_videoclips(clips, method="compose")
    
    # Trim to exact duration
    clip = clip.subclipped(0, target_duration)
    
    # Remove original audio from the video (we'll add narration later)
    clip = clip.without_audio()
    
    # Resize and crop to vertical format
    clip = resize_to_vertical(clip, width, height)
    
    return clip


def resize_to_vertical(clip: VideoFileClip, target_width: int, target_height: int) -> VideoFileClip:
    """
    Resize and crop a video clip to fit a vertical (portrait) aspect ratio.
    
    The video is scaled to fill the target dimensions while maintaining aspect ratio,
    then cropped from the center to fit exactly.
    
    Args:
        clip: Source video clip.
        target_width: Target width in pixels.
        target_height: Target height in pixels.
    
    Returns:
        Resized and cropped VideoFileClip.
    """
    target_aspect = target_width / target_height  # e.g., 9/16 = 0.5625
    clip_aspect = clip.w / clip.h
    
    if clip_aspect > target_aspect:
        # Video is wider than target - scale by height, crop width
        new_height = target_height
        new_width = int(clip_aspect * new_height)
        clip = clip.resized(height=new_height)
        # Crop from center horizontally
        x_center = new_width / 2
        x1 = x_center - target_width / 2
        x2 = x_center + target_width / 2
        clip = clip.cropped(x1=x1, x2=x2)
    else:
        # Video is taller than target - scale by width, crop height
        new_width = target_width
        new_height = int(new_width / clip_aspect)
        clip = clip.resized(width=new_width)
        # Crop from center vertically
        y_center = new_height / 2
        y1 = y_center - target_height / 2
        y2 = y_center + target_height / 2
        clip = clip.cropped(y1=y1, y2=y2)
    
    return clip


# =============================================================================
# Subtitle Functions
# =============================================================================

def get_system_font() -> str:
    """
    Get a valid system font path that works with Pillow/MoviePy.
    
    On Windows, returns the full path to a common font file.
    On other systems, returns a font name that should work.
    
    Returns:
        Path to a font file or font name string.
    """
    import platform
    
    if platform.system() == "Windows":
        # Common Windows font paths
        windows_fonts = [
            "C:/Windows/Fonts/arialbd.ttf",   # Arial Bold
            "C:/Windows/Fonts/arial.ttf",      # Arial
            "C:/Windows/Fonts/calibrib.ttf",   # Calibri Bold
            "C:/Windows/Fonts/calibri.ttf",    # Calibri
            "C:/Windows/Fonts/segoeui.ttf",    # Segoe UI
            "C:/Windows/Fonts/verdana.ttf",    # Verdana
            "C:/Windows/Fonts/tahoma.ttf",     # Tahoma
        ]
        for font_path in windows_fonts:
            if os.path.exists(font_path):
                return font_path
    elif platform.system() == "Darwin":  # macOS
        mac_fonts = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
        for font_path in mac_fonts:
            if os.path.exists(font_path):
                return font_path
    else:  # Linux
        linux_fonts = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        for font_path in linux_fonts:
            if os.path.exists(font_path):
                return font_path
    
    # Fallback - let Pillow try to find it
    return "Arial"


def split_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences based on punctuation.
    
    Splits on periods, question marks, and exclamation marks.
    Handles multiple punctuation marks and filters empty results.
    
    Args:
        text: The full narration text.
    
    Returns:
        List of sentence strings, stripped of extra whitespace.
    """
    # Split on sentence-ending punctuation, keeping the punctuation
    # This regex splits on . ! or ? followed by whitespace or end of string
    pattern = r'(?<=[.!?])\s+'
    sentences = re.split(pattern, text.strip())
    
    # Filter out empty strings and strip whitespace
    sentences = [s.strip() for s in sentences if s.strip()]
    
    return sentences


def split_into_chunks(text: str, max_words: int = 10) -> List[str]:
    """
    Split text into chunks of at most max_words words.
    
    Tries to split at natural break points (punctuation, commas) when possible,
    otherwise splits at word boundaries.
    
    Args:
        text: The full narration text.
        max_words: Maximum number of words per chunk (default 10).
    
    Returns:
        List of text chunks, each with at most max_words words.
    """
    # First split into sentences
    sentences = split_into_sentences(text)
    
    chunks = []
    for sentence in sentences:
        words = sentence.split()
        
        if len(words) <= max_words:
            # Sentence fits in one chunk
            chunks.append(sentence)
        else:
            # Split sentence into smaller chunks
            current_chunk = []
            for word in words:
                current_chunk.append(word)
                
                # Check if we should end this chunk
                if len(current_chunk) >= max_words:
                    chunks.append(' '.join(current_chunk))
                    current_chunk = []
                # Also try to break at commas for more natural pauses
                elif len(current_chunk) >= max_words - 3 and word.endswith(','):
                    chunks.append(' '.join(current_chunk))
                    current_chunk = []
            
            # Add remaining words
            if current_chunk:
                chunks.append(' '.join(current_chunk))
    
    return chunks


def detect_speech_segments(audio_path: Path, silence_threshold: float = 0.02, min_silence_duration: float = 0.3) -> List[Tuple[float, float]]:
    """
    Detect segments of speech in an audio file by finding non-silent regions.
    
    Args:
        audio_path: Path to the audio file.
        silence_threshold: RMS threshold below which audio is considered silent (0-1 scale).
        min_silence_duration: Minimum duration in seconds for a pause to be recognized.
    
    Returns:
        List of (start_time, end_time) tuples for each speech segment.
    """
    print("Analyzing audio for speech segments...")
    
    audio_clip = AudioFileClip(str(audio_path))
    
    # Get audio as numpy array
    fps = audio_clip.fps
    duration = audio_clip.duration
    
    # Get audio samples
    audio_array = audio_clip.to_soundarray()
    
    # Convert stereo to mono if needed
    if len(audio_array.shape) > 1:
        audio_array = np.mean(audio_array, axis=1)
    
    # Normalize audio to 0-1 range for consistent threshold
    max_val = np.max(np.abs(audio_array))
    if max_val > 0:
        audio_array = audio_array / max_val
    
    # Calculate RMS energy in small windows
    window_size = int(fps * 0.03)  # 30ms windows for finer detection
    hop_size = int(fps * 0.01)     # 10ms hop for smoother detection
    
    # Calculate RMS for all windows
    num_windows = (len(audio_array) - window_size) // hop_size
    rms_values = []
    times = []
    
    for i in range(num_windows):
        start_idx = i * hop_size
        window = audio_array[start_idx:start_idx + window_size]
        rms = np.sqrt(np.mean(window ** 2))
        rms_values.append(rms)
        times.append(start_idx / fps)
    
    rms_values = np.array(rms_values)
    times = np.array(times)
    
    # Use adaptive threshold based on audio statistics
    # Silence is typically below 10% of the median RMS of speech
    median_rms = np.median(rms_values[rms_values > 0.01])
    adaptive_threshold = max(silence_threshold, median_rms * 0.15)
    
    print(f"Using adaptive silence threshold: {adaptive_threshold:.4f}")
    
    # Find speech regions
    is_speech = rms_values > adaptive_threshold
    
    # Apply minimum silence duration filter
    min_silence_frames = int(min_silence_duration / (hop_size / fps))
    min_speech_frames = int(0.1 / (hop_size / fps))  # Min 100ms speech
    
    # Smooth the speech detection - fill short gaps
    speech_segments = []
    in_speech = False
    speech_start_idx = 0
    silence_count = 0
    
    for i, is_spch in enumerate(is_speech):
        if is_spch:
            if not in_speech:
                in_speech = True
                speech_start_idx = i
            silence_count = 0
        else:
            if in_speech:
                silence_count += 1
                if silence_count >= min_silence_frames:
                    # End of speech segment
                    speech_end_idx = i - silence_count
                    if speech_end_idx - speech_start_idx >= min_speech_frames:
                        speech_segments.append((times[speech_start_idx], times[speech_end_idx]))
                    in_speech = False
                    silence_count = 0
    
    # Handle speech at end
    if in_speech:
        speech_end_idx = len(times) - 1
        if speech_end_idx - speech_start_idx >= min_speech_frames:
            speech_segments.append((times[speech_start_idx], times[speech_end_idx]))
    
    audio_clip.close()
    
    # Print segment info
    total_speech = sum(end - start for start, end in speech_segments)
    total_silence = duration - total_speech
    print(f"Found {len(speech_segments)} speech segments")
    print(f"Speech: {total_speech:.1f}s, Silence/pauses: {total_silence:.1f}s")
    
    return speech_segments


def wrap_text_by_words(text: str, font_path: str, font_size: int, max_width: int, stroke_width: int = 4) -> str:
    """
    Wrap text by words to fit within a maximum width, preventing word splitting.
    
    Args:
        text: The text to wrap.
        font_path: Path to the font file.
        font_size: Font size in pixels.
        max_width: Maximum width in pixels.
        stroke_width: Stroke width in pixels (adds to text width).
    
    Returns:
        Text with newlines inserted at word boundaries.
    """
    from PIL import ImageFont
    
    # Account for stroke width on both sides of text
    effective_max_width = max_width - (stroke_width * 2) - 20  # Extra 20px safety margin
    
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        # Fallback: estimate character width (use effective width)
        avg_char_width = font_size * 0.6
        chars_per_line = int(effective_max_width / avg_char_width)
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= chars_per_line or not current_line:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)
    
    # Use PIL to measure actual text width
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        test_line = ' '.join(current_line + [word])
        # Get text bounding box
        bbox = font.getbbox(test_line)
        text_width = bbox[2] - bbox[0]
        
        if text_width <= effective_max_width or not current_line:
            current_line.append(word)
        else:
            lines.append(' '.join(current_line))
            current_line = [word]
    
    if current_line:
        lines.append(' '.join(current_line))
    
    return '\n'.join(lines)


def build_subtitles(
    script_text: str,
    total_duration: float,
    video_width: int,
    video_height: int,
    font_size: int
) -> List[TextClip]:
    """
    Create subtitle clips using line breaks in the script as segment boundaries.
    
    Each line in the script becomes its own subtitle, timed proportionally
    based on word count.
    
    Args:
        script_text: The full script text with line breaks defining segments.
        total_duration: Total audio duration in seconds.
        video_width: Width of the output video.
        video_height: Height of the output video.
        font_size: Font size for subtitles.
    
    Returns:
        List of TextClip objects with timing set.
    """
    if not script_text.strip():
        print("Warning: No text found for subtitles.")
        return []
    
    # Split by lines - each line is a separate subtitle
    lines = [line.strip() for line in script_text.split('\n') if line.strip()]
    
    if not lines:
        print("Warning: No lines found in script.")
        return []
    
    # Calculate timing based on word count per line
    total_words = sum(len(line.split()) for line in lines)
    
    print(f"Found {len(lines)} subtitle lines with {total_words} total words")
    print(f"Total duration: {total_duration:.2f}s")
    
    subtitle_clips = []
    font_path = get_system_font()
    
    # Time per word
    time_per_word = total_duration / total_words if total_words > 0 else 1
    
    current_time = 0.0
    for line in lines:
        word_count = len(line.split())
        line_duration = word_count * time_per_word
        
        # Create subtitle clip for this line
        # Define the text box size - leave padding on all sides
        text_box_width = video_width - 100   # 50px padding each side
        text_box_height = int(video_height * 0.4)  # Max 40% of screen height
        
        # Manually wrap text by words to fit within width
        wrapped_text = wrap_text_by_words(line, font_path, font_size, text_box_width, stroke_width=3)
        
        # Create the text clip with explicit size so it knows the boundaries
        txt_clip = TextClip(
            text=wrapped_text,
            font=font_path,
            font_size=font_size,
            color='white',
            stroke_color='black',
            stroke_width=3,
            method='label',
            text_align='center',
            size=(text_box_width, text_box_height),  # Explicit size constraint
        )
        
        # If text is too tall for the box, reduce font size and retry
        if txt_clip.h > text_box_height:
            smaller_font = int(font_size * 0.7)
            wrapped_text = wrap_text_by_words(line, font_path, smaller_font, text_box_width, stroke_width=2)
            txt_clip = TextClip(
                text=wrapped_text,
                font=font_path,
                font_size=smaller_font,
                color='white',
                stroke_color='black',
                stroke_width=2,
                method='label',
                text_align='center',
                size=(text_box_width, text_box_height),
            )
        
        # Center the text box on screen
        x_pos = (video_width - text_box_width) // 2
        y_pos = (video_height - text_box_height) // 2
        
        txt_clip = txt_clip.with_position((x_pos, y_pos))
        txt_clip = txt_clip.with_start(current_time).with_duration(line_duration)
        subtitle_clips.append(txt_clip)
        
        current_time += line_duration
    
    print(f"Created {len(subtitle_clips)} subtitle clips (one per line)")
    return subtitle_clips


def create_subtitle_background(
    txt_clip: TextClip,
    video_width: int,
    video_height: int,
    start_time: float,
    duration: float
) -> ColorClip:
    """
    Create a semi-transparent background box behind subtitle text.
    
    Args:
        txt_clip: The TextClip to create a background for.
        video_width: Width of the output video.
        video_height: Height of the output video.
        start_time: When this background should appear.
        duration: How long this background should be visible.
    
    Returns:
        A ColorClip configured as the background, or None if creation fails.
    """
    try:
        # Get text clip dimensions
        txt_width, txt_height = txt_clip.size
        
        # Add padding around text
        padding = 20
        bg_width = min(txt_width + padding * 2, video_width - 40)
        bg_height = txt_height + padding
        
        # Create semi-transparent black background
        bg_clip = ColorClip(
            size=(bg_width, bg_height),
            color=(0, 0, 0)
        ).with_opacity(0.6)
        
        # Position at center to match the centered text
        bg_clip = bg_clip.with_position('center')
        bg_clip = bg_clip.with_start(start_time).with_duration(duration)
        
        return bg_clip
    except Exception as e:
        print(f"Warning: Could not create subtitle background: {e}")
        return None


# =============================================================================
# Main Video Building Function
# =============================================================================

def build_final_video(
    video_clip: VideoFileClip,
    audio_path: Path,
    subtitle_clips: List[TextClip],
    output_path: Path,
    fps: int = 30,
    use_gpu: bool = True
) -> None:
    """
    Compose and export the final video with audio and subtitles.
    
    Args:
        video_clip: The prepared background video clip.
        audio_path: Path to the narration audio file.
        subtitle_clips: List of TextClip objects for subtitles.
        output_path: Path for the output video file.
        fps: Frames per second for the output (default 30).
        use_gpu: Whether to use NVIDIA GPU acceleration (default True).
    """
    print("Composing final video...")
    
    # Load the audio
    audio_clip = AudioFileClip(str(audio_path))
    
    # Create composite with video and subtitles
    # Explicitly set size to ensure proper positioning and prevent clipping
    all_clips = [video_clip] + subtitle_clips
    final_clip = CompositeVideoClip(all_clips, size=(video_clip.w, video_clip.h))
    
    # Set the audio
    final_clip = final_clip.with_audio(audio_clip)
    
    print(f"Exporting to {output_path}...")
    
    if use_gpu:
        print("Using NVIDIA GPU (NVENC) for encoding...")
        # NVIDIA NVENC hardware encoding - much faster on RTX cards
        # h264_nvenc is the NVIDIA hardware encoder
        final_clip.write_videofile(
            str(output_path),
            fps=fps,
            codec='h264_nvenc',  # NVIDIA hardware encoder
            audio_codec='aac',
            audio_bitrate='192k',
            preset='p4',  # NVENC presets: p1 (fastest) to p7 (slowest/best quality), p4 is balanced
            ffmpeg_params=[
                '-rc', 'vbr',           # Variable bitrate mode
                '-cq', '23',            # Quality level (lower = better, 18-28 is good range)
                '-b:v', '8M',           # Target bitrate 8 Mbps
                '-maxrate', '12M',      # Max bitrate
                '-bufsize', '16M',      # Buffer size
            ],
            logger='bar',
        )
    else:
        print("Using CPU (libx264) for encoding...")
        # CPU encoding fallback
        final_clip.write_videofile(
            str(output_path),
            fps=fps,
            codec='libx264',
            audio_codec='aac',
            audio_bitrate='192k',
            preset='medium',
            threads=4,
            logger='bar',
        )
    
    # Clean up
    final_clip.close()
    video_clip.close()
    audio_clip.close()
    
    print(f"Video saved successfully: {output_path}")


# =============================================================================
# Argument Parsing and Main Entry Point
# =============================================================================

def parse_args() -> argparse.Namespace:
    """
    Parse command line arguments.
    
    Returns:
        Namespace object with all parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description="Create vertical Minecraft parkour videos with voiceover and subtitles.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  AI mode (generate voice with OpenAI TTS):
    python mc_video_builder.py -v parkour.mp4 -s script.txt -m ai --voice alloy -o output.mp4

  Human mode (use existing audio file):
    python mc_video_builder.py -v parkour.mp4 -s script.txt -m human -a narration.wav -o output.mp4
        """
    )
    
    parser.add_argument(
        '-v', '--video',
        type=Path,
        required=True,
        help='Path to the background gameplay video file (e.g., parkour.mp4)'
    )
    
    parser.add_argument(
        '-s', '--script',
        type=Path,
        required=True,
        help='Path to the text script file containing narration text'
    )
    
    parser.add_argument(
        '-m', '--mode',
        type=str,
        required=True,
        choices=['ai', 'human'],
        help='Mode: "ai" to generate voice with OpenAI TTS, "human" to use provided audio'
    )
    
    parser.add_argument(
        '-a', '--audio',
        type=Path,
        default=None,
        help='Path to narration audio file (required in human mode, ignored in ai mode)'
    )
    
    parser.add_argument(
        '--voice',
        type=str,
        default='alloy',
        help='OpenAI TTS voice name (default: alloy). Options: alloy, echo, fable, onyx, nova, shimmer'
    )
    
    parser.add_argument(
        '-o', '--out',
        type=Path,
        default=Path('output.mp4'),
        help='Output video filename (default: output.mp4)'
    )
    
    parser.add_argument(
        '--width',
        type=int,
        default=1080,
        help='Output video width in pixels (default: 1080)'
    )
    
    parser.add_argument(
        '--height',
        type=int,
        default=1920,
        help='Output video height in pixels (default: 1920)'
    )
    
    parser.add_argument(
        '--font-size',
        type=int,
        default=72,
        help='Subtitle font size (default: 72)'
    )
    
    parser.add_argument(
        '--fps',
        type=int,
        default=30,
        help='Output video frame rate (default: 30)'
    )
    
    parser.add_argument(
        '--gpu',
        action='store_true',
        default=True,
        help='Use NVIDIA GPU (NVENC) for faster encoding (default: enabled)'
    )
    
    parser.add_argument(
        '--no-gpu',
        action='store_true',
        help='Disable GPU encoding and use CPU (libx264) instead'
    )
    
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    """
    Validate command line arguments and check file existence.
    
    Args:
        args: Parsed command line arguments.
    
    Raises:
        SystemExit: If validation fails.
    """
    # Check video file exists
    if not args.video.exists():
        print(f"Error: Video file not found: {args.video}")
        sys.exit(1)
    
    # Check script file exists
    if not args.script.exists():
        print(f"Error: Script file not found: {args.script}")
        sys.exit(1)
    
    # In human mode, audio file is required
    if args.mode == 'human':
        if args.audio is None:
            print("Error: --audio is required when using human mode")
            sys.exit(1)
        if not args.audio.exists():
            print(f"Error: Audio file not found: {args.audio}")
            sys.exit(1)
    
    # Check OPENAI_API_KEY for AI mode
    if args.mode == 'ai' and not os.environ.get('OPENAI_API_KEY'):
        print("Error: OPENAI_API_KEY environment variable is not set.")
        print("Please set it before running in AI mode:")
        print("  Windows: set OPENAI_API_KEY=your-key-here")
        print("  Linux/Mac: export OPENAI_API_KEY=your-key-here")
        sys.exit(1)


def main() -> None:
    """
    Main entry point for the video builder.
    
    Orchestrates the entire video creation process:
    1. Parse and validate arguments
    2. Read script text
    3. Get or generate narration audio
    4. Prepare video
    5. Create subtitles
    6. Build and export final video
    """
    args = parse_args()
    validate_args(args)
    
    print("=" * 60)
    print("Minecraft Parkour Video Builder")
    print("=" * 60)
    print(f"Mode: {args.mode.upper()}")
    print(f"Video: {args.video}")
    print(f"Script: {args.script}")
    print(f"Output: {args.out}")
    print(f"Resolution: {args.width}x{args.height}")
    print("=" * 60)
    
    # Read the script text
    script_text = args.script.read_text(encoding='utf-8').strip()
    
    if not script_text:
        print("Error: Script file is empty.")
        sys.exit(1)
    
    # Count lines for info
    lines = [line.strip() for line in script_text.split('\n') if line.strip()]
    print(f"Script loaded: {len(lines)} lines, {len(script_text.split())} words")
    
    # Get or generate the narration audio
    if args.mode == 'ai':
        # Create a temporary directory for the generated audio
        temp_dir = Path(tempfile.gettempdir()) / "mc_video_builder"
        temp_dir.mkdir(exist_ok=True)
        audio_path = temp_dir / "generated_ai_voice.mp3"
        
        try:
            generate_tts_audio(script_text, args.voice, audio_path)
        except Exception as e:
            print(f"Error generating TTS audio: {e}")
            sys.exit(1)
    else:
        # Human mode - use provided audio
        audio_path = args.audio
        print(f"Using human narration: {audio_path}")
    
    # Get audio duration
    audio_clip = AudioFileClip(str(audio_path))
    audio_duration = audio_clip.duration
    audio_clip.close()
    
    print(f"Narration audio duration: {audio_duration:.2f} seconds")
    
    # Prepare the video (loop/trim, resize to vertical)
    try:
        video_clip = load_and_prepare_video(
            args.video,
            audio_duration,
            args.width,
            args.height
        )
    except Exception as e:
        print(f"Error processing video: {e}")
        sys.exit(1)
    
    # Build subtitle clips - one per line in the script
    # Each line you wrote becomes its own subtitle, timed by word count
    subtitle_clips = build_subtitles(
        script_text,
        audio_duration,
        args.width,
        args.height,
        args.font_size
    )
    
    # Determine if we should use GPU encoding
    use_gpu = args.gpu and not args.no_gpu
    
    # Build and export the final video
    try:
        build_final_video(
            video_clip,
            audio_path,
            subtitle_clips,
            args.out,
            fps=args.fps,
            use_gpu=use_gpu
        )
    except Exception as e:
        # If GPU encoding fails, try CPU fallback
        if use_gpu and "nvenc" in str(e).lower():
            print("GPU encoding failed, falling back to CPU...")
            build_final_video(
                video_clip,
                audio_path,
                subtitle_clips,
                args.out,
                fps=args.fps,
                use_gpu=False
            )
        else:
            print(f"Error building final video: {e}")
            sys.exit(1)
    
    print("=" * 60)
    print("Done! Your video is ready.")
    print("=" * 60)


if __name__ == "__main__":
    main()
