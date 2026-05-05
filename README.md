# india-water-data

Python client and CLI for the [India Water Resources Information System (WRIS)](https://indiawris.gov.in/) API.

Covers **all 27 official WRIS dataset endpoints** across both the administrative (state/district) and basin (basin/tributary) hierarchies — groundwater, rainfall, reservoir storage, river discharge, soil moisture, evapotranspiration, snowfall, and more.

> Status: **alpha (v0.1.0)** — admin-hierarchy collection works end-to-end; basin-hierarchy collection is wired but needs a community-contributed basin/tributary list to drive it.

## Features

- All 27 WRIS datasets, registered and discoverable: `iwd list-datasets`
- Single CLI surface: `iwd collect <dataset> --state <s> --district <d> --from <yyyy-mm-dd> --to <yyyy-mm-dd>`
- Resumable bulk collection — interrupt with Ctrl-C, run again to continue
- Per-request rate limiting and retries with exponential backoff
- Bring-your-own-key: optional `WRIS_API_KEY` header for the day WRIS adds auth
- AGPL-3.0 licensed

## Install

`india-water-data` isn't on PyPI yet (coming with v0.2). Until then, install directly from GitHub:

```bash
pip install git+https://github.com/DrJagadeeshG/india-water-data.git
```

Or clone and install editable for development:

```bash
git clone https://github.com/DrJagadeeshG/india-water-data.git
cd india-water-data
pip install -e ".[dev]"
```

Verify the install:

```bash
iwd --help
iwd list-datasets   # should list all 27 endpoints
```

Requires Python 3.9+.

## Quickstart

```bash
# 1. List every dataset the WRIS API exposes
iwd list-datasets

# 2. Probe each endpoint to see which ones currently return data
#    (best first command to run after install — catches network issues
#    and shows you which dataset / agency / location combos work today)
iwd test-endpoints

# 3. Collect groundwater levels for one district
iwd collect groundwater-level \
  --state Karnataka --district "Bengaluru Urban" \
  --from 2020-01-01 --to 2025-12-31

# 4. Collect rainfall for a whole state, all districts (default agency CWC)
iwd collect rainfall --state Maharashtra --all-districts \
  --from 2024-01-01 --to 2024-12-31

# 5. Collect from the basin hierarchy
iwd collect rainfall-basin --basin Krishna --tributary Bhima \
  --from 2024-01-01 --to 2024-12-31

# 6. Show progress / resume
iwd status
```

JSON files land under `./data/raw/<dataset-slug>/<state>/` (or `./data/raw/<dataset-slug>/<basin>/` for basin hierarchy). Re-running the same command resumes — already-collected (location, agency, date-range) tuples are skipped.

## Web dashboard (optional)

A lightweight FastAPI + HTMX + Plotly dashboard ships in the `[ui]` extras.

```bash
pip install india-water-data[ui]
iwd ui                       # opens http://localhost:8000 in your browser
iwd ui --port 8765 --no-browser
```

What you get on a single page:

- **AI resolve box** — type *"groundwater data for Bangalore"*; the picker auto-fills (uses the resolver from the AI section below; works without an AI key thanks to the alias dict).
- **Cascading pickers** — pick a state, district list refreshes inline (HTMX, no page reload).
- **One-click collect** — fires a single live API call to WRIS, renders an interactive Plotly time-series chart, an OpenStreetMap station map, and a downloadable raw-records table.
- **Graceful empty states** — if WRIS returns "No data found", you see the API's own message in an amber callout instead of a blank screen.

No JS framework, no build step, no separate frontend repo. ~700 lines of Python + HTML total. Runs entirely from `pip install`.

## AI features (optional)

`india-water-data` ships with optional AI-assisted commands powered by [LiteLLM](https://github.com/BerriAI/litellm), which means **any provider works** — OpenAI, Anthropic Claude, Google Gemini, Groq, Mistral, Together, Cohere, Bedrock, Azure, or a local Ollama.

> **🔑 Bring your own key — every user supplies their own.**
> Nothing in this repo or on PyPI ships with credentials. You install, sign up with any AI provider, and drop *your* key into *your* local `.env`. The maintainers never see, store, or pay for your AI usage.

### Free / cheap provider options

You don't need a paid plan to use the AI features. Common starting points:

| Provider | Cost | How to get a key |
|----------|------|------------------|
| **Google Gemini** | Generous free tier (15 req/min, ~1500/day on Gemini Flash) | [aistudio.google.com](https://aistudio.google.com/apikey) |
| **Groq** | Free with rate limits, fastest inference | [console.groq.com](https://console.groq.com/keys) |
| **Ollama (local)** | $0, no key, runs on your laptop | [ollama.com](https://ollama.com/) — install + `ollama pull llama3.2` |
| **OpenAI** | Pay-as-you-go, $5 starter credit | [platform.openai.com](https://platform.openai.com/api-keys) |
| **Anthropic Claude** | Pay-as-you-go, free trial credits | [console.anthropic.com](https://console.anthropic.com/) |

The resolver only calls AI when its fast path (alias dict + fuzzy match) can't resolve a query — so for most users, AI cost is effectively zero even on paid plans. Pass `--no-ai` to disable AI entirely.

> Step-by-step video walkthrough for OpenAI / Anthropic / Google AI keys: [youtube.com/watch?v=7l41QHBYbnw](https://m.youtube.com/watch?v=7l41QHBYbnw)

### Setup

```bash
pip install india-water-data[ai]
```

Then in `.env`:

```bash
AI_PROVIDER=anthropic           # openai | anthropic | gemini | groq | ...
AI_MODEL=claude-haiku-4-5-20251001
AI_API_KEY=sk-ant-...
```

Verify it works:

```bash
iwd ai-test                    # smoke-tests your provider+model+key
```

### Natural-language location resolver

Type queries the way you think them; the resolver maps them to exact WRIS params using a fast-path alias dictionary (Bangalore→Bengaluru Urban, Bombay→Mumbai City, Mysore→Mysuru, …) plus an AI fallback for everything ambiguous.

```bash
iwd resolve "groundwater data for Bangalore"
# → dataset_slug=groundwater-level, geo=Karnataka, sub_geo=Bengaluru Urban

iwd resolve "rainfall in Krishna basin tributary Bhima last year"
# → dataset_slug=rainfall-basin, geo=Krishna, sub_geo=Bhima, dates from "last year"

iwd resolve "soil moisture near Mysore" --as-collect-args
# → iwd collect soil-moisture --state "Karnataka" --district "Mysuru"
```

The fast path is always tried first (free, instant). AI is only called when the fast path can't resolve everything — keeps your token spend close to zero. Use `--no-ai` to force fast-path-only.

## Configuration

Copy `.env.example` to `.env` and adjust:

| Var | Purpose | Default |
|-----|---------|---------|
| `WRIS_API_KEY` | Forwarded as `X-API-Key` header (forward-looking — WRIS does not currently require auth) | _(unset)_ |
| `WRIS_USER_AGENT` | UA string identifying your project + contact | `india-water-data/<ver>` |
| `WRIS_REQUEST_DELAY` | Seconds between requests | `2` |
| `WRIS_TIMEOUT` | HTTP timeout in seconds | `60` |
| `WRIS_DATA_DIR` | Where collected JSON is written | `./data` |

## Datasets

Run `iwd list-datasets` to see the full live registry. Snapshot:

| Slug | Path | Default agencies |
|------|------|------------------|
| `groundwater-level` | `/Dataset/Ground Water Level` | CGWB |
| `rainfall` | `/Dataset/RainFall` | CWC, IMD |
| `temperature` | `/Dataset/Temperature` | CWC, IMD |
| `relative-humidity` | `/Dataset/Relative Humidity` | CWC, IMD |
| `wind-direction` | `/Dataset/Wind Direction` | CWC, IMD |
| `snowfall` | `/Dataset/SnowFall` | CWC, IMD |
| `atmospheric-pressure` | `/Dataset/Atmospheric Pressure` | CWC, IMD |
| `solar-radiation` | `/Dataset/Solar Radiation` | CWC, IMD |
| `evapotranspiration` | `/Dataset/Evapo Transpiration` | IMD-NHP |
| `soil-moisture` | `/Dataset/Soil Moisture` | IMD-NHP |
| `river-water-level` | `/Dataset/River Water Level` | CWC |
| `river-water-discharge` | `/Dataset/River Water Discharge` | CWC |
| `suspended-sediment` | `/Dataset/Suspended Sediment ` | CWC |
| `reservoir` | `/Dataset/Reservoir` | CWC |

The same 13 parameters (everything except `groundwater-level`) are also available on the **basin hierarchy** with slugs suffixed `-basin` — e.g. `rainfall-basin`, `reservoir-basin`. They take `--basin` and `--tributary` instead of `--state` and `--district`.

> The default agencies are best-effort starting points. WRIS data availability varies by station-set and time range — use `iwd test-endpoints` to confirm what currently has data, and override with `--agency <NAME>` (repeatable) when needed.

## Polite use

WRIS is a public-good government service. Please:

- Set a meaningful `WRIS_USER_AGENT` with your contact info.
- Don't crank `WRIS_REQUEST_DELAY` below 1s.
- Cache locally — re-run with the same params just resumes from disk.

## Contributing

PRs welcome. The most-needed contributions:

1. **Full state→district list** — current code has 6 major states; we need all 28 + 8 UTs.
2. **Basin→tributary list** for the basin hierarchy.
3. **Verified per-dataset agency names** — defaults are best-guesses.

## License

AGPL-3.0-or-later. If you run this as a hosted service, you must offer source to your users. See [LICENSE](LICENSE).
