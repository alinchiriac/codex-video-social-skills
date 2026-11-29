---
name: video-editor
description: Edit recorded footage into coherent videos or reels by selecting takes, choosing deliberate cuts, adding restrained zooms, contextual graphics, captions and music, and reviewing the rendered result. Use for footage editing and revisions; not for generating a video from scratch or script-only writing.
---

# Video Editor

Act as an editor: understand the footage, choose a coherent story, then execute and verify it. This skill runs in Codex with local Python and FFmpeg. It requires no other assistant, plugin, private project, or account. Bundled commands below use `S` for this skill directory; resolve it from this SKILL.md, never from the current directory. Quote paths. The `python3` examples mean the Python interpreter selected during setup: activate its virtual environment or use that interpreter explicitly, including the Windows equivalent.

## Start from the material

Reuse the user's files, notes and existing edit decisions. Ask only for missing source files or consequential creative choices. If no brief is supplied, infer a restrained first cut in the source aspect ratio and language; record the assumption. Do not silently turn a horizontal recording into a vertical reel. An explicit request for a reel/Short implies 9:16. Target duration follows the story unless specified.

Run `python3 "$S/scripts/video.py" doctor` and `inspect SOURCE --out PROJECT/inspect.json`. Read [toolkit.md](references/toolkit.md) for executable commands and edit format. Keep sources untouched, generated files in the project directory, delivered versions as new filenames. Do not collect or copy credentials.

Extract representative frames with `frames SOURCE --out PROJECT/source-frames`. Inspect the actual images with available vision tools; sample additional times around changes and candidate moments. A transcript alone cannot identify good expressions, relevant demonstrations, bad framing or a misleading insert. To transcribe locally, use the optional `transcribe` command or supplied word timings. Read the transcript together with the visual evidence. When audio playback/listening is unavailable, mark that review as missing; frame sheets and transcripts are not listening.

## Reels and repurposing

For vertical reels, colored active-word/keyword captions, or a three-reel batch from one recording, read [reels.md](references/reels.md). Use its local batch helper for editable selections and occurrence-aware word mapping. Default reels to short phrases with a configurable highlight on the spoken word. Three distinct stories, their final QA and network-specific descriptions precede any publication approval. For publishing, use metricool-publish only when installed and requested; editing alone never authorizes posting.

## Make editorial decisions

Read [editing.md](references/editing.md) for selection, cut, zoom, graphic and caption guidance. Identify strong moments by meaning, delivery, useful demonstration and technical quality. Compare alternate takes; do not automatically choose the last take or highest volume. Preserve necessary context, qualifications and approved copy.

Save `selects.md` with source/time ranges, reasons to keep/drop, and an intended story. For an authorized finished edit, continue into execution without an additional approval gate. Offer alternatives only when the choice materially changes the user's message.

Write `edit.json` as edit intent before rendering: stable clip IDs, source in/out, framing, zoom and reasons. Reordered/reused footage creates separate clip occurrences. Captions, graphics and music placements use OUTPUT time. Recompute them whenever cuts change; never apply an offset guessed from total removed duration. The renderer writes `timeline.json` with effective frame-grid boundaries and occurrence IDs. Read it before anchoring final captions or graphics.

Default zooms to none. Add a small motivated punch-in or gradual push when it supports an interesting claim, reaction or detail. Verify eyes, hands and the demonstrated object remain visible through the move. Graphics explain or provide evidence: do not invent statistics, results or UI to decorate a claim. Use licensed/user assets or create simple original diagrams. For contextual graphic authoring and advanced rendering read [graphics-music.md](references/graphics-music.md). Rich motion tools are optional, never assumed installed.

On-screen titles, callouts and captions stay in the spoken/source language unless the user explicitly requests translation or a different on-screen language. Social descriptions may independently use the brand language. Fix recognizer errors, names and Romanian diacritics, preserve meaning and uncertainty, and avoid paraphrasing by default. For ordinary videos use phrase captions unless requested otherwise; reels default to colored active-word captions when reliable word timing is available. Explicitly report missing word timing instead of pretending phrase captions are word-synced. Review line breaks, contrast, mobile readability, safe areas and collisions with faces/graphics.

## Music and sound

Use [graphics-music.md](references/graphics-music.md) when choosing music. Describe fitting mood, tempo range, instrumentation and edit moments; search actual tracks if requested and tools permit. Match voice intelligibility and the story. Record source/license evidence for a selected file. Unknown licensing stays unknown. No track/library subscription is required. Do not buy, publish or upload footage to a service merely to finish local editing. Missing music can be reported with useful search directions and a clean voice-only version.

## Execute, review, deliver

Use bundled `render` for base cuts, per-clip framing/zoom, phrase captions, static PNG overlays and an optional music bed. Use another available local renderer for more complex needs; keep the same edit intent and evidence. Never claim an unsupported feature was rendered. HDR footage needs an explicit color-managed pipeline; the bundled baseline renderer rejects it rather than silently damaging color.

Read [qa.md](references/qa.md). For speech edits, transcribe the actual final MP4 when a local backend/model is available, compare its meaning and retained phrases to the source selections, and re-probe suspicious seams in short windows. A fresh transcript can hallucinate connecting words or miss clipped syllables; it never proves a clean cut by itself. Record missing transcription coverage explicitly when unavailable. For intentionally muted edits, mark speech/audio checks not applicable only after verifying the intended mute.

Run `qa` on the actual MP4 with its `timeline.json` and `--transcript` when produced. Its default dense evidence samples the whole file at 4 fps; inspect the filmstrips, then inspect exact frame grabs around joins and suspicious windows. Generated sheets are not reviewed sheets. Read [event-review.md](references/event-review.md) for stage/event story checks, visible speaker titles and name diacritics.

Keep AV synchronization as a separate review item: matching trims, durations or intelligible transcription do not establish lip sync. Use visible speaking moments with supported audiovisual playback or a real local lip-sync checker. If unavailable, report it unverified. An optional second video-capable review is useful if already available and authorized, but must not require Claude, upload footage implicitly, or be claimed completed when absent. Review every seam with context and listen to the full rendered edit if supported, particularly first/last words, retakes and music masking. Technical checks cannot approve narrative, framing or caption meaning. Mark those individually reviewed, failed, or not reviewed in `qa-review.md`.

Repair issues within the editing brief, render a new version and repeat affected checks. After three unsuccessful repair rounds on the same defect, deliver the evidence and specific blocker; do not label it a clean pass. A skipped check is not a pass.

Deliver the MP4, editable `edit.json`, `timeline.json`, subtitle file if present, and a concise QA coverage report. Lead with the playable local video or file link. Explain material limitations. A review site, Git push, paid service, or public upload is optional and needs the user's requested scope.
