# Guide a new user through Metricool setup

This is onboarding for the person running Codex now. Do not connect the skill author's account, copy their environment files, or reuse a saved browser session belonging to someone else. Building/downloading this repository does not itself request a login or an external account change.

## Start with available capabilities

Check whether Metricool tools are already connected. If they are, make one read-only brand/account discovery call. A successful login command alone does not prove that tools are available in the current chat. New sessions or a client restart may be needed; explain the actual observation.

If the user's Codex environment offers a Metricool integration, guide them through installing/connecting that integration and the Metricool authorization screen. Discover it through the client's available integration tools rather than embedding a private plugin ID in this repository. Do not require them to connect two copies of Metricool.

If there is no suitable built-in integration, use the official remote MCP endpoint over HTTP/OAuth:

```sh
codex mcp add metricool --url https://ai.metricool.com/mcp
codex mcp login metricool
```

These are Codex commands, not commands for another assistant. First inspect `codex mcp --help`, `codex mcp add --help` and `codex mcp login --help` on that machine. Versions can differ. A convenience helper is available:

```sh
python3 "$S/scripts/setup_metricool.py"
python3 "$S/scripts/setup_metricool.py" --connect
```

The first command only checks local prerequisites/configuration and prints no private headers. `--connect` is for a user who actually requested setup; it adds the official endpoint if absent and starts their own browser authorization. It refuses to replace a differently configured server. It never creates or publishes a post. On Windows use `python` when appropriate.

If the Codex CLI is missing, use the connection UI available in that Codex app, or help the user install the official Codex CLI using current OpenAI instructions. Do not require a separate assistant, an API key, a Node package bridge, or the skill author's Python environment.

## Browser/computer assistance, when available

If the user wants help operating the browser and Codex exposes browser/computer tools, read those tools' current documentation and use them to navigate the Metricool connection or social-account settings. Availability varies by client; do not promise computer control where it is absent.

For password entry, MFA, CAPTCHAs, signing in to a social network or granting account access, hand control to the user using the documented takeover mechanism. They complete those steps in their own browser. Never ask them to put passwords, tokens or recovery codes in chat, the repository, screenshots or command arguments. Resume only after control is returned, following the browser tool's lifecycle rules. Without computer tools, give the same steps in plain language and let the user perform them.

In Metricool they may need to create a brand and connect their own Instagram/Facebook accounts. Guide them using the official current network connection instructions; do not guess that a personal profile, Page, Instagram account or permissions are already suitable. No test post is needed to validate onboarding. Finish by reading accessible brands and connected networks, then have them select the intended destinations.

## MCP versus REST API

Prefer OAuth through Metricool's MCP for this skill. The current official docs distinguish MCP account access from direct REST API access, whose plan requirements differ. Do not tell a user they need a paid API plan merely to use the OAuth MCP. Check current plan/network limits when onboarding or before a real action; do not bake quota numbers or supported formats into permanent promises.

If the OAuth flow fails, preserve the observed error and check the official connection troubleshooting guide. Do not silently switch to tokens, ask for broad credentials, overwrite existing MCP config, or claim the connection succeeded. Local editing/draft work can continue while connection work is pending.

Sources checked 2026-11-29; recheck for live setup:
- [Metricool MCP connection](https://help.metricool.com/how-to-connect-metricools-mcp-eqp9h)
- [Metricool MCP vs API plan requirements](https://help.metricool.com/mcp-limits-and-plan-requirements-h72jg)
- [Metricool social-account connections](https://help.metricool.com/how-to-connect-social-media-and-ad-platforms-to-metricool-qrkvn)
- [OpenAI Codex MCP guidance](https://developers.openai.com/codex/mcp/)
