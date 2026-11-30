import asyncio, json, sys
from playwright.async_api import async_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
STUB = r"""
window.claude = { use: async (n) => {
  if (n !== 'sample') return null;
  const f = async (input, opts={}) => {
    await new Promise(r=>setTimeout(r,200));
    if (opts.images) {
      // fake read: mimic AI output for sample A with one wrong match and one discount line
      const items = [
        {line:"ORG BABY SPINACH 5OZ",name:"Organic baby spinach",price:2.99,is_food:true,exclude_reason:null,foodkeeper_id:367,storage:"fridge",match_confidence:"high"},
        {line:"GREEK YOGURT PLAIN 32OZ",name:"Plain Greek yogurt",price:5.49,is_food:true,foodkeeper_id:28,storage:"fridge",match_confidence:"high"},
        {line:"BROCCOLI CROWNS",name:"Broccoli crowns",price:2.49,is_food:true,foodkeeper_id:244,storage:"fridge",match_confidence:"high"},
        {line:"WHOLE MILK 1/2 GAL",name:"Whole milk",price:2.89,is_food:true,foodkeeper_id:24,storage:"fridge",match_confidence:"high"},
        {line:"STRAWBERRIES 1LB",name:"Strawberries",price:3.99,is_food:true,foodkeeper_id:429,storage:"fridge",match_confidence:"low"}];
      return {text: JSON.stringify({store:"HARVEST LANE MARKET",purchase_date:"2026-11-28",items}), truncated:false, modelTierApplied:"default", modelApplied:opts.model};
    }
    const ids = [...String(input).matchAll(/^(\d+)\|/gm)].map(m=>+m[1]);
    const txt = JSON.stringify([{title:"Test frittata",minutes:20,uses:ids.slice(0,2),pantry_staples:["olive oil"],steps:["a","b"],why:"test"},
      {title:"Chicken bowl",minutes:20,uses:ids.slice(1,3),pantry_staples:["chicken stock"],steps:["a"],why:"x"}]);
    opts.onText && opts.onText({text:txt, delta:txt});
    return {text: txt, truncated:false, modelTierApplied:"quick", modelApplied: opts.model};
  };
  return f;
}};
"""
async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await b.new_page(viewport={"width":430,"height":900})
    errs=[]; pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
    html=open(ROOT/"app/grocery-ai.html").read()
    await pg.set_content("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><script>"+STUB+"</script></head><body>"+html+"</body></html>")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=str(ROOT/"tests/screens/s1_empty.png"))
    await pg.click("text=Scan receipt"); await pg.click("button.sample >> nth=0")
    await pg.click("text=Read receipt with AI"); await pg.wait_for_timeout(1500); print("errs so far", errs)
    await pg.screenshot(path=str(ROOT/"tests/screens/s2_review.png"), full_page=True)
    # milk needs a date
    await pg.click("text=Add 5 items"); await pg.wait_for_timeout(300)
    t = await pg.inner_text("#toast"); print("toast:", t)
    await pg.fill("input[type=date]", "2026-12-04"); await pg.wait_for_timeout(100)
    await pg.click("text=/Add 5 items/"); await pg.wait_for_timeout(300)
    await pg.click("text=+3 days"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=str(ROOT/"tests/screens/s3_fridge.png"), full_page=True)
    await pg.click(".checkin >> text=Tossed >> nth=0"); await pg.wait_for_timeout(200)
    await pg.click("role=tab[name=/Recipes/]"); await pg.click("text=Suggest 3 recipes"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=str(ROOT/"tests/screens/s4_recipes.png"), full_page=True)
    await pg.click("role=tab[name=/Waste/]"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=str(ROOT/"tests/screens/s5_waste.png"), full_page=True)
    await pg.click("role=tab[name=/Settings/]"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=str(ROOT/"tests/screens/s6_settings.png"), full_page=True)
    print("errors:", errs)
    await b.close()
asyncio.run(main())
