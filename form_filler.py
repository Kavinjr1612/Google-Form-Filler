"""
╔══════════════════════════════════════════════════════╗
║         Google Form Auto-Filler (Generic)            ║
║  Works with ANY Google Form URL                      ║
║  - Fresh incognito session per submission            ║
║  - Supports unique CSV rows OR repeated data         ║
╚══════════════════════════════════════════════════════╝
"""

import csv
import sys
import random
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright


# ─── CONFIG ────────────────────────────────────────────────────────────────────
DELAY_BETWEEN_SUBMISSIONS = 2   # seconds to wait between submissions
HEADLESS = False                 # False = you can see the browser, True = invisible
# ───────────────────────────────────────────────────────────────────────────────


def prompt_user() -> dict:
    """Interactively ask the user for all required info."""
    print("\n" + "═" * 55)
    print("   🤖  Google Form Auto-Filler")
    print("═" * 55)

    # 1. Form URL
    form_url = input("\n🔗 Enter the Google Form URL:\n   > ").strip()
    if not form_url.startswith("http"):
        print("❌ Invalid URL. Please include https://")
        sys.exit(1)

    # 2. Number of responses
    while True:
        try:
            num_responses = int(input("\n🔢 How many responses to submit?\n   > ").strip())
            if num_responses < 1:
                raise ValueError
            break
        except ValueError:
            print("   ⚠️  Please enter a valid number (e.g. 5)")

    # 3. Data mode
    print("\n📊 How should data be used?")
    print("   [1] Unique  — each submission uses a different row from CSV")
    print("   [2] Repeat  — same row repeated for all submissions")
    print("   [3] Random  — random row picked from CSV each time")
    while True:
        mode = input("   > ").strip()
        if mode in ("1", "2", "3"):
            break
        print("   ⚠️  Enter 1, 2, or 3")

    mode_map = {"1": "unique", "2": "repeat", "3": "random"}
    data_mode = mode_map[mode]

    # 4. CSV file
    csv_file = input(f"\n📁 CSV filename (default: data.csv):\n   > ").strip()
    if not csv_file:
        csv_file = "data.csv"

    return {
        "form_url": form_url,
        "num_responses": num_responses,
        "data_mode": data_mode,
        "csv_file": csv_file,
    }


def load_csv(csv_file: str) -> list[dict]:
    """Load rows from CSV file."""
    path = Path(csv_file)
    if not path.exists():
        print(f"\n❌ File '{csv_file}' not found.")
        print("   Create it next to this script. See 'data.csv' for a sample.")
        sys.exit(1)

    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("❌ CSV file is empty.")
        sys.exit(1)

    print(f"\n✅ Loaded {len(rows)} row(s) from '{csv_file}'")
    return rows


def pick_row(rows: list[dict], index: int, mode: str) -> dict:
    """Pick the appropriate CSV row based on mode."""
    if mode == "unique":
        # Cycle through rows if num_responses > number of rows
        return rows[index % len(rows)]
    elif mode == "repeat":
        return rows[0]
    elif mode == "random":
        return random.choice(rows)


