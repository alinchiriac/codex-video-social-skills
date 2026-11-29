# Codex video → reels → Metricool

[Instrucțiuni în română](README_RO.md) · [New-user setup for Codex](START_HERE.md)

Two portable Codex skills: edit a recording into three distinct reels with colored word captions, prepare platform-specific descriptions, then schedule/publish through the user's own Metricool account **after explicit approval**.

No Claude installation, private project, saved account IDs or shared credentials are required. Editing runs locally. Actual Metricool actions use the connected Metricool integration/MCP; the included publication helper validates and records approval without making network calls.

## Give this repository to Codex

This repository is public: recipients can read the link or clone it without a collaborator invitation. Each person still connects their own Metricool/social accounts; repository access does not grant access to the author's accounts. If Codex cannot fetch the URL in its environment, clone/download it locally and ask Codex to inspect that folder. Never share account credentials.

```sh
git clone https://github.com/alinchiriac/codex-video-social-skills.git
cd codex-video-social-skills
```

Send your own Codex this repository's GitHub link with:

> Read README.md and START_HERE.md from this repository. Help me install the two skills on my computer, check the video tools, and guide me through connecting my own Metricool account. Do not upload, schedule or publish anything during setup. If browser assistance is available, help me navigate and leave login/consent to me.

[START_HERE.md](START_HERE.md) contains the full onboarding flow for Codex, including users who need step-by-step installation or browser assistance. It uses the recipient's account and computer; no author setup is inherited. Computer/browser control depends on the tools available in their Codex environment.

## Install

Prerequisites for editing: Python 3.10+, FFmpeg and ffprobe with libx264/FFV1. Colored captions need Pillow and a local TTF/OTF font. Local transcription is optional via faster-whisper or whisper.cpp plus model weights. No cloud API key is needed. On Windows, IANA timezone handling may require `tzdata`.

Clone/download this repository, then run from its root:

```sh
python3 install.py
```

On Windows use `python` if appropriate. Default installs both skills into `$CODEX_HOME/skills` or `~/.codex/skills`. `--skill video-editor` / `--skill metricool-publish` installs one. Existing different installations are not overwritten. `--link` is for local development with symlink support. Start a new Codex session if needed for discovery.

Optional packages in a compatible Python virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
```

Activate this environment or use its interpreter explicitly for the video commands; do not install packages into one Python and run the skill with another. For faster-whisper add that package in a supported environment; alternatively use `whisper-cli` with an explicit existing ggml model path. On Windows the virtual environment interpreter is `.venv\Scripts\python.exe`. The first faster-whisper model load may download weights; footage is not uploaded by the local transcribers.

## Use

> Use $video-editor to select three complete ideas from this video and make three vertical reels. Highlight the spoken word in yellow. Prepare Romanian descriptions for Instagram and Facebook. Keep everything as drafts for review.

> Use $metricool-publish to guide my Metricool connection and prepare the exact publication package for my selected brand. Wait for my explicit approval of the final videos, copy, destinations and schedule before publishing.

A three-reel Instagram + Facebook batch means three videos and six independently reviewable post drafts. Brand voice, language, timezone, color, schedules and destinations belong to the current user, not the author. The example timezone is Europe/Bucharest and Instagram has a five-hashtag maximum in this workflow. Stories are separate posts at least one minute apart per network.

## Implemented capabilities

**video-editor:** inspect/select footage, occurrence-aware cuts and timing, per-shot crop anchors or dark padded fit, subtle zooms, phrase captions, active-word coloring or selected keyword emphasis, PNG overlays, optional ducked music, three-reel batch preparation/rendering, final-file transcription, loudness/clipping candidates, dense 4 fps evidence and exact join/caption samples. [Reel options and examples](skills/video-editor/references/reels.md).

**metricool-publish:** network-specific copy workflow, onboarding through an available integration or official OAuth MCP, concrete approval manifests with final-media and QA hashes, invalidation after edits, per-post duplicate/timeout ledger, timezone-aware scheduling intent and actual remote readback instructions. [Connection guide](skills/metricool-publish/references/setup.md), [approval/execution details](skills/metricool-publish/references/campaign.md).

The local publishing helper never posts by itself. Codex must have the user's connected Metricool tool to perform real actions, inspect its current schema, and read back results. OAuth MCP and direct REST API have different plan requirements; onboarding checks current official documentation instead of assuming a paid API subscription. Media hosting is not silently configured or made public. No test post is created during installation.

## QA and limits

Generated evidence is not automatically reviewed evidence. Technical checks cannot certify editorial quality, all audible distortions or lip sync. Missing listening, synchronization or second-video-review coverage stays explicit. Colored captions require usable word timestamps; no automatic transcript can guarantee whole words at every cut. Dense samples can miss short events, so exact frames at joins remain necessary.

The baseline renderer supports SDR and fixed per-shot anchors/contain layouts. Automatic speaker tracking, complex animation, separate microphone synchronization and HDR color management need an appropriate additional tool. This is a skill package, not an entire graphical video editor or a music catalog.

## Tests

```sh
python3 skills/video-editor/scripts/video.py doctor
python3 -m unittest discover -s tests -v
```

Tests synthesize media and use local/mock receipts. They check actual highlighted pixels, cuts, caption timing contracts, audio candidate detection, dense evidence, installation and approval guards. No private footage, paid models, account authentication, uploads or live posts are needed. Real platform delivery requires the recipient's own connected account and explicit authorization; it is not claimed tested by unit tests.

## Distribution

Both `skills/` subfolders are distributable. The installer, onboarding guide, examples and tests support sharing on GitHub. Do not commit media, tokens, OAuth caches, approval receipts or runtime campaign ledgers. This original implementation is MIT licensed; external tools, fonts, models, music and footage retain their own licenses. Nothing is automatically pushed to GitHub.
