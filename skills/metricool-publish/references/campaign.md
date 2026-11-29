# Local approval and Metricool execution

`campaign.py` uses only Python's standard library, plus IANA timezone data (on some Windows installations: `python -m pip install tzdata`). It makes **no network calls**. It validates media/copy/QA, records a real approval supplied by the user, and protects against accidental resubmission. Codex performs actual publishing through its user's connected Metricool tools. This is not a REST API wrapper and has no secret configuration file.

## Manifest

Create a local `campaign.json` after media, copy and real brand discovery are ready:

```json
{
  "version": 1,
  "brand": {"id": "REAL_ID_FROM_METRICOOL", "name": "User-selected brand"},
  "timezone": "Europe/Bucharest",
  "posts": [
    {
      "id": "reel-01-instagram",
      "network": "instagram",
      "kind": "REEL",
      "media_file": "deliver/reel-01-v1.mp4",
      "qa_review": "qa/reel-01-review.json",
      "text": "The exact approved description, in the user's chosen voice.",
      "scheduled_at": "2030-01-15T10:00:00+02:00",
      "media_policy": "metricool_attachment",
      "limitations": []
    }
  ]
}
```

The example is not a usable account or an instruction to schedule in 2030. Replace the ID using a live brand lookup and dates from the user's actual brief. Paths resolve relative to the manifest. Use separate items for network-specific copy/schedules; one asset may serve two approved destinations. `REEL`, `POST`, `STORY` are local intent labels and must be mapped to the current live tool schema. Support in this manifest does not promise the target account can publish every format.

A QA review attestation for each final video has this shape:

```json
{
  "media_sha256": "SHA256_OF_THE_ACTUAL_FINAL_FILE",
  "technical": "passed",
  "visual": "passed",
  "transcript": "passed",
  "audio_listening": "not_verified",
  "av_sync": "not_verified",
  "notes": "Describe actual reviewed sheets/windows, the checker and any unavailable capabilities."
}
```

Use `not_applicable` only when appropriate, e.g. speech transcription on an intentionally silent edit. Never generate a passed attestation without doing the check. Any unverified transcript/listening/sync category must also be listed in the post's `limitations` and shown in the review. Technical/visual failures block approval. User acceptance of disclosed gaps must be explicit; `--accept-limits` records that acceptance, it does not create it.

## Prepare and approve

```sh
python3 "$S/scripts/campaign.py" review project/campaign.json
```

Show the exact local videos, copy, destinations, schedule and hosting policy. Wait for explicit publication/scheduling approval. If the user approves only part of the campaign, build that exact approved subset before recording consent.

Only then, using the user's actual message/reference:

```sh
python3 "$S/scripts/campaign.py" approve project/campaign.json --out project/approval.json --message "ACTUAL USER APPROVAL" --reference "ACTUAL CHAT MESSAGE REFERENCE"
```

Add `--accept-limits` only if the real approving message explicitly accepts the displayed QA gaps. Do not run this command during setup or a simulated product demo. The receipt binds the complete manifest, media SHA-256 and QA hashes. It expires after 24 hours for submitting fixed schedules (the scheduled date itself may be later); `scheduled_at: "now"` has a 15-minute approval window and gets a three-minute lead at submission. Dates need an explicit UTC offset; use the configured IANA timezone for user-facing dates and handle daylight-saving ambiguity explicitly. A fixed time that has passed needs a new approved time, not a silent shift.

The receipt is a local accident-prevention mechanism and audit record, not cryptographic proof that a human clicked approve. Codex must still obtain real consent in the conversation and never manufacture a message/reference.

## Claim, map, submit and verify

Before each actual remote creation:

```sh
python3 "$S/scripts/campaign.py" claim project/campaign.json reel-01-instagram --approval project/approval.json --ledger project/publication-ledger.json
```

This atomically records `submitting` and returns the approved intent. Inspect the live Metricool tool schema and map:

- brand to the real brand/blog identifier;
- network and format to provider-specific options;
- exact description;
- concrete date/timezone, with automatic publication only as approved;
- the actual accepted media attachment or fetchable media URL.

Metricool integrations differ: current docs use `create_scheduled_post`, older tools may expose `createScheduledPost`. Discover available schema and read-only brand/planner tools rather than copying a frozen API payload. Official reference: [scheduling with Metricool MCP](https://help.metricool.com/schedule-and-edit-posts-through-an-llm-with-metricools-mcp-p8y4b).

If media must be uploaded to a public-link host, approval must include `media_policy: "public_link"`. Use the user's available hosting connection and confirm that the bytes/reference correspond to the approved file. Do not set public Drive permissions during mere draft preparation. No Drive credential path or hosting account is assumed. If direct local upload is supported, use that documented capability; a string containing a local filesystem path is not a remote attachment.

Before any create call, inspect the planner for an existing matching post, particularly after a previous session, a timeout, partial success or a changed manifest. A local ledger cannot prevent duplicates across different machines or manually copied campaign directories.

After submission, read back the actual remote post. Save real response/readback evidence, then record e.g.:

```sh
python3 "$S/scripts/campaign.py" record project/publication-ledger.json reel-01-instagram --state scheduled --remote-id ACTUAL_REMOTE_ID --planner-url ACTUAL_RETURNED_HTTPS_URL --evidence project/receipts/actual-readback.json
```

Record `unknown` after an ambiguous timeout, with actual error evidence; never retry creation blindly. `failed` also stays reserved until reconciliation. Missing planner links stay missing; don't invent URLs. `published` needs actual publication evidence, not a successful scheduling response. The helper stores the supplied evidence; it does not independently contact Metricool to verify the operator's claims. The skill's readback step is therefore essential.

The ledger lock stops concurrent local claims; an existing lock must be investigated, not deleted automatically. A previously claimed ID cannot be claimed again. If copy/media/schedule changes after approval, its hash no longer matches. Reconcile any already created posts and obtain a new exact approval before changing them remotely.

## Stories and reporting

One media item per Story; no caption text in this workflow. Multiple Stories require explicit schedules at least 60 seconds apart per network. No assumed sticker/link support or exact platform execution order. Record status independently for each destination. Do not mark a whole six-post campaign Posted because one Instagram item succeeded.
