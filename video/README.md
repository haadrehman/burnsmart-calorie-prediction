# BurnSmart video

`build_video.py` builds `BurnSmart_Video_silent.mp4` (1920x1080, 30 fps, 4:30, **no audio track**) from
`reports/video_script.md`. Each script row becomes one segment, in the same order and with the same duration:

| Script rows | Segment |
|---|---|
| Slides 1–7 | `slides/BurnSmart_Presentation.pptx` → LibreOffice PDF → 1920x1080 PNG |
| `data_prep.py` / `train.py` | Syntax-highlighted code (Pygments, monokai), real line numbers, key lines highlighted |
| App demo | Streamlit on port 8501, driven and recorded by Playwright, padded with the last frame (never sped up) |

It also writes `voiceover_cues.srt` (one cue per script line, not burned in) and `voiceover_script.md`
(teleprompter: time, speaker, line, what's on screen). After building it checks the result: per-row durations,
no audio stream, 1920x1080 @ 30 fps, total 4:20–4:40, no decode errors. It saves one mid-segment frame per row to
`video/build/check_NN.png` for checking by eye.

## Requirements (video only, not in `requirements.txt`)

- ffmpeg / ffprobe: `brew install ffmpeg`
- LibreOffice: `brew install --cask libreoffice`
- In `.venv`: `pip install playwright pygments pymupdf`, then `.venv/bin/python -m playwright install chromium`
- A trained model (`.venv/bin/python -m src.train`) so the app demo works

## Run

```bash
.venv/bin/python video/build_video.py
```

The mp4 and `video/build/` are gitignored. If the code files change, the build stops with a clear error when a
highlighted line no longer matches; update the line numbers in `CODE` at the top of the script.
