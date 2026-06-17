# 🤖 Google Form Auto-Filler

A generic Google Form automation tool using Python + Playwright.
Works with **any** Google Form URL. Supports fresh incognito sessions per submission.

---

## 📁 Project Structure

```
google-form-filler/
├── form_filler.py      ← Main script (run this to submit)
├── inspect_form.py     ← Inspect any form's fields first
├── data.csv            ← Your form data (edit this)
├── requirements.txt    ← Python dependencies
└── README.md
```

---

## ⚙️ Setup (one time)

**1. Install Python 3.10+**
Download from https://python.org if not installed.

**2. Install dependencies**
```bash
pip install -r requirements.txt
playwright install chromium
```

---

## 🚀 Usage

### Step 1 — Inspect the form (recommended for new forms)
```bash
python inspect_form.py
```
- Enter the Google Form URL
- It opens the form and prints all fields with their types
- Shows you exactly what CSV column names to use

### Step 2 — Edit `data.csv`
Use the column names from the inspector output.

**Column naming rules:**

| Field Type       | Column prefix  | Example column name   | Example value         |
|------------------|----------------|-----------------------|-----------------------|
| Short answer     | *(none)*       | `name`, `email`       | `Alice`               |
| Paragraph        | *(none)*       | `message`             | `Hello there`         |
| Multiple choice  | `radio_`       | `radio_gender`        | `Female`              |
| Checkboxes       | `checkbox_`    | `checkbox_interests`  | `Reading\|Travel`     |
| Dropdown         | `dropdown_`    | `dropdown_country`    | `India`               |
| Date             | `date_`        | `date_dob`            | `2000-05-14`          |

> For checkboxes, separate multiple selections with `|` (pipe character).
> For dates, use `YYYY-MM-DD` format.

### Step 3 — Run the filler
```bash
python form_filler.py
```

You will be asked:
1. **Form URL** — paste any Google Form link
2. **How many responses** — e.g. `10`
3. **Data mode:**
   - `1` Unique — each submission uses the next CSV row
   - `2` Repeat — row 1 repeated for all submissions
   - `3` Random — random row picked each time
4. **CSV filename** — press Enter to use `data.csv`

---

## 🕵️ Incognito Mode

Each submission runs in a **fresh browser context** (no cookies, no session history),
simulating a new visitor for every form response.

---

## ⚙️ Advanced Settings

Edit the top of `form_filler.py`:

```python
DELAY_BETWEEN_SUBMISSIONS = 2   # seconds between submissions
HEADLESS = False                 # True = invisible browser, False = visible
```

---

## ❓ Troubleshooting

| Problem | Fix |
|---|---|
| Fields not filled | Run `inspect_form.py` and check CSV column names match |
| Submit button not found | Set `HEADLESS = False` and watch what happens |
| Checkbox not selected | Check that option text exactly matches (case-insensitive) |
| CSV rows cycling | Normal if num_responses > number of CSV rows |
