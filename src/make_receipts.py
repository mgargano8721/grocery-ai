"""Generate synthetic grocery receipts (PNG + answer key JSON) for the Grocery AI prototype.
All stores, addresses, names and card numbers are fictional."""
import json, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "samples"); OUT.mkdir(parents=True, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
W_CH = 34  # characters per line

def money(x): return f"{x:,.2f}"

def line(left, right=""):
    gap = W_CH - len(left) - len(right)
    return left + " " * max(1, gap) + right

def render(lines, scale=1.0):
    f = ImageFont.truetype(FONT, 22); fb = ImageFont.truetype(FONT_B, 26)
    lh = 30; pad = 36
    w = 13.3 * W_CH + pad * 2
    h = pad * 2 + lh * len(lines)
    img = Image.new("L", (int(w), int(h)), 252)
    d = ImageDraw.Draw(img)
    y = pad
    for kind, text in lines:
        if kind == "center":
            tw = d.textlength(text, font=f); d.text(((w - tw) / 2, y), text, font=f, fill=25)
        elif kind == "title":
            tw = d.textlength(text, font=fb); d.text(((w - tw) / 2, y - 2), text, font=fb, fill=10)
        elif kind == "rule":
            d.text((pad, y), "-" * W_CH, font=f, fill=60)
        else:
            d.text((pad, y), text, font=f, fill=25)
        y += lh
    return img

def photo(img, angle, blur, contrast, seed, crease=False, fade=False):
    rnd = random.Random(seed)
    img = img.convert("RGB")
    # paper tint + noise
    px = img.load(); w, h = img.size
    for _ in range(w * h // 18):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r, g, b = px[x, y]; n = rnd.randint(-18, 10)
        px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n - 3)))
    if fade:  # thermal fading towards the bottom
        ov = Image.new("RGB", img.size, (246, 243, 236)); mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        for yy in range(h):
            md.line([(0, yy), (w, yy)], fill=int(150 * max(0, (yy - h * 0.55) / (h * 0.45))))
        img = Image.composite(ov, img, mask)
    if crease:
        d = ImageDraw.Draw(img); cy = int(h * 0.42)
        d.line([(0, cy), (w, cy + 6)], fill=(205, 203, 198), width=3)
    img = ImageEnhance.Contrast(img).enhance(contrast)
    if blur: img = img.filter(ImageFilter.GaussianBlur(blur))
    bg = Image.new("RGB", (w + 160, h + 160), (88, 84, 78))
    bg.paste(img, (80, 80))
    bg = bg.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=(88, 84, 78))
    return bg

def build(rec):
    L = [("title", rec["store"])] + [("center", s) for s in rec["header"]] + [("rule", "")]
    total = 0.0
    for it in rec["lines"]:
        if "weight" in it:
            L.append(("text", it["raw"]))
            L.append(("text", line(f"  {it['weight']} @ {money(it['unit'])}/lb", money(it["price"]))))
        elif "count" in it:
            L.append(("text", it["raw"]))
            L.append(("text", line(f"  {it['count']} @ {money(it['unit'])}", money(it["price"]))))
        else:
            L.append(("text", line(it["raw"], money(it["price"]) if it["price"] >= 0 else "-" + money(-it["price"]))))
        total += it["price"]
    sub = round(total, 2)
    tax = round(rec.get("taxable", 0) * 0.06, 2)
    L += [("rule", ""), ("text", line("SUBTOTAL", money(sub))), ("text", line("TAX", money(tax))),
          ("text", line("**** TOTAL", money(sub + tax)))]
    L += [("text", s) for s in rec["payment"](sub + tax)]
    L += [("rule", "")] + [("center", s) for s in rec["footer"]]
    return L, sub, tax

FK = lambda s: s  # FoodKeeper product name, exactly as in the dataset