async def fill_and_submit(page, form_url: str, row: dict, submission_num: int):
    """Open form in this page and fill all fields from the given row."""

    print(f"\n{'─' * 50}")
    print(f"  📬 Submission #{submission_num}")
    print(f"  Data: {dict(list(row.items())[:3])}{'...' if len(row) > 3 else ''}")
    print(f"{'─' * 50}")

    await page.goto(form_url, wait_until="networkidle", timeout=30000)
    await page.wait_for_timeout(1500)

    # Collect CSV values (in column order, skipping special-prefix keys)
    plain_values = [v for k, v in row.items() if not any(
        k.startswith(p) for p in ("radio_", "checkbox_", "dropdown_", "date_")
    )]
    radio_values   = {k: v for k, v in row.items() if k.startswith("radio_")}
    checkbox_values= {k: v for k, v in row.items() if k.startswith("checkbox_")}
    dropdown_values= {k: v for k, v in row.items() if k.startswith("dropdown_")}
    date_values    = {k: v for k, v in row.items() if k.startswith("date_")}

    # ── 1. Short answer & Paragraph (text / textarea) ─────────────────────
    text_inputs = await page.query_selector_all(
        'input[type="text"]:not([aria-hidden="true"]), '
        'textarea:not([aria-hidden="true"])'
    )
    text_index = 0
    for inp in text_inputs:
        if text_index >= len(plain_values):
            break
        val = plain_values[text_index]
        await inp.click()
        await inp.fill("")
        await inp.type(val, delay=30)
        label = await _get_field_label(inp, page)
        print(f"  ✏️  [{label}] → '{val}'")
        text_index += 1

    # ── 2. Radio buttons (multiple choice) ────────────────────────────────
    radio_groups = await page.query_selector_all('[role="radiogroup"]')
    radio_keys = list(radio_values.values())

    def normalize(text):
        if not text: return ""
        # Replace en-dash, em-dash with standard hyphen, strip, and lowercase
        return text.replace("–", "-").replace("—", "-").strip().lower()

    for i, group in enumerate(radio_groups):
        if i >= len(radio_keys):
            break
        target = radio_keys[i].strip()
        norm_target = normalize(target)

        options = await group.query_selector_all('[role="radio"]')
        matched = False
        for opt in options:
            # Check multiple attributes for the label
            label_text = (await opt.inner_text()).strip()
            aria_label = await opt.get_attribute("aria-label") or ""
            data_value = await opt.get_attribute("data-value") or ""

            # Try to find a match in any of these
            possible_labels = [label_text, aria_label, data_value]
            for pl in possible_labels:
                if pl and normalize(pl) == norm_target:
                    await opt.click()
                    print(f"  🔘 Radio → '{pl or target}' (matched via {'aria-label' if pl == aria_label else 'inner_text' if pl == label_text else 'data-value'})")
                    matched = True
                    break
            if matched: break

        if not matched:
            print(f"  ⚠️  Radio option '{target}' not found — skipping")
            # Log what was available to help debugging
            available = []
            for opt in options:
                t = (await opt.inner_text()).strip()
                a = await opt.get_attribute("aria-label")
                available.append(t or a or "?")
            if available:
                print(f"      Available: {', '.join(available[:5])}{'...' if len(available)>5 else ''}")

    # ── 3. Checkboxes ──────────────────────────────────────────────────────
    checkbox_groups = await page.query_selector_all('[role="group"]')
    checkbox_keys = list(checkbox_values.values())
    for i, group in enumerate(checkbox_groups):
        if i >= len(checkbox_keys):
            break
        targets = [normalize(t) for t in checkbox_keys[i].split("|")]
        options = await group.query_selector_all('[role="checkbox"]')
        for opt in options:
            label = (await opt.inner_text()).strip()
            aria_label = await opt.get_attribute("aria-label") or ""
            
            matched = False
            for pl in [label, aria_label]:
                if pl and normalize(pl) in targets:
                    await opt.click()
                    print(f"  ☑️  Checkbox → '{pl or targets}'")
                    matched = True
                    break

    # ── 4. Dropdowns ───────────────────────────────────────────────────────
    dropdown_keys = list(dropdown_values.values())
    dropdowns = await page.query_selector_all('[role="listbox"]')
    for i, dd in enumerate(dropdowns):
        if i >= len(dropdown_keys):
            break
        target = dropdown_keys[i].strip()
        norm_target = normalize(target)
        await dd.click()
        await page.wait_for_timeout(500)
        options = await page.query_selector_all('[role="option"]')
        matched = False
        for opt in options:
            label = (await opt.inner_text()).strip()
            if label and normalize(label) == norm_target:
                await opt.click()
                print(f"  📂 Dropdown → '{label}'")
                matched = True
                break
        if not matched:
            print(f"  ⚠️  Dropdown option '{target}' not found — skipping")

    # ── 5. Date fields ─────────────────────────────────────────────────────
    date_inputs = await page.query_selector_all('input[type="date"]')
    date_keys = list(date_values.values())
    for i, inp in enumerate(date_inputs):
        if i >= len(date_keys):
            break
        await inp.fill(date_keys[i])
        print(f"  📅 Date → '{date_keys[i]}'")

    # ── 6. Submit ──────────────────────────────────────────────────────────
    submitted = False

    # Try common Google Form submit button selectors
    for selector in [
        'div[role="button"][aria-label="Submit"]',
        'div[role="button"][aria-label="Send"]',
        '[jsname="M2UYVd"]',
        'div[role="button"][jscontroller]',
        'span:has-text("Submit")',
        'div:has-text("Submit")',
    ]:
        try:
            btn = await page.query_selector(selector)
            if btn:
                text = (await btn.inner_text()).strip().lower()
                if "submit" in text or selector == '[jsname="M2UYVd"]':
                    await btn.click()
                    submitted = True
                    break
        except Exception:
            continue

    # Fallback: click any button-role element containing "Submit"
    if not submitted:
        buttons = await page.query_selector_all('[role="button"]')
        for btn in buttons:
            try:
                text = (await btn.inner_text()).strip().lower()
                if "submit" in text:
                    await btn.click()
                    submitted = True
                    break
            except Exception:
                continue

    if submitted:
        await page.wait_for_timeout(2000)
        # Confirm submission by checking for the thank-you page
        content = await page.content()
        success_indicators = [
            "response has been recorded",
            "your response",
            "submitted",
            "thank you",
            "another response"
        ]
        if any(ind in content.lower() for ind in success_indicators):
            print(f"  ✅ Submission #{submission_num} confirmed!")
        else:
            print(f"  ✅ Submitted (could not verify confirmation page via text)")
    else:
        print(f"  ❌ Could not find Submit button — check the browser window")


