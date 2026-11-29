---
name: metricool-publish
description: Prepare network-specific social descriptions and reviewable video campaigns, guide a new user's Metricool connection, and schedule or publish through their connected Metricool tools only after explicit approval of the final media, copy, destinations and timing. Use for Metricool publishing and onboarding; not for editing footage alone.
---

# Metricool Publish

Turn finished media into reviewable posts, then execute only the publication the user explicitly approves. Works with Codex and the user's own Metricool account; no other assistant, private directory or existing brand/account ID is required. The local Python helpers prepare/guard actions; **actual Metricool writes are performed by the connected Metricool MCP tools**, whose live schemas must be read. No credentials are bundled.

`S` is this skill's folder. For a new user or missing connection, read [setup.md](references/setup.md). For a complete one-video → three-reels workflow, use the installed video-editor skill's [reels workflow](../video-editor/references/reels.md) when available. If only this skill is installed, finished videos are sufficient; do not claim it edits footage itself.

## Prepare a concrete review

Confirm the user's brand, networks, language and posting intent from their brief or available connected context. Read their supplied voice guide; do not copy another user's private profile. Default descriptions to Romanian for this package unless the user requests otherwise; retain the original video language unless translation is requested. Write separate Instagram/Facebook descriptions; LinkedIn may need more context. Apply the user's five-hashtag maximum to Instagram, preserving diacritics. Stories have no caption text in this workflow and each asset is a separate post.

List the real accessible brands and connected destinations using read-only Metricool tools. Resolve the brand ID from that live result; never reuse example IDs or infer an account from a logo/name alone. If onboarding is still incomplete, finish local media/copy drafts with destinations clearly unresolved; stop only the dependent publication steps.

Run QA on the exact final video, review all generated sheets, and compare its final-file transcript to the retained source phrases when speech is present. Use video-editor's documented final QA when installed; preserve a compatible report from another actual checker otherwise. For event clips inspect projected speaker/title, framing, bystanders, stage position and diacritics. Report missing listening/lip-sync/independent video coverage. Ask the user to listen to any video carrying audio before posting; do not claim their approval is proof you listened. A user may explicitly accept a disclosed gap; do not invent that acceptance.

Use [campaign.md](references/campaign.md) to create `campaign.json` and per-media QA review attestations, with final file SHA-256 values. Show the **playable files, exact platform descriptions, brand/accounts, formats and dates/timezone**, plus any QA limits and required media hosting exposure. The optional three-reel batch normally produces six drafts for Instagram and Facebook. Do not assume three reels belong on the same date or use an inherited posting calendar.

## Explicit approval

**No upload that makes media public, scheduling, or publishing without the user's explicit approval of the concrete package.** A request to build/install this skill, connect Metricool, prepare reels, or say that a clip looks good does not authorize publication. Connection consent is separate from content approval. Local draft preparation needs no additional approval.

Save the actual approving message and chat reference using `campaign.py approve` only after it arrives. A script flag or a Draft/Approved label is not independent evidence of user consent. If only a subset is approved, prepare an exact subset manifest and bind approval to that subset. A change to video bytes, description, destination, schedule, QA or disclosed limitations invalidates the receipt. Relative `scheduled_at: "now"` means the user explicitly requested publication now; the helper materializes a three-minute lead time and that approval expires after 15 minutes.

## Execute through Metricool

Read [campaign.md](references/campaign.md), claim one approved item locally before a remote write, and use the returned intent to fill the live Metricool tool schema. Tool names may be snake_case or camelCase. Never invent fields based on an old example. Verify the chosen network supports the intended format and currently connected account; no implicit cross-posting to other brands.

Prefer native attachments/upload when the live tool can ingest the actual asset. A local path is not a ChatGPT attachment or a public URL. For hosting, use an available provider chosen by the user; `public_link` hosting must be disclosed in the approved package. Do not silently share Drive files publicly or rely on someone else's OAuth token folder. Confirm it is the approved file, fetchable as media, not an HTML viewer/sign-in page. Retain the upload receipt and relationship to the approved media hash.

Create/schedule once per claimed post, then read back the resulting ID and confirm brand, network, text, date/timezone, format and media. Fixed schedules use the approved time with its UTC offset; the project timezone is configurable, with Europe/Bucharest as the example/default. On Windows install IANA timezone data if missing. For multiple Stories, enforce at least one minute between items per network; do not promise millisecond-precise platform order.

A successful schedule is **Scheduled**, not Published. Report the actual planner URL returned by the service; do not invent one. Mark Published only after provider/readback evidence actually establishes publication and includes the available public link. If the tool times out or its result is ambiguous, record Unknown and reconcile the planner before any retry: creation is not idempotent. Continue reporting per-network results honestly; partial success is not full success.

## Delivery and boundaries

Provide each item's local review file, approved text, schedule status and verified remote link when available. Save actual responses/readbacks in the campaign directory and record them with `campaign.py record`. A posting calendar, Monday/Notion integration, personal voice guide or public upload is not automatically added. This skill intentionally has no universal account IDs, credentials, posting cadence or Claude watcher dependency.
