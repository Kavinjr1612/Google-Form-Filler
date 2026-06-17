"""
Data Generator for Student Stress Level Survey
Generates N unique random rows and saves to data.csv
"""

import csv
import random

OUTPUT_FILE = "data.csv"

# ── All options exactly as they appear in the form ────────────────────────────

YEAR_OF_STUDY = ["1st Year", "2nd Year", "3rd Year", "Final Year"]

CGPA_RANGE = ["Below 6.0", "6.0 – 7.0", "7.0 – 8.0", "Above 8.0"]

STUDY_HOURS = ["Less than 2 hours", "2–4 hours", "4–6 hours", "More than 6 hours"]

PLACEMENT_PREP = ["Yes", "No"]

SCALE_OPTIONS = ["1", "2", "3", "4", "5"]   # Academic Workload, Assignment Pressure,
                                              # Exam Stress, Project Deadline Pressure,
                                              # Physical Activity, Financial Pressure,
                                              # Social Support, Feeling Overwhelmed,
                                              # Difficulty Concentrating

SLEEP_HOURS = ["Less than 5", "5–6", "6–7", "More than 7"]

SCREEN_TIME = ["Less than 2 hours", "2–4 hours", "4–6 hours", "More than 6 hours"]

STRESS_LEVEL = ["Low", "Moderate", "High", "Very High"]

STRESS_AFFECTS = ["Yes", "No"]

# ── Column names matching the form ───────────────────────────────────────────

HEADERS = [
    "radio_1",   # Year of Study
    "radio_2",   # Current CGPA Range
    "radio_3",   # Average Daily Study Hours
    "radio_4",   # Are You Preparing for Placements / Higher Studies?
    "radio_5",   # Academic Workload
    "radio_6",   # Assignment Pressure
    "radio_7",   # Exam Stress
    "radio_8",   # Project Deadline Pressure
    "radio_9",   # Average Sleep Hours
    "radio_10",  # Screen Time Per Day
    "radio_11",  # Physical Activity Level
    "radio_12",  # Financial Pressure
    "radio_13",  # Social Support from Friends/Family
    "radio_14",  # Feeling Overwhelmed Recently
    "radio_15",  # Difficulty Concentrating
    "radio_16",  # Overall Stress Level (Past 2 Weeks)
    "radio_17",  # Does Stress Affect Your Academic Performance?
]


def generate_row() -> dict:
    """Generate one random realistic response."""
    return {
        "radio_1":  random.choice(YEAR_OF_STUDY),
        "radio_2":  random.choice(CGPA_RANGE),
        "radio_3":  random.choice(STUDY_HOURS),
        "radio_4":  random.choice(PLACEMENT_PREP),
        "radio_5":  random.choice(SCALE_OPTIONS),
        "radio_6":  random.choice(SCALE_OPTIONS),
        "radio_7":  random.choice(SCALE_OPTIONS),
        "radio_8":  random.choice(SCALE_OPTIONS),
        "radio_9":  random.choice(SLEEP_HOURS),
        "radio_10": random.choice(SCREEN_TIME),
        "radio_11": random.choice(SCALE_OPTIONS),
        "radio_12": random.choice(SCALE_OPTIONS),
        "radio_13": random.choice(SCALE_OPTIONS),
        "radio_14": random.choice(SCALE_OPTIONS),
        "radio_15": random.choice(SCALE_OPTIONS),
        "radio_16": random.choice(STRESS_LEVEL),
        "radio_17": random.choice(STRESS_AFFECTS),
    }


def main():
    print("\n" + "═" * 45)
    print("   📊  Student Stress Survey Data Generator")
    print("═" * 45)

    while True:
        try:
            n = int(input("\n🔢 How many rows to generate?\n   > ").strip())
            if n < 1:
                raise ValueError
            break
        except ValueError:
            print("   ⚠️  Please enter a valid number (e.g. 100)")

    rows = [generate_row() for _ in range(n)]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✅ Generated {n} rows → saved to '{OUTPUT_FILE}'")
    print(f"\n📋 Preview of first 3 rows:")
    print(f"   {'Column':<12} {'Value'}")
    print(f"   {'──────':<12} {'─────'}")
    for key, val in list(rows[0].items())[:5]:
        print(f"   {key:<12} {val}")
    print(f"   ... and {len(HEADERS)-5} more columns")
    print(f"\n🚀 Now run: python form_filler.py\n")


if __name__ == "__main__":
    main()
