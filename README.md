# Grocery AI

**Waste less food, save more money.** Snap a grocery receipt, and Grocery AI builds an "eat this first" list with USDA use-by dates, suggests recipes for what expires soonest, checks in with one tap, and shows how much money you threw away.

Applied AI Lab capstone · Georgetown McDonough · Kellen Cody, Paige Galiani, Matt Gargano, Nina Ibargüen Ponce, Marcelino Rivera

**Live prototype:** https://claude.ai/artifact/SybYcn9PaUZqjvHXxCjjnn (sign in to Claude and click **Allow** when asked)

---

## The problem

The EPA estimates consumer food waste costs **$728 per person a year, or $2,913 for a household of four** (about $56 a week). People forget what is in the fridge, date labels are confusing, and most food-tracking apps ask for so much typing that people quit within a week or two.

## How it works

| Step | What happens | Who does it |
|---|---|---|
| 1. Scan | Upload a photo of the receipt | Person |
| 2. Read | Turns the photo into items, prices, store and date, and matches each item to a USDA FoodKeeper food | **AI** (Claude Sonnet 5.5) |
| 3. Check | Review the list: fix names, prices and matches; untick non-food. Nothing is saved until confirmed | **Person** |
| 4. Dates | Use-by date = purchase date + the **shorter** end of the USDA FoodKeeper range for that storage place | Software (USDA data) |
| 5. Eat this first | Items sorted by days left, colored red (0–2), amber (3–5), green (6+) | Software |
| 6. Check-in | For items within 2 days: "Did you eat all the broccoli?" → Eaten / Tossed / Still have it | Person, one tap |
| 7. Recipes | 3 quick meals built around what expires first, within the diet profile | **AI** (Claude Haiku 5.5) |
| 8. Waste tracker | Tossed items add their receipt price to "money wasted, last 30 days" | Software |

**AI never guesses how long food lasts.** Every date comes from the USDA table or from the package. When FoodKeeper has no time for an item (e.g. milk, orange juice), the app asks for the package date.

**Safety checks in software:** recipes that use an item not in the fridge, or break the diet profile (e.g. meat for a vegetarian), are flagged before cooking.

## Testing (golden set)

`samples/` holds three made-up receipts with answer keys:

| Receipt | Difficulty |
|---|---|
| A · Harvest Lane | typical |
| B · Capitol Fresh | heavy abbreviations, non-food items, club-savings lines |
| C · Riverside | hard: tilted, blurry, faded, a voided item and a coupon |

Each AI read of a sample is scored automatically against its answer key (items found, correct USDA match, wrong items added, time) and saved under **Settings › Test log**.

`tests/test_flow.py` runs the whole flow in a headless browser with a stubbed AI (scan → review → fridge → skip ahead → check-in → recipes → waste) and saves screenshots to `tests/screens/`.

## Data

- **USDA FSIS FoodKeeper** (public domain): storage times for 613 foods in the fridge, pantry and freezer → `data/foodkeeper_compact.json` as `[name, category, fridge[min,max], pantry[min,max], freezer[min,max]]` in days. Loaded from a public copy of the FSIS JSON (2018 version); the current data.gov release (Jan 2025) should be spot-checked.
- **Synthetic receipts** in `samples/`: fictional stores, names and card numbers, each marked "SAMPLE RECEIPT – TESTING ONLY". No real personal, client or employer data is used.

## Privacy

Receipt photos are sent to Claude only to be read and are never stored. The prompt tells the model to ignore card numbers, member IDs and names. Items, diet settings and check-ins stay in the browser (local storage), with no accounts. Recipe requests send only item names and diet tags. Settings › Delete all my data clears everything.

## Repo layout

```
app/grocery-ai.html       the built, self-contained app (published as a Claude artifact)
src/app_template.html     app source (HTML/CSS/JS)
src/build.py              embeds the FoodKeeper table and sample receipts → app/grocery-ai.html
src/make_receipts.py      generates the synthetic receipts and answer keys
data/                     USDA FoodKeeper table
samples/                  test receipts (PNG + JPG) and answer_keys.json
tests/test_flow.py        end-to-end test with a stubbed AI
```

Rebuild: `python src/build.py` · regenerate receipts: `python src/make_receipts.py samples` · test: `pip install playwright && python tests/test_flow.py`

## Changes since the proposal

- **Hosting:** runs as a Claude artifact instead of Vercel, so there is no API key to manage. The AI calls run through the viewer's own Claude account. Opened outside Claude, the AI steps are disabled but the flow can be shown with **Fill from answer key**.
- **Testing built in:** automatic scoring against answer keys.

## Limitations (V1)

No store price comparison, barcode scanning, nutrition tracking, household sync or native app. Dates are guidance, not a food-safety guarantee, and recipes are not guaranteed allergen-free: the user checks ingredients.
