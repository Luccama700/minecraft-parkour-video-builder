# Minecraft Parkour Video Builder

A Python command-line tool that creates vertical (9:16) Minecraft parkour videos with AI-generated or human voiceover and perfectly timed subtitles. Think **Short.ai** or **Revid**, but fully local and free!

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)

## Features

- **AI Mode**: Generate natural voiceover from text using OpenAI TTS (multiple voices available)
- **Human Mode**: Use your own pre-recorded narration audio
- **Vertical Format**: Outputs 1080x1920 (9:16) videos perfect for YouTube Shorts, TikTok, and Instagram Reels
- **Smart Subtitles**: Automatically generates timed subtitles from your script with proper word wrapping
- **Video Looping**: Automatically loops short gameplay clips to match audio duration
- **Customizable**: Adjust font size, video resolution, FPS, and more
- **GPU Acceleration**: NVIDIA NVENC support for blazing fast encoding (RTX/GTX cards)

## Requirements

### Python Version
- Python 3.10 or higher

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/minecraft-parkour-video-builder.git
   cd minecraft-parkour-video-builder
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### OpenAI API Key (for AI mode only)

Set your OpenAI API key as an environment variable:

```bash
# Windows (PowerShell)
$env:OPENAI_API_KEY = "your-api-key-here"

# Windows (Command Prompt)
set OPENAI_API_KEY=your-api-key-here

# macOS/Linux
export OPENAI_API_KEY=your-api-key-here
```

## Usage

### Basic Syntax

```bash
python mc_video_builder.py --video <gameplay.mp4> --script <script.txt> --mode <ai|human> [options]
```

### Examples

#### AI Mode (Generate voiceover with OpenAI TTS)
```bash
python mc_video_builder.py --video parkour.mp4 --script script.txt --mode ai --voice alloy --out output.mp4
```

#### Human Mode (Use existing audio file)
```bash
python mc_video_builder.py --video parkour.mp4 --script script.txt --mode human --audio narration.mp3 --out output.mp4
```

### Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--video` | Path to background gameplay video (required) | - |
| `--script` | Path to text script file (required) | - |
| `--mode` | `ai` for TTS generation, `human` for existing audio | `ai` |
| `--audio` | Path to audio file (required for human mode) | - |
| `--voice` | OpenAI TTS voice (ai mode only) | `nova` |
| `--out` | Output video path | `output.mp4` |
| `--width` | Output video width | `1080` |
| `--height` | Output video height | `1920` |
| `--font-size` | Subtitle font size | `60` |
| `--fps` | Output frames per second | `30` |
| `--no-gpu` | Disable GPU encoding | - |

### Available AI Voices

| Voice | Description |
|-------|-------------|
| `alloy` | Neutral and balanced |
| `echo` | Warm and engaging |
| `fable` | Expressive and dynamic |
| `onyx` | Deep and authoritative |
| `nova` | Friendly and natural (default) |
| `shimmer` | Clear and pleasant |

## Script Format

Create a plain text file with your narration script. Each line becomes a separate subtitle:

```text
Ever tried to study for an exam
and then ended up watching Minecraft parkour for an hour instead?
I'm actually turning that into science.
We're testing whether people learn better
when they hear a real human voice.
```

**Tips:**
- Keep lines short (5-10 words) for better readability
- Each line break creates a new subtitle
- The script timing is automatically calculated based on word count

## Example Workflow

1. **Record or download** Minecraft parkour gameplay footage
2. **Write your script** in a text file (one subtitle per line)
3. **Run the tool**:
   ```bash
   python mc_video_builder.py --video parkour.mp4 --script script.txt --mode ai --voice echo
   ```
4. **Upload** the generated video to YouTube Shorts, TikTok, or Instagram Reels!

## GPU Acceleration

The tool automatically uses NVIDIA GPU encoding (NVENC) if available. This provides:
- **5-10x faster** encoding compared to CPU
- Works with GTX 900 series and newer, all RTX cards

To disable GPU encoding (if you encounter issues):
```bash
python mc_video_builder.py --video parkour.mp4 --script script.txt --mode ai --no-gpu
```

## Troubleshooting

### "OpenAI API key not found"
Make sure you've set the `OPENAI_API_KEY` environment variable before running the script.

### Video encoding fails
- Try adding `--no-gpu` to use CPU encoding
- Ensure FFmpeg is properly installed with your Python environment

### Subtitles look wrong
- Check your script file uses UTF-8 encoding
- Keep lines reasonably short (under 50 characters recommended)

### Font not found errors
The tool automatically uses system fonts (Arial Bold on Windows). If you encounter font issues, ensure standard system fonts are installed.

## Project Structure

```
minecraft-parkour-video-builder/
├── mc_video_builder.py   # Main script
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── .gitignore           # Git ignore file
├── script.txt           # Example script (create your own)
└── parkour.mp4          # Your gameplay video (not included)
```

## Contributing

Contributions are welcome! Feel free to:
- Report bugs
- Suggest new features
- Submit pull requests

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [MoviePy](https://zulko.github.io/moviepy/) for video processing
- [OpenAI](https://openai.com/) for TTS API
- The Minecraft community for endless parkour content inspiration

This project is provided as-is for personal use. Feel free to modify and extend it for your needs.
