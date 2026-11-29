# Graphics and music

## Contextual graphics

Use the words and objects in the footage to decide what benefits from an insert: a named product screenshot, a simple before/after supplied by the user, a process diagram, a number with its unit and source. Give each element a stable ID, purpose and output-time interval in edit intent. Avoid showing text that merely duplicates captions.

The bundled renderer composites static PNG files with output-time start/end and normalized x/y placement. Author original PNGs with a local tool such as Pillow if available. Size artwork for the output canvas; transparency is supported. Never assume a font exists. For animated diagrams/cards/charts, use an available HTML/video renderer (HyperFrames if installed) or a local FFmpeg composition. Read its installed documentation before use; do not download a rendering system automatically. Baseline editing must still work without it. No Claude-specific watcher, runner or directory is part of the workflow.

Validate schedules against edit intent AND inspect actual exported pixels. A declared element does not prove visibility. Check entrance, midpoint and exit, mobile text size, collisions with captions, face/object coverage and correct semantic timing. Long static diagrams are intentional stills, not necessarily export freezes.

## Music choice

If music is useful, propose 2–3 distinct directions grounded in the edit, for example quiet percussive electronic for a brisk demo versus sparse warm instrumentation for reflection. State tempo range as an editorial target, not a measurement unless analyzed. Prefer instrumental arrangements under dense speech. Judge actual tracks by their useful section, emotional fit, vocals, density and transitions.

Use supplied files or an explicitly available licensed source. Search current catalogs only when needed, through installed tools or browsing. Record title, artist, source URL/path, license evidence, attribution and intended usage in `music-notes.md`. Do not redistribute library music with the skill repository. A subscription or search result alone does not establish permission for a particular use. If the user chooses, make a short A/B preview with the same voice passage; otherwise pick within their brief and explain.

Begin with a quiet bed and fades. A fixed dB gain is not a guaranteed voice/music ratio; tracks have different mastered levels. The bundled music gain defaults to -24 dB with optional sidechain ducking. Measure the final file and listen, including quiet words, intro/outro and phone playback. Do not force picture cuts to musical beats at the expense of speech. Avoid arbitrary whooshes; effects should have an on-screen cause.
