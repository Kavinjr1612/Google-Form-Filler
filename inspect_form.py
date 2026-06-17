"""
Google Form Field Inspector
───────────────────────────
Run this FIRST on any new form to see what fields it has,
then update your data.csv accordingly.

Usage:
    python inspect_form.py
"""

import asyncio
import sys
from playwright.async_api import async_playwright


async def inspect(form_url: str):
    print(f"\n🔍 Inspecting form: {form_url}\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page    = await context.new_page()

        await page.goto(form_url, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(2000)

        results = []

        # ── Text / Paragraph ─────────────────────────────────────────────
        text_inputs = await page.query_selector_all(
            'input[type="text"]:not([aria-hidden="true"]), '
            'textarea:not([aria-hidden="true"])'
        )
        for i, inp in enumerate(text_inputs):
            label = await page.evaluate("""el => {
                const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                if (c) {
                    const h = c.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                    return h ? h.innerText.trim() : '(unlabeled)';
                }
                return '(unlabeled)';
            }""", inp)
            tag = await inp.evaluate("el => el.tagName.toLowerCase()")
            kind = "paragraph" if tag == "textarea" else "short answer"
            results.append(("plain", f"Column {i+1}", label, kind))

        # ── Radio groups ─────────────────────────────────────────────────
        radio_groups = await page.query_selector_all('[role="radiogroup"]')
        for i, group in enumerate(radio_groups):
            options = await group.query_selector_all('[role="radio"]')
            opts = []
            for o in options:
                t = (await o.inner_text()).strip()
                a = await o.get_attribute("aria-label")
                d = await o.get_attribute("data-value")
                opts.append(t or a or d or "?")

            label = await page.evaluate("""el => {
                const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                if (c) {
                    const h = c.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                    return h ? h.innerText.trim() : '(unlabeled)';
                }
                return '(unlabeled)';
            }""", group)

            # Check if it's a linear scale (numeric options)
            is_linear = all(o.isdigit() for o in opts if o != "?") and len(opts) >= 2
            if is_linear:
                # Try to find boundary labels
                scale_labels = await page.evaluate("""el => {
                    const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                    if (!c) return "";
                    // Google Forms linear scales have text labels at the start and end
                    const textNodes = Array.from(c.querySelectorAll('div[dir="auto"]'))
                        .filter(node => node.innerText.trim().length > 0 && !node.querySelector('*'));
                    if (textNodes.length >= 2) {
                        return textNodes[0].innerText + " ... " + textNodes[textNodes.length-1].innerText;
                    }
                    return "";
                }""", group)
                kind_str = f"Linear Scale ({opts[0]}-{opts[-1]})"
                detail = f"Options: {', '.join(opts)} | Labels: {scale_labels}" if scale_labels else f"Options: {', '.join(opts)}"
            else:
                kind_str = "radio"
                detail = f"Options: {' | '.join(opts)}"

            results.append(("radio", f"radio_{i+1}", label, detail))

        # ── Checkboxes ────────────────────────────────────────────────────
        checkbox_groups = await page.query_selector_all('[role="group"]')
        for i, group in enumerate(checkbox_groups):
            options = await group.query_selector_all('[role="checkbox"]')
            opts = [((await o.inner_text()).strip()) for o in options]
            if not opts:
                continue
            label = await page.evaluate("""el => {
                const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                if (c) {
                    const h = c.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                    return h ? h.innerText.trim() : '(unlabeled)';
                }
                return '(unlabeled)';
            }""", group)
            results.append(("checkbox", f"checkbox_{i+1}", label, f"Options (use | to pick multiple): {' | '.join(opts)}"))

        # ── Dropdowns ─────────────────────────────────────────────────────
        dropdowns = await page.query_selector_all('[role="listbox"]')
        for i, dd in enumerate(dropdowns):
            label = await page.evaluate("""el => {
                const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                if (c) {
                    const h = c.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                    return h ? h.innerText.trim() : '(unlabeled)';
                }
                return '(unlabeled)';
            }""", dd)
            await dd.click()
            await page.wait_for_timeout(400)
            options = await page.query_selector_all('[role="option"]')
            opts = [((await o.inner_text()).strip()) for o in options if (await o.inner_text()).strip()]
            await page.keyboard.press("Escape")
            results.append(("dropdown", f"dropdown_{i+1}", label, f"Options: {' | '.join(opts)}"))

        # ── Date inputs ───────────────────────────────────────────────────
        date_inputs = await page.query_selector_all('input[type="date"]')
        for i, inp in enumerate(date_inputs):
            label = await page.evaluate("""el => {
                const c = el.closest('[data-params], [jsmodel], .freebirdFormviewerViewItemsItemItem');
                if (c) {
                    const h = c.querySelector('[role="heading"], .freebirdFormviewerViewItemsItemItemTitle');
                    return h ? h.innerText.trim() : '(unlabeled)';
                }
                return '(unlabeled)';
            }""", inp)
            results.append(("date", f"date_{i+1}", label, "Format: YYYY-MM-DD"))

        await browser.close()

    # ── Print results ─────────────────────────────────────────────────────
    print("┌" + "─" * 70 + "┐")
    print(f"│  {'FIELD TYPE':<14} {'CSV COLUMN NAME':<20} {'FORM QUESTION':<30} │")
    print("├" + "─" * 70 + "┤")
    for kind, col, question, detail in results:
        icon = {"plain": "✏️ ", "radio": "🔘", "checkbox": "☑️ ", "dropdown": "📂", "date": "📅"}.get(kind, "❓")
        print(f"│  {icon} {kind:<12} {col:<20} {question[:28]:<30} │")
        print(f"│  {'':>16} {detail[:52]:<52} │")
        print("├" + "─" * 70 + "┤")
    print("└" + "─" * 70 + "┘")

    print("\n📝 Suggested CSV headers:")
    headers = [col for _, col, _, _ in results]
    print("   " + ", ".join(headers))
    print("\n   Copy the above as the first row of your data.csv\n")


def main():
    url = input("\n🔗 Enter the Google Form URL to inspect:\n   > ").strip()
    if not url.startswith("http"):
        print("❌ Invalid URL.")
        sys.exit(1)
    asyncio.run(inspect(url))


if __name__ == "__main__":
    main()