RECEIPTS = [
 {"id": "A", "file": "receipt_A_harvest_lane.png", "difficulty": "typical",
  "store": "HARVEST LANE MARKET",
  "header": ["1200 Sample Ave NW", "Washington, DC 20001", "11/28/2026  5:42 PM  ST 214"],
  "lines": [
   {"raw": "ORG BABY SPINACH 5OZ", "price": 2.99, "name": "Organic baby spinach", "fk": FK("Bagged greens (leaf, spinach, lettuce, etc.)"), "alt": ["Lettuce (leaf, spinach)"]},
   {"raw": "GREEK YOGURT PLAIN 32OZ", "price": 5.49, "name": "Plain Greek yogurt", "fk": "Yogurt"},
   {"raw": "LG BRN EGGS 1DZ", "price": 4.29, "name": "Large brown eggs", "fk": "Eggs (in shell)"},
   {"raw": "STRAWBERRIES 1LB", "price": 3.99, "name": "Strawberries", "fk": "Strawberries"},
   {"raw": "BROCCOLI CROWNS", "price": 2.49, "name": "Broccoli crowns", "fk": "Broccoli and broccoli raab (rapini)"},
   {"raw": "CHKN THIGHS BNLS", "weight": "1.62 lb", "unit": 4.79, "price": 7.76, "name": "Boneless chicken thighs", "fk": "Chicken parts (legs or thighs)"},
   {"raw": "SHARP CHEDDAR BLK 8OZ", "price": 3.79, "name": "Sharp cheddar block", "fk": "Cheese (hard such as cheddar, swiss, block parmesan)"},
   {"raw": "WHOLE MILK 1/2 GAL", "price": 2.89, "name": "Whole milk", "fk": "Milk (plain or flavored)"},
   {"raw": "SOURDOUGH BOULE", "price": 4.49, "name": "Sourdough bread", "fk": "Commercial bread products (including pan breads, flat breads, rolls, and buns)", "alt": ["Bread (homemade)"]},
   {"raw": "HUMMUS RST GARLIC 10OZ", "price": 3.49, "name": "Roasted garlic hummus", "fk": "Hummus (commercial (pasteurized, with preservatives))"},
   {"raw": "BANANAS", "count": 4, "unit": 0.23, "price": 0.92, "name": "Bananas", "fk": "Bananas"},
   {"raw": "ZUCCHINI", "weight": "0.86 lb", "unit": 1.99, "price": 1.71, "name": "Zucchini", "fk": "Zucchini (fresh, whole)", "alt": ["Squash (summer and zucchini)"]},
  ],
  "payment": lambda t: [line("VISA ************4821", money(t)), "AUTH 094117   CHIP READ"],
  "footer": ["ITEMS SOLD 12", "THANK YOU FOR SHOPPING!", "SAMPLE RECEIPT - TESTING ONLY"],
  "fx": dict(angle=0.6, blur=0.3, contrast=1.0, seed=1)},
 {"id": "B", "file": "receipt_B_capitol_fresh.png", "difficulty": "abbreviations + non-food + savings lines",
  "store": "CAPITOL FRESH GROCER",
  "header": ["455 Example St SE", "Washington, DC 20003", "11/29/2026 10:17 AM  LN 04  #3381"],
  "lines": [
   {"raw": "ORG BRCLI CRWN", "price": 2.49, "name": "Organic broccoli crowns", "fk": "Broccoli and broccoli raab (rapini)"},
   {"raw": "ZUCC GRN", "weight": "1.12 lb", "unit": 1.99, "price": 2.23, "name": "Green zucchini", "fk": "Zucchini (fresh, whole)", "alt": ["Squash (summer and zucchini)"]},
   {"raw": "GRD BF 80/20 1LB", "price": 6.99, "name": "Ground beef 80/20", "fk": "Beef (ground)"},
   {"raw": "RSPBRY 6OZ", "price": 3.99, "name": "Raspberries", "fk": "Raspberries"},
   {"raw": "  CLUB SAVINGS", "price": -1.00, "skip": "discount"},
   {"raw": "SPR MX SALAD 5OZ", "price": 3.49, "name": "Spring mix salad", "fk": "Bagged greens (leaf, spinach, lettuce, etc.)"},
   {"raw": "TORT FLR 10CT", "price": 2.79, "name": "Flour tortillas", "fk": "Tortillas (flour)"},
   {"raw": "MOZZ SHRD 8OZ", "price": 3.29, "name": "Shredded mozzarella", "fk": "Cheese (shredded; cheddar, mozzarella, etc.)"},
   {"raw": "OJ NO PULP 52OZ", "price": 4.49, "name": "Orange juice, no pulp", "fk": "Orange juice (commercially packaged carton)"},
   {"raw": "BAGEL EVRYTHNG 6CT", "price": 3.99, "name": "Everything bagels", "fk": "Commercial bread products (including pan breads, flat breads, rolls, and buns)", "alt": ["Bagel (fresh baked)"]},
   {"raw": "ROTSSRE CHKN", "price": 7.99, "name": "Rotisserie chicken", "fk": "Rotisserie chicken"},
   {"raw": "  CLUB SAVINGS", "price": -2.00, "skip": "discount"},
   {"raw": "PPR TWL 6RL        T", "price": 8.99, "skip": "non-food"},
   {"raw": "DISH SOAP 19OZ     T", "price": 3.49, "skip": "non-food"},
   {"raw": "BTL DEP", "price": 0.10, "skip": "fee"},
  ],
  "taxable": 12.48,
  "payment": lambda t: ["CLUB CARD ********5530", "MEMBER: JORDAN SAMPLE", line("DEBIT ************7702", money(t)), "YOU SAVED 3.00 TODAY"],
  "footer": ["T = TAXABLE ITEM", "SAMPLE RECEIPT - TESTING ONLY"],
  "fx": dict(angle=-1.4, blur=0.5, contrast=0.95, seed=2)},
 {"id": "C", "file": "receipt_C_riverside_hard.png", "difficulty": "hard: tilted, blurry, faded, void + coupon",
  "store": "RIVERSIDE FOODS CO-OP",
  "header": ["88 Placeholder Rd", "Washington, DC 20010", "11/27/26 19:03 REG2 TR 5512"],
  "lines": [
   {"raw": "KALE LACINATO BN", "price": 2.49, "name": "Lacinato kale", "fk": "Kale"},
   {"raw": "CLNTRO BN", "price": 0.99, "name": "Cilantro", "fk": "Cilantro", "alt": ["Herbs"]},
   {"raw": "AVOC HASS LG", "count": 2, "unit": 1.29, "price": 2.58, "name": "Hass avocados", "fk": "Avocados"},
   {"raw": "TOFU XFIRM 14OZ", "price": 2.29, "name": "Extra-firm tofu", "fk": "Tofu"},
   {"raw": "HALF&HALF QT", "price": 3.79, "name": "Half and half", "fk": "Cream (half and half)"},
   {"raw": "SALMON ATL FLT", "weight": "0.84 lb", "unit": 12.99, "price": 10.91, "name": "Atlantic salmon fillet", "fk": "Fatty fish (bluefish, catfish, mackerel, mullet, salmon, tuna, etc.)"},
   {"raw": "STRWBRY 1LB", "price": 3.99, "skip": "voided"},
   {"raw": "VOID STRWBRY 1LB", "price": -3.99, "skip": "void line"},
   {"raw": "JALAP PEP", "weight": "0.31 lb", "unit": 1.49, "price": 0.46, "name": "Jalapeño peppers", "fk": "Hot peppers"},
   {"raw": "GINGER RT", "weight": "0.22 lb", "unit": 3.99, "price": 0.88, "name": "Ginger root", "fk": "Ginger root"},
   {"raw": "GRK YGRT 5.3OZ", "count": 4, "unit": 1.25, "price": 5.00, "name": "Greek yogurt cups (4)", "fk": "Yogurt"},
   {"raw": "  CPN GRK YGRT", "price": -1.00, "skip": "coupon"},
   {"raw": "BAG FEE", "price": 0.05, "skip": "fee"},
  ],
  "payment": lambda t: [line("CASH", "40.00"), line("CHANGE", money(40 - t))],
  "footer": ["OWNER #00412 - THANK YOU", "SAMPLE RECEIPT - TESTING ONLY"],
  "fx": dict(angle=4.2, blur=1.1, contrast=0.72, seed=3, crease=True, fade=True)},
]

keys = []
for rec in RECEIPTS:
    L, sub, tax = build(rec)
    img = photo(render(L), **rec["fx"])
    img.save(OUT / rec["file"], optimize=True)
    small = img.copy(); small.thumbnail((900, 1800)); small.save(OUT / rec["file"].replace(".png", ".jpg"), quality=82)
    items = [{"receipt_line": it["raw"].strip(), "name": it["name"], "price": it["price"],
              "foodkeeper": it["fk"], "also_accept": it.get("alt", [])} for it in rec["lines"] if "skip" not in it]
    skipped = [{"receipt_line": it["raw"].strip(), "why_excluded": it["skip"]} for it in rec["lines"] if "skip" in it]
    date = rec["header"][2].split()[0]
    keys.append({"id": rec["id"], "file": rec["file"], "store": rec["store"], "purchase_date": date,
                 "difficulty": rec["difficulty"], "subtotal": sub, "tax": tax,
                 "food_items": items, "should_be_excluded": skipped})
json.dump(keys, open(OUT / "answer_keys.json", "w"), indent=1)
print(json.dumps([(k["id"], len(k["food_items"]), k["subtotal"]) for k in keys]))
