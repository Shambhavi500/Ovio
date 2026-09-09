# OVIO Hackathon Demo Trailer Assets

This directory contains the production assets, narration scripts, slide sequences, and rendered video files for the 3-minute video demonstration submitted to "Agentic Cinema: The Blockbuster Hackathon".

## Deliverables

- **YouTube Video Demonstration**: https://youtu.be/B8040l4kvBw
- `ovio_demo_video_with_subs.mp4`: Complete 3-minute demo video featuring narration, UI captures, architecture walkthrough, and embedded subtitles.
- `ovio_demo_subtitles.srt`: Timecoded subtitle track matching the spoken narration.
- `generate_demo_video.py`: Autonomous rendering pipeline script that synthesizes slide visuals, text-to-speech audio, clip transitions, and subtitle burns using FFmpeg and Edge TTS.
- `demo_video_assets/`: Keyframe captures, title cards, and individual narration clips.

## Re-rendering Instructions

To regenerate the demo video trailer:
```bash
python generate_demo_video.py
```
Requires `ffmpeg` and `edge-tts` in your Python environment.
