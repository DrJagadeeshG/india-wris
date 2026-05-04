# india-wris

Python client and CLI for the [India Water Resources Information System (WRIS)](https://indiawris.gov.in/) API.

Covers **all 27 official WRIS dataset endpoints** across both the administrative (state/district) and basin (basin/tributary) hierarchies — groundwater, rainfall, reservoir storage, river discharge, soil moisture, evapotranspiration, snowfall, and more.

> Status: **alpha (v0.1.0)** — admin-hierarchy collection works end-to-end; basin-hierarchy collection is wired but needs a community-contributed basin/tributary list to drive it.

## Features

- All 27 WRIS datasets, registered and discoverable: `wris list-datasets`
- Single CLI surface: `wris collect <dataset> --state <s> --district <d> --from <yyyy-mm-dd> --to <yyyy-mm-dd>`
- Resumable bulk collection — interrupt with Ctrl-C, run again to continue
- Per-request rate limiting and retries with exponential backoff
- Bring-your-own-key: optional `WRIS_API_KEY` header for the day WRIS adds auth
- AGPL-3.0 licensed

## Install

```bash
pip install india-wris
```

Or from source:

```bash
git clone https://github.com/DrJagadeeshG/india-wris.git
cd india-wris
pip install -e .
```

## Quickstart

```bash
# 1. List every dataset the WRIS API exposes
wris list-datasets

# 2. Collect groundwater levels for one district
wris collect groundwater-level \
  --state Karnataka --district "Bengaluru Urban" \
  --from 2020-01-01 --to 2025-12-31

# 3. Collect rainfall for a whole state, all districts, default agency (IMD)
wris collect rainfall --state Maharashtra --all-districts \
  --from 2024-01-01 --to 2024-12-31

# 4. Show progress / resume
wris status
```

## Configuration

Copy `.env.example` to `.env` and adjust:

| Var | Purpose | Default |
|-----|---------|---------|
| `WRIS_API_KEY` | Forwarded as `X-API-Key` header (forward-looking — WRIS does not currently require auth) | _(unset)_ |
| `WRIS_USER_AGENT` | UA string identifying your project + contact | `india-wris/<ver>` |
| `WRIS_REQUEST_DELAY` | Seconds between requests | `2` |
| `WRIS_TIMEOUT` | HTTP timeout in seconds | `60` |
| `WRIS_DATA_DIR` | Where collected JSON is written | `./data` |

## Datasets

| Slug | Path | Hierarchy | Default agency |
|------|------|-----------|----------------|
| `groundwater-level` | `/Dataset/Ground Water Level` | admin | CGWB |
| `rainfall` | `/Dataset/RainFall` | admin | IMD |
| `temperature` | `/Dataset/Temperature` | admin | IMD |
| `relative-humidity` | `/Dataset/Relative Humidity` | admin | IMD |
| `wind-direction` | `/Dataset/Wind Direction` | admin | IMD |
| `snowfall` | `/Dataset/SnowFall` | admin | IMD |
| `atmospheric-pressure` | `/Dataset/Atmospheric Pressure` | admin | IMD |
| `solar-radiation` | `/Dataset/Solar Radiation` | admin | IMD |
| `evapotranspiration` | `/Dataset/Evapo Transpiration` | admin | IMD-NHP |
| `soil-moisture` | `/Dataset/Soil Moisture` | admin | IMD-NHP |
| `river-water-level` | `/Dataset/River Water Level` | admin | CWC |
| `river-water-discharge` | `/Dataset/River Water Discharge` | admin | CWC |
| `suspended-sediment` | `/Dataset/Suspended Sediment` | admin | CWC |
| `reservoir` | `/Dataset/Reservoir` | admin | CWC |

The same 13 parameters (everything except `groundwater-level`) are also available on the basin hierarchy with slugs suffixed `-basin` — e.g. `rainfall-basin`, `reservoir-basin`. They take `--basin` and `--tributary` instead of `--state` and `--district`.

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
