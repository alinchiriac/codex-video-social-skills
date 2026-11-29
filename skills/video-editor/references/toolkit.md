# Local toolkit

Requires Python 3.10+, FFmpeg and ffprobe with libx264 and FFV1 encoders. No API keys. Commands accept `FFMPEG_PATH` / `FFPROBE_PATH` overrides. All edit paths resolve relative to edit.json. The helper uses subprocess argument lists, never shell evaluation. Lossless temporary segments can take substantial disk space; they are removed after the run. Sources with no audio receive a silent track.

```sh
python3 "$S/scripts/video.py" doctor
python3 "$S/scripts/video.py" inspect source.mov --out project/inspect.json
python3 "$S/scripts/video.py" frames source.mov --out project/source-frames
python3 "$S/scripts/video.py" filmstrip final.mp4 --fps 4 --out project/final-filmstrip
python3 "$S/scripts/video.py" frames source.mov --times 2 2.1 2.2 --out project/seam
python3 "$S/scripts/video.py" transcribe source.mov --language ro --model small --out project/words.json
python3 "$S/scripts/video.py" plan project/edit.json --out project/planned-timeline.json
python3 "$S/scripts/video.py" render project/edit.json --out project/deliver/v1.mp4
python3 "$S/scripts/video.py" qa project/deliver/v1.mp4 --timeline project/deliver/v1.timeline.json --out project/qa-v1
```

`transcribe` supports two optional local backends: faster-whisper (default, a compatible Python environment), or whisper.cpp (`whisper-cli` on PATH, override `WHISPER_CPP_PATH`). With whisper.cpp supply an explicit existing ggml model file; no model download is implicit:

```sh
python3 "$S/scripts/video.py" transcribe source.mov --backend whispercpp --model /path/to/ggml-small.bin --language en --out project/words.json
```

Both backends write normalized source-time segments/words. Token/subword timing remains approximate; use audio inspection at cut boundaries. The whisper.cpp backend converts media to a temporary 16 kHz mono WAV and removes it afterward.

With faster-whisper: The first model load downloads public model weights if they are not cached; this downloads a model, it does not upload footage. Use an existing local model path with `--model` for offline work. Installation and a model download should fit the user's environment constraints. Existing timed transcripts are equally valid. Do not assume the system's newest Python supports optional packages.

## Edit format, version 1

```json
{
  "version": 1,
  "size": [1080, 1920],
  "fps": 30,
  "clips": [
    {"id": "hook-take2", "source": "footage/take2.mp4", "in": 1.0, "out": 4.0,
     "anchor": [0.5, 0.4], "zoom": [1.0, 1.05], "reason": "Clear hook"},
    {"id": "proof-take1", "source": "footage/take1.mp4", "in": 8.0, "out": 14.0,
     "reason": "Actual demonstration"}
  ],
  "captions": [{"start": 0.1, "end": 2.0, "text": "O idee clară."}],
  "overlays": [{"file": "graphics/proof.png", "start": 3.2, "end": 5.0, "x": 0.5, "y": 0.15}],
  "music": {"file": "audio/licensed-bed.wav", "gain_db": -24, "duck": true}
}
```

`clips` are ordered keep ranges, not remove ranges. IDs must be unique even if the same source range appears twice. `in/out` use source seconds; `captions/overlays` use output seconds. Start/end ranges are half-open. The planner rounds each kept range inward to the chosen CFR grid; the resulting duration and map are authoritative. The renderer converts VFR to that CFR. Frame rates may be numeric, including 29.97002997. Pass `size` explicitly; the low-level helper's example-oriented default is vertical, while the skill must infer format from the request/source.

`anchor` is normalized x/y position within the available crop movement, NOT a detected face center. `zoom` is relative to the base cover crop, range 1–1.15. Use per-clip `fit: "contain"` with `zoom: [1,1]` for a dark padded layout that preserves the entire source. Active-word and keyword-colored captions are documented in [reels.md](reels.md). Tracking, separate microphone sync, rich animation, denoising and color-managed HDR need another appropriate local tool. Do not advertise them as bundled CLI features.

Caption cues must be ordered and nonoverlapping. The renderer writes a sidecar SRT and burns captions using FFmpeg/libass if available; otherwise it uses Pillow and a local font to precompose an alpha track. Optional `caption_font` sets a TTF/OTF path for the Pillow fallback. Its two-line limit prompts an edit rather than shrinking captions. Plain captions are phrase-level; colored active-word captions are also supported with explicit word timestamps and Pillow; author cue boundaries from timed words, then check the actual render. No source-to-output caption remapping is implicit. With a source time `t` in a clip occurrence: `output = clip.start + t - clip.source_in`; include only that occurrence's retained words, checking cut edges.

`overlays` accepts up to 8 static PNG assets at native pixel size; x/y are fractions of available placement space. Larger animated projects should precompose their graphics. The optional music bed loops to the edit duration, fades at edges and can duck under voice; gain is a starting point and there is no automatic mastering/limiting. Measure and listen to the final file.

Output: MP4 H.264/AAC, optional SRT and `vN.timeline.json`. Existing output/timeline names are refused. `qa` returns exit 2 for a detected technical error and 0 for `REVIEW_REQUIRED`; **exit 0 does not mean editorial QA passed**. `qa.json` and its frame index contain observed evidence and explicit missing review categories.

## Stronger final QA

`qa` now generates dense evidence at 4 fps in a single decoding pass, in addition to exact requested join/caption/graphic samples. With Pillow it assembles timestamped contact sheets; otherwise individual frames and an index are retained. Sampling labels are nominal bins (allow one sampling period), not proof of frame-exact event timing. Use `frames --times` at a suspicious boundary. `filmstrip --start A --end B --fps 4` covers a shorter window. Sampling can still miss events shorter than 250 ms; inspect joins at adjacent source-frame times too. Do not call a bystander/identity check passed solely because sample frames are clean.

`qa --dense-fps 0` disables the dense pass explicitly; the report records that gap. Use new evidence directories to keep previous versions separate. At most 20000 dense samples are allowed in one pass; split long recordings into windows. Individual dense images are 512 pixels wide; portrait sheet tiles retain 384-pixel width instead of being squeezed into a landscape tile; inspect full-resolution frames for uncertain glyphs, eyes or lip timing.

The audio scan streams float PCM and records sample peaks, invalid values, samples near full scale and consecutive full-scale runs per channel. Repeated near-full-scale samples are clipping candidates, not proof of all audible distortion. Together with true-peak/loudness/silence measurements, this is technical coverage. It does not certify clean sound, seam clicks, music suitability or AV sync.

Transcripts produced by `transcribe` now include the input media's resolved path, size and modification time. Pass that JSON with `qa --transcript project/render-words.json`; QA rejects a transcript belonging to another or modified file. This binding is file identity metadata, not a cryptographic content hash. An accepted transcript is marked available but unreviewed, never automatically approved.