async def _get_field_label(element, page) -> str:
    """Try to get the question label for a field (best-effort)."""
    try:
        label = await page.evaluate("""el => {
            const container = el.closest('[data-params], [jsmodel]');
            if (container) {
                const heading = container.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                if (heading) return heading.innerText.trim();
            }
            return '?';
        }""", element)
        return label or "?"
    except Exception:
        return "?"


async def run(config: dict, rows: list[dict]):
    """Main runner — launches fresh incognito context per submission."""
    form_url     = config["form_url"]
    num_responses= config["num_responses"]
    data_mode    = config["data_mode"]

    print(f"\n🚀 Starting {num_responses} submission(s) | Mode: {data_mode} | Incognito: ON")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)

        success = 0
        fail    = 0

        for i in range(num_responses):
            row = pick_row(rows, i, data_mode)
            # Fresh incognito context = no cookies, no session carryover
            context = await browser.new_context(
                # Mimic a real browser
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                java_script_enabled=True,
                accept_downloads=False,
            )
            page = await context.new_page()

            try:
                await fill_and_submit(page, form_url, row, i + 1)
                success += 1
            except Exception as e:
                print(f"  ❌ Error on submission #{i+1}: {e}")
                fail += 1
            finally:
                await page.wait_for_timeout(DELAY_BETWEEN_SUBMISSIONS * 1000)
                await context.close()

        await browser.close()

    print("\n" + "═" * 55)
    print(f"  🏁 Done!  ✅ {success} succeeded   ❌ {fail} failed")
    print("═" * 55 + "\n")


def main():
    config = prompt_user()
    rows   = load_csv(config["csv_file"])

    if config["data_mode"] == "unique" and config["num_responses"] > len(rows):
        print(f"\n⚠️  You want {config['num_responses']} unique submissions "
              f"but only have {len(rows)} CSV rows.")
        print(f"   Rows will cycle (row 1 reused after row {len(rows)}).")

    asyncio.run(run(config, rows))


if __name__ == "__main__":
    main()
