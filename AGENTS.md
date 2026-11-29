# Repository guidance

For new-user installation/onboarding requests, read START_HERE.md and README.md, then the relevant skill entrypoint. Do not run account connection or publication while merely building, inspecting or testing this package.

Keep the skills portable: no private paths, account/brand IDs, credentials, original footage or specific assistant/runtime dependencies. Test rendering and approval guards using synthetic media and mock local receipts. Actual Metricool calls use the new user's connected MCP tool with its live schema, after explicit content publication approval. Local approval flags are audit aids, not a replacement for that consent.

Do not publish this repository or media unless the user explicitly requests the external action. No subagents are required for routine implementation/testing here.
