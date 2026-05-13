# DutchHousingScraper 🏠

A powerful, automated web scraper built with Python and Playwright to find housing, studios, and student rooms across multiple real estate platforms in the Netherlands. 

Tired of checking multiple websites every day? `DutchHousingScraper` aggregates listings from **Pararius**, **Huurwoningen**, **Kamernet**, and **Funda** into a single, unified view in your terminal, and lets you seamlessly export them to a CSV file!

## Features 🚀

- **Multi-Source Aggregation**: Search across Pararius, Huurwoningen.nl, Kamernet, and Funda simultaneously.
- **Smart Filtering**: Filter by City, Minimum/Maximum Price, Property Type (apartments, studios, rooms), and Availability Month.
- **Shared Browser Session**: Optimized performance by scraping all sources through a single headless Playwright browser.
- **CSV Export**: Automatically save your findings to a spreadsheet for easy tracking.
- **CAPTCHA Bypass Ready**: Runs visibly (`headless=False`) with Playwright Stealth, giving you the chance to manually solve aggressive Cloudflare/PerimeterX CAPTCHAs on sites like Funda and Pararius.

## Prerequisites 📦

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager (Recommended)
- Chrome / Chromium installed for Playwright

## Installation 🛠️

If you use `uv`, you can easily run the script directly inside an isolated environment without needing to install anything manually!

Alternatively, you can manually install the dependencies:
```bash
pip install -r requirements.txt # Or using poetry/uv sync
```
*(Ensure `playwright`, `playwright-stealth`, and `beautifulsoup4` are installed, and run `playwright install chromium`)*

## Usage 💻

Run the scraper using `uv run` to ensure all dependencies in `pyproject.toml` are correctly injected. 

### Basic Usage

Search for apartments in Den Haag between €400 and €700 on all platforms:
```bash
uv run python find_housing.py --type apartments --min 400 --max 700 --city den-haag --source all
```

### Full Options & Arguments

You can heavily customize your search using the following command-line flags:

| Argument   | Type   | Default       | Description |
| :---       | :---   | :---          | :---        |
| `--city`   | string | `den-haag`    | Target city to search in (e.g. `amsterdam`, `rotterdam`). Use hyphens for multi-word cities. |
| `--min`    | int    | `400`         | Minimum monthly rent price in Euros. |
| `--max`    | int    | `700`         | Maximum monthly rent price in Euros. |
| `--type`   | string | `apartments`  | Type of housing. Choices: `apartments`, `studios`, `rooms`. |
| `--month`  | string | `august`      | Availability month to filter by (e.g. `September`, `August`, or `all` to disable). |
| `--source` | string | `all`         | Target platform. Choices: `pararius`, `huurwoningen`, `kamernet`, `funda`, `all`. |
| `--csv`    | string | `None`        | If provided, saves the output results to the specified CSV filename (e.g., `results.csv`). |

### Examples

**Search for studios in Amsterdam under €1000 and save to CSV:**
```bash
uv run python find_housing.py --city amsterdam --type studios --max 1000 --month all --csv amsterdam_studios.csv
```

**Search exclusively on Kamernet for student rooms available in September:**
```bash
uv run python find_housing.py --type rooms --max 600 --month september --source kamernet
```

## Important Note on Anti-Scraping 🛡️

Dutch real estate platforms (especially Funda and Pararius) employ extremely strict bot protections (like Cloudflare and PerimeterX). 

To ensure the scraper works:
1. The script automatically launches an actual Chrome window using `playwright-stealth`.
2. **If you encounter a CAPTCHA** or a "Checking your browser..." page, **you must manually click and solve the puzzle in the opened browser window**. 
3. The script waits up to 45 seconds for you to solve it before continuing to parse the data. Once solved, it will extract the listings perfectly!
