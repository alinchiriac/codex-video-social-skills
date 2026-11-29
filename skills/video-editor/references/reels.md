# One video → three reels → publication-ready drafts

Use when the user requests reels/Shorts or a three-reel repurposing batch. This adds a vertical deliverable option; preserve landscape when that is the requested format. Select three distinct self-contained ideas from the actual recording, not three arbitrary equal-duration slices. Keep meaningful qualifications, cause/effect and a supported hook/payoff. Do not fabricate a third moment if the material cannot support one: explain what is missing.

## Select and frame

Inspect the whole source through transcript plus frame evidence. Write three selections with titles, reasons, exact source ranges and framing choices. Typical short spoken clips can be 20–60 seconds, but duration follows completeness and the destination brief. Platform limits must be checked when a real publication is requested.

Use 1080×1920 by default for reels, preserving a suitable source frame rate. A landscape recording often switches between wide/close shots: inspect each retained shot and give it the right crop anchor. The anchor is crop movement, not face tracking. Split a selected range at existing shot changes when necessary. Keep face/hands/proof visible throughout, especially at zoom extremes. `fit: "contain"` preserves the entire image with a dark padded canvas if a cover crop would destroy the composition; it requires no zoom. An intentional padded design is preferable to cutting off the speaker. Any speaker tracking must use a real available tracker, never a claim that a fixed center crop tracks a face.

## On-screen language

By default, on-screen hook titles, callouts and captions follow the spoken language of each reel. English speech gets English titles/captions; Romanian speech gets Romanian titles/captions. The conversation language and social-description language do not override this. Translate on-screen text only when the user requests it. Network descriptions may independently follow the selected brand language. Record any explicit language override in the project brief.

## Colored active-word captions

For reels default to a stable short phrase with the **currently spoken word in the highlight color**. Keep the other words white. The user can set a different brand color, font and size. Example:

```json
{
  "caption_style": {
    "mode": "active_word",
    "highlight_color": "#FFD54A",
    "base_color": "#FFFFFF",
    "font_ratio": 0.062,
    "bottom": 0.23
  },
  "captions": [{
    "start": 0.1, "end": 1.3, "text": "O idee clară.",
    "words": [
      {"text": "O", "start": 0.1, "end": 0.3},
      {"text": "idee", "start": 0.32, "end": 0.7},
      {"text": "clară.", "start": 0.72, "end": 1.2}
    ]
  }]
}
```

Timings use OUTPUT seconds and displayed text must match the timed words. The Pillow renderer keeps word positions stable across highlight states, then composites the alpha track into the final MP4. Pillow and a local TTF/OTF font are required for colored captions, even if FFmpeg supports libass. `caption_font` chooses a local font file; no font is silently downloaded. Word timing still needs source/end-word inspection.

For selected semantic emphasis instead of moving karaoke, use `caption_style.mode: "emphasis"` and add a zero-based `emphasis` list to each cue, e.g. `"emphasis": [2]` colors only the third word throughout the cue. `phrase` retains plain captions. Highlights must differ from base text color. Do not translate captions automatically; keep the user's requested language.

Prefer 2–4 words per reel phrase and intentional line breaks. Avoid one-word tails flashing for a few tenths of a second. Check all captions at phone size, contrast, platform UI safe areas and face collisions. Inspect the actual highlight color in the exported MP4, not just in source assets. 4 fps sheets can miss very short highlights; add exact-time samples at representative spoken words.

## Batch helpers

Create source-time normalized words using `video.py transcribe`, then a `selects.json` array with exactly three entries:

```json
[
  {"id":"first-idea","title":"First complete idea","reason":"Why this is a strong standalone moment","clips":[{"id":"first-shot","in":1.0,"out":8.0,"anchor":[0.5,0.45]}]},
  {"id":"second-idea","title":"Another idea","reason":"Its distinct hook and payoff","clips":[{"in":12.0,"out":20.0,"fit":"contain"}]},
  {"id":"third-idea","title":"Third idea","reason":"A different useful takeaway","clips":[{"in":24.0,"out":35.0,"anchor":[0.4,0.45],"zoom":[1,1.04]}]}
]
```

These are format examples, not recommended time ranges for an unknown video. Select actual moments. Paths/times must be grounded in inspected footage.

```sh
python3 "$S/scripts/reels.py" prepare footage.mp4 --words project/words.json --selects project/selects.json --out project/reels --profile project/reel-profile.json
python3 "$S/scripts/reels.py" render project/reels/bundle.json --version v1
```

Optional profile fields: `size`, `fps`, `highlight_color`, `base_color`, `caption_font`. The helper makes three editable `edit.json` files and an indexed `bundle.json`, and maps every retained source word through each occurrence. It does not choose moments by itself or generate copy. It rejects identical selections, missing speech timings and words crossing a cut boundary: inspect and correct verified boundaries rather than silently dropping those words. The renderer refuses existing output versions.

Run final-file QA independently for each reel. If revisions change timing, regenerate captions and QA; do not shift only the MP4 and leave captions/schedules stale. Record which exact final files and sheets were reviewed, and all missing audio/sync coverage.

## Descriptions and handoff

When requested, prepare one Romanian description per reel per network, adapting the user's supplied brand voice. Instagram: concise hook, useful context/CTA, at most five hashtags. Facebook: clear conversational context rather than mechanically copying the Instagram hashtag block. Do not invent speaker claims, endorsements or results. Keep draft copy editable and distinguish it from on-screen captions.

For Metricool publishing use the installed metricool-publish skill if available. It resolves the user's own brand/accounts, builds the exact review package and waits for explicit publication approval. Media/description creation does not itself authorize a public upload, scheduling or posting. A typical three-reel Instagram + Facebook package contains three videos and six post drafts; dates and recipients must be the user's choices.
