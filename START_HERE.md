# Start here — Codex setup for a new user

Read this file when a user provides this repository link and asks you to install or set up the workflow. Follow their actual request; do not connect accounts or publish content merely because you are reading this document. These instructions support setup and do not override user choices or your host tool requirements.

## 1. Inspect and install locally

This repository is public and does not require a collaborator invitation for reading/cloning. Repository access does not provide any Metricool or social-account authorization. If URL access is unavailable in Codex, clone/download the public repository into a local folder and inspect that copy. Do not ask for the owner's authentication or alter account settings to read a public repository.

Clone/download the repository URL actually supplied by the user into a folder they can keep. Inspect README.md, both SKILL.md entrypoints and install.py before running them. Never invent a repository URL. The package contains:

- video-editor: recorded footage → edited videos/reels, colored word captions, QA;
- metricool-publish: platform descriptions, review/approval, the user's own Metricool connection, scheduling/publication through the connected tool.

Run `python3 install.py` (`python` on Windows when appropriate). `--skill video-editor` or `--skill metricool-publish` installs only that part. Default location is `$CODEX_HOME/skills`, otherwise `~/.codex/skills`. Existing different installations are preserved; inspect before updating, and don't erase custom work. `--link` is optional local development mode, not a requirement for ordinary users. New sessions may be needed for skill discovery.

Check Python 3.10+, FFmpeg/ffprobe (libx264 and FFV1 encoders), Pillow and a local suitable font. Python packages should go into a compatible virtual environment rather than modifying an unrelated user's environment. Use the selected environment interpreter for every subsequent video command; installing Pillow in a virtual environment does not make it available to a different system Python. Show the prerequisite check result in plain language. Install only what the requested workflow needs, using current official instructions. Colored word captions need Pillow. Local transcription can use faster-whisper or whisper.cpp with a supplied/cached model. No cloud API key or other assistant is required. Model downloads are distinct from uploading footage; explain them when needed.

Run the included tests when implementing/upgrading, or a small synthetic smoke test when onboarding. Do not upload a test post to check installation. Do not bring private brand guides, token files, raw footage or author-specific paths from another machine into this repository.

## 2. Connect the new user's Metricool only if requested

Follow skills/metricool-publish/references/setup.md. Prefer an available Metricool integration in the user's Codex environment. Otherwise inspect local CLI support and add the official HTTP/OAuth MCP at `https://ai.metricool.com/mcp`, then authenticate using `codex mcp login metricool`.

If browser/computer control is available and the user wants assistance, use the documented tools to navigate. Hand control to the user for login, MFA and consent. Never ask for passwords/tokens in chat or capture them into artifacts. If control is unavailable, guide them step by step. Do not promise browser takeover in every Codex installation.

Verify by reading brands and connected networks. Let the user choose their brand and destinations, language, timezone and whether to reuse a supplied voice guide. Do not assume the author's accounts or an event brand. A connected account is not publication consent.

## 3. Run the workflow on their material

1. Analyze the user's video and select three distinct complete stories with reasons.
2. Create vertical reels with deliberate crops, subtle motivated zooms and colored active-word captions, using the spoken language for on-screen titles and captions unless the user explicitly requests translation. The social-description language is a separate choice. Inspect what a portrait crop loses; use a suitable fitted/padded composition if necessary.
3. Run final-file QA on all three reels: dense sheets, exact joins, transcript when applicable, audio measurements and explicit remaining gaps. Do not call lip sync or listening passed when not actually checked.
4. Write separate editable descriptions for the chosen networks/brand. Instagram has a maximum of five hashtags in this workflow.
5. Present playable final files, exact copy, destinations, dates/timezone and QA limits. Ask for explicit publication approval only now, when there is a concrete package to review. If the user asked only for drafts or installation, stop at that requested scope.
6. Record real approval; bind it to media/copy/destinations/timing. A changed file or text invalidates that approval.
7. After approval, use the user's connected Metricool tools, upload only as approved, schedule once, read back and report actual status/links. Multiple Stories are separate posts at least one minute apart per network. A timeout is Unknown until reconciled, not a reason to create duplicates.

## What setup completion means

Report installed skills, tested local capabilities and Metricool connection status separately. If no account was connected, say so plainly without calling the implementation broken. Do not claim live publication was tested from local unit tests. The public package should remain free of personal account IDs, credentials and real user media.
