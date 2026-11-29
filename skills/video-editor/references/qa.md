# QA of the delivered file

The bundled `qa` runs ffprobe, full decode, duration comparison with the intent timeline, loudness/true-peak measurement, black/freeze/silence candidate detection and frame extraction around every join and at intervals. It reports technical findings and explicitly leaves human/vision/audio judgments unverified. Detection events are review candidates, not automatic failures: black fades, static slides and deliberate silence can be valid.

Inspect the JSON report and actual extracted frames. For suspicious joins get denser frames and a short audiovisual subclip around the event. At full resolution check glyphs that look corrupt in thumbnails. Caption/graphic windows need additional samples at entrance, midpoint and exit, especially after rerendering. Use a phone-size preview for readability. Sampling cannot prove every frame is correct.

Write `qa-review.md` with the rendered version, each category's reviewed/failed/not-reviewed status, observed timestamp evidence and unresolved defects:

- Story and source fidelity: context, meaning, approved copy, alternate takes.
- Cuts: whole words, no unintended repeats, clicks, flashes or broken gestures.
- Framing: eyes/head/hands/demo content preserved, including zoom extremes.
- Captions: spelling/diacritics, accurate text, timing, line breaks, contrast, safe areas.
- Graphics: correct fact/object at the correct time; no unexplained missing elements.
- Audio: intelligible dialogue, music underneath, no clipping or distracting artifacts.
- Export: full playback/decode, expected streams, duration, ratio, frame rate and color.

Audio review requires listening through a supported playback/perception tool. Waveform/loudness/transcription checks support review but do not substitute for listening. Record any unavailable capability explicitly. Do not claim full audio QA from reading a transcript.

Loudness targets depend on destination and content. Around -16 LUFS and <= -1 dBTP are useful starting points for spoken social video, not universal acceptance thresholds. The helper measures, never certifies artistic quality. Report missing expected audio as an error. Review desynchronization from a visible speaking moment, not stream durations alone.

## Fixed final-file pass

For speech deliverables, obtain a fresh transcript of the final export if the local engine/model is available. Compare retained ideas and phrase endings with the intended source selections. Inspect local windows when a seam is suspicious. Avoid a literal full-transcript diff as an automatic gate: ASR can insert connecting words, merge repetitions and invent words at joins. Source waveforms, isolated probes and listening arbitrate a finding. Word timestamps alone do not prove that consonants survive a cut.

Use the default 4 fps filmstrips for the full file and exact adjacent-frame samples at every editorial join. Record which sheets/windows were actually inspected. At suspicious text or faces, open a higher-resolution frame. See event-review.md for speaker/title, stage-position and bystander checks.

Audio coverage is distinct: loudness/true peak, digital full-scale candidates, long pauses, listening, and AV sync. The helper detects possible digital clipping, not every form of distortion. Silence may be intentional; do not cut every flagged pause. Identical video/audio duration, matching trim graphs or a correct transcript do not prove lip synchronization. Measure with a real lip-sync tool or inspect supported audiovisual playback at several speaking moments. Mark the check unverified if neither is available.

A second independent video review is optional when a suitable capability is already available and its use is authorized. Record what it actually saw/heard and its timestamps. It cannot be replaced by claiming that a frame-only tool watched the video. No specific assistant or plugin is required. User approval before posting is a publication decision, not technical or editorial QA evidence.
