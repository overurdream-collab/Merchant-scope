# MerchantScope — OpenCode Free primary, DeepSeek paid fallback opt-in

The user successfully tested the free model `opencode/deepseek-v4.1-flash-free` from OpenCode 1.19.5 within Ubuntu-24.04 under WSL on 2026-12-01 (response: `OK`).

**This confirms only basic provider connectivity**. Marketing generation, quality, commercial accuracy, actual free tier quotas and the MerchantScope integration itself have not yet been live validated on the user's computer.

## Automatic routing

| Task | Backend | Approval |
|---|---|---|
| Documented merchant content, competitors, audience, prospecting, proposal drafts | OpenCode CLI + `opencode/deepseek-v4.1-flash-free` | Requires per-request external processing opt-in; output pending independent review |
| Same tasks, if the free model fails | Paid DeepSeek API **only** if explicitly enabled by operator | `MERCHANTSCOPE_ALLOW_PAID_FALLBACK=1`, key and model required |
| Code and tests reviewed by development agent | Separately enabled OpenCode plan agent | `MERCHANTSCOPE_OPENCODE_ENABLED=1` and separate model |
| Citation checks, quote arithmetic, decision gates | Local Python | Never requires paid model |

OpenCode **is not a second model**; it invokes the external DeepSeek model. Free hosting is subject to third-party limits. No model runs on an 8 GB laptop locally.

## Configure WSL locally (without copying secrets)

In the WSL terminal, verify the binary:

```bash
/home/zain/.opencode/bin/opencode --version
/home/zain/.opencode/bin/opencode run --model opencode/deepseek-v4.1-flash-free 'Reply with OK only'
```

For MerchantScope Python started inside WSL, set the path then verify the adapter:

```bash
export MERCHANTSCOPE_OPENCODE_BINARY=/home/zain/.opencode/bin/opencode
export MERCHANTSCOPE_ALLOW_PAID_FALLBACK=0
python3 scripts/check_hybrid.py
python3 scripts/check_hybrid.py --live
```

The `--live` check makes one OpenCode model request and verifies **structured JSON output**. It does not upload any merchant records. It may consume free-tier quota.

The existing `compose.yaml` builds a legacy Docker pilot **without OpenCode installed**. The OpenCode path inside Ubuntu is not visible to that container. For live free inference, launch the Python pilot **in WSL**, or build a separate authenticated internal OpenCode service later, with strict permissions and API checks. Do not mount the full Windows home, OpenCode credential directory or local user sessions into a web container.

## Optional paid fallback (disabled by default)

For explicit fallback, a human operator must set all of:

```bash
export MERCHANTSCOPE_ALLOW_PAID_FALLBACK=1
export DEEPSEEK_API_KEY='read-from-your-secret-store'
export MERCHANTSCOPE_DEEPSEEK_MODEL=deepseek-chat
```

Never commit or share live API keys. Direct paid API is not necessary for the free path. The separate `--paid-live` smoke sends a paid API request only when explicitly invoked.

## Safety and cost boundaries

- Local pilot API requires `allow_external_processing: true` for every analysis; the checkbox is unchecked by default. This sends selected evidence text to the OpenCode-hosted model provider (or opted-in paid fallback). Follow source license, platform terms and any applicable privacy/consent requirements.
- Free CLI uses `--pure --agent plan --format json --model opencode/deepseek-v4.1-flash-free`, runs inside a throwaway empty directory, restricts output and duration, and **does not grant auto permissions**. This is not a sandbox or guarantee that a configured OpenCode plugin cannot access the host; inspect installed plugins/MCP and global configuration before transmitting sensitive material.
- Source prompt is passed to a local child process as CLI argument; it could be visible to other local processes and potentially retained in OpenCode session records. Never supply secrets, customer personal information or private content without authorization.
- 150s timeout, 19,000-character prompt cap, 400KB JSON event limit, no shell interpolation and no retries. A malformed response or exhausted free quota fails closed unless explicit paid fallback is configured.
- Free sessions may be rate limited, unavailable or discontinue; do not assume unlimited commercial use.
- AI recommendations remain `pending_review`, must cite existing evidence IDs and require independent human approval. No message sending, ad spending or automatic proposals.
- CI uses mock model transports and cannot prove actual free structured-JSON analysis on the user's WSL. Run the documented `--live` smoke manually.
- The production-grade PostgreSQL API still requires separately audited model integration: do not treat this SQLite pilot adapter as a fully deployed SaaS.

## Official reference

OpenCode [CLI usage and JSON output](https://opencode.ai/docs/cli/commands/).


**OpenCode 1.19.5 compatibility:** the CLI help on the user's installed version lists `--pure` but not `--standalone`; all scripted invocations now use `--pure`. Keep `--auto` disabled. To verify the actual free model and structured event output in Ubuntu:

```bash
/home/zain/.opencode/bin/opencode run --pure --agent plan --format json --model opencode/deepseek-v4.1-flash-free 'Return only this JSON object: {"status":"ok"}'
```

The output is newline-delimited JSON event objects; a `text` event's `part.text` should contain the requested JSON. If the model declines structured output or the free quota runs out, fail closed.
