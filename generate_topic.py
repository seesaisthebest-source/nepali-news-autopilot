#!/usr/bin/env python3
"""
Naya topic ko topic.json AI bata banaune.
Use:  python maker/generate_topic.py "UPI fraud se kaise bachein" maker/topics/upi.json
Chahiyo:  ANTHROPIC_API_KEY (env)
"""
import json, os, re, sys, requests

MODEL = "claude-sonnet-5-5"
LANG = os.environ.get("VIDEO_LANG", "Nepali (Devanagari script, natural Nepali as spoken in Nepal; keep English words like card, bank, wallet)")
VOICE = os.environ.get("VIDEO_VOICE", "ne-NP-HemkalaNeural")   # purush: ne-NP-SagarNeural, Hindi: hi-IN-SwaraNeural

SCHEMA = """Return ONLY valid JSON (no markdown fences) in exactly this shape:
{
 "brand": "THE PUBLIC RECORD",
 "voice": "<VOICE>",
 "rate": "+0%",
 "youtube": {"title": "... #shorts", "description": "... Educational jaankari, advice nahi.", "tags": ["..."]},
 "scenes": [
  {"title": "short title, may colour a word like {{blue|Debit Card}} (colours: blue red green purple teal orange ink) and may end with 1 emoji",
   "narration": "1-2 short spoken sentences, no emoji",
   "blocks": [ ...1 to 3 blocks... ]}
 ]
}
Block types (use only these):
 {"type":"card","tag":"DEBIT","label":"DEBIT CARD","color":"blue"}              (only for bank-card topics)
 {"type":"cards","items":[{"tag":"..","label":"..","color":".."}, {"title":"..","sub":".."}]}  (max 6 items)
 {"type":"boxes","sep":"→","items":[{"icon":"🏦","text":"..","color":".."}]}   (2 or 3 items; sep optional; text max 3 words)
 {"type":"stat","small":"small grey line","big":"big highlighted line, max 4 words","color":".."}
 {"type":"pill","text":"short line"}
 {"type":"note","text":"small italic line"}
Rules: 8 to 10 scenes. Scene 1 = hook. Last scene = question asking viewers to comment, plus a note
"Educational jaankari, advice nahi" in the video language. Facts must be accurate and general; never give
personal financial advice; avoid exact numbers unless widely established (say "aam taur par").
Total narration about 75-95 seconds when spoken."""


def main():
    if len(sys.argv) < 3:
        sys.exit('Use: generate_topic.py "topic idea" out.json')
    idea, out = sys.argv[1], sys.argv[2]
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                 "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": 6000,
              "system": "You write accurate, simple explainer scripts for vertical YouTube Shorts.",
              "messages": [{"role": "user", "content":
                  f"Topic: {idea}\nLanguage: {LANG}\n\n{SCHEMA.replace('<VOICE>', VOICE)}"}]},
        timeout=180)
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"])
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    data = json.loads(text)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Saved", out, "-", len(data["scenes"]), "scenes")


if __name__ == "__main__":
    main()
