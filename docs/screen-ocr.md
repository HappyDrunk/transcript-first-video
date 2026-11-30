# YouTube screen OCR

Screen OCR is optional. It reads slides, charts, or lower thirds after the host saves a usable timestamped transcript. With FFmpeg and the screen dependencies installed, the default mode tries OCR automatically. The host uses the transcript on its own when screen OCR is unavailable.

## Install the optional dependencies

Run the [Quick Start](../README.md#quick-start) to install Python dependencies into `.venv`, including yt-dlp, RapidOCR, and ONNX Runtime. Screen scans run on CPU and load the models bundled with RapidOCR. The YouTube host does not install dependencies itself.

On Debian or Ubuntu, install FFmpeg. If you manage Python dependencies by hand, run the pip command from the repo root with the virtual environment activated. [Manual dependency installation](../README.md#manual--developer-cli)

```sh
sudo apt update
sudo apt install ffmpeg
python3 -m pip install --group screen
```

If the VM cannot reach the apt mirror, download the official `.deb` packages and any missing dependencies for its distro release and architecture. Compare each file's SHA-256 with the `SHA256` value in the repository's signed package metadata before installing. Repeat for each package. [Ubuntu archive verification](https://documentation.ubuntu.com/security/software-integrity/archive-verification/)

```sh
sha256sum ./package.deb
sudo dpkg -i ./package.deb
```

If YouTube downloads fail, update yt-dlp and check its JavaScript runtime.

## Choose a screen mode

| `TFV_SCREEN_MODE` | Behavior |
| --- | --- |
| `auto` (default when unset) | Sample up to four frame pairs at 10%, 33%, 56%, and 80% of the video. The 45-second sampling budget includes stream lookup and download. The first pair with enough stable text starts a full slide scan. |
| `slides` | Skip sampling and scan the full video. Use this when auto mode misses visible slides. |
| `nameplate` | Read lower thirds in the first 180 seconds. |
| `off` | Use the transcript only. |

Auto sampling uses the same system or environment proxy for yt-dlp and FFmpeg. A demo screen can trigger a full scan. Sparse, brief, or very late slides can be missed.

Slide OCR reads the full frame by default, including embedded slides. To restrict the scan to a region, set `TFV_SLIDE_CROP` to `x,y,width,height` in fractions of the source frame.

Run these commands from the repo root with the virtual environment active.

```sh
export TFV_SCREEN_MODE=slides
python3 scripts/youtube_host.py "<YouTube URL>" --out artifacts --asr off --json
# After the mechanical checks and review:
python3 scripts/render_reading_note.py --require-review --task-dir "artifacts/youtube_<ID>" --output-dir reading
```

For the checks between acquisition and rendering, follow [SKILL.md](../SKILL.md#run).

## Read the results

Wait until `status.json` shows `next_step: write-note` before drafting. Missing dependencies, no qualifying sample, errors, and timeouts leave a usable transcript if it passed the caption gate. The host records the outcome in `screen_ocr.result` and the effective mode in `screen_ocr.mode`. The checks use the stored mode and require a matching SHA-256 of `screen.txt` for screen citations. Rerun acquisition to change modes.

`screen.txt` contains recognized lines and their source timestamps. Only lines marked `[画面]` can be cited. RapidOCR reads each image at its original size and at half size. Numbers must match exactly in both passes. Slides use [grouped deduplication and per-slide selection](../references/delivery-format.md#动笔前通读和取舍). `screen-frames/` holds the original screenshots for the emitted lines. See the [evidence format](../references/delivery-format.md) for quoting and attribution.

The slide scan budget is half the video duration, clamped to 600–900 seconds. The nameplate budget is 120 seconds. For uncropped video with multiple slide groups, the scan picks representative frames. The slide scan skips isolated frame timeouts. The downloaded video is deleted after frame extraction.

The OCR record in `status.json` includes the installed versions of Python, FFmpeg, RapidOCR, and ONNX Runtime and the line numbers for each screenshot.

- `stage_seconds` records the time per stage, and `wall_elapsed_seconds` includes the download.
- Frame counts are recorded in `frames_extracted`, `frames_selected`, `frames_ocred`, `frames_skipped_timeout`, and `frames_capped`.
- Skipped positions are recorded in `skipped_timestamps`.
