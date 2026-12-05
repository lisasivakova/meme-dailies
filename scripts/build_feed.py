#!/usr/bin/env python3
"""Build feed.json for Meme Dailies: a big list of fresh meme links.

Runs on GitHub every 3 hours. It only collects links (no images are stored),
so the phone can load memes even when meme-api.com is slow or unreachable.
Keeps memes posted in the last 10 days (Are.na: 60 days), merges with the
previous feed on the live site, and drops anything filtered or too old.
"""
import json, os, re, time, random, urllib.request, urllib.parse
from datetime import datetime, timezone

MAX_AGE_DAYS = 10
ARENA_MAX_DAYS = 60
UA = {"User-Agent": "meme-dailies-feed/3.0 (github pages)"}

SUBS = ["me_irl", "meirl", "2meirl4meirl", "surrealmemes", "ClassicalArtMemes", "trippinthroughtime",
        "comedyheaven", "absurdmemes", "TherapyMemes", "ArtHistoryMemes", "antimeme", "wholesomememes",
        "CuratedTumblr", "NonPoliticalTwitter", "okbuddyphd", "BrandNewSentence", "boottoobig",
        "okbuddycinephile", "PhilosophyMemes", "sciencememes", "catmemes", "dogmemes", "ProgrammerHumor",
        "introvertmemes", "ADHDmemes", "MovieMemes", "tumblr", "rareinsults", "technicallythetruth",
        "suspiciouslyspecific", "mildlyinfuriating", "whenthe", "notinteresting", "hmmm",
        "blursedimages", "FellowKids", "oddlyspecific", "ExplainTheJoke", "BikiniBottomTwitter", "IllegallySmolCats"]
ARENA = ["relatable-memes", "memes-general", "existentialist-memes", "sacred-memes", "memes-memes-memes"]

WORDS = [
    "trump", "biden", "kamala", "harris", "obama", "putin", r"zelensk\w*", r"ukrain\w*", r"russia\w*", r"israel\w*", "gaza",
    r"palestin\w*", "hamas", "maga", r"democrat\w*", r"republican\w*", r"election\w*", r"vot(e|ing|er)s?", r"politic\w*",
    "congress", r"senat\w*", r"president\w*", r"liberal\w*", r"conservative\w*", r"leftist\w*", "woke", "elon", "musk",
    "abortion", r"nazi\w*", "hitler", "isis", r"terror\w*", "war", r"shoot\w*", "guns?", r"rape\w*", r"porn\w*", r"sex\w*",
    "nsfw", "nudes?", "onlyfans", "horny", "cum", "dick", "boobs?", "tits", "penis", "vagina", "fortnite", r"gta( ?\d)?",
    "npcs?", "call of duty", "roblox", "minecraft", "pok[eé]mon", "zelda", "mario", "nintendo", "xbox", "playstation", "ps5",
    "steam", "gamers?", "gaming", "video ?games?", "elden", "skyrim", "valorant", "genshin", "league of legends", "anime",
    "manga", "waifu", "marvel", "batman", "superman", "spider-?man", "avengers", "fan ?art", r"iran\w*", "missiles?", "idf",
    "netanyahu", "vance", "tariffs?", "white house", "gop", "dems", "ice agents?", r"deport\w*", r"immigra\w*",
    r"communis\w*", r"socialis\w*", r"fascis\w*", r"capitalis\w*", "billionaires?", "bombs?", "troops", "army",
    "soldiers?", "incels?", "bullets?", "kill(s|ed|ing)?", r"murder\w*", r"dead bod\w*", r"retard\w*", r"n[i1]gg\w*",
    r"f[a@]g\w*", "tranny", "kill (yo)?ur ?self", "kys", r"suicid\w*",
]
BLOCK = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.I)
NON_LATIN = re.compile("[Ѐ-ӿ؀-ۿऀ-෿぀-ヿ一-鿿가-힯]")


def get_json(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            last = e
            time.sleep(2 + i * 3)
    print("  failed:", url, last)
    return None


def ok_title(t):
    t = t or ""
    return not BLOCK.search(t) and not NON_LATIN.search(t)


def reddit():
    out, newest = [], 0
    for sub in SUBS:
        got = 0
        for _ in range(2):                       # two random draws from the sub's hot list
            d = get_json(f"https://meme-api.com/gimme/{sub}/50")
            for m in (d or {}).get("memes", []):
                pid = (m.get("postLink") or "").rsplit("/", 1)[-1]
                try:
                    rid = int(pid, 36)
                except ValueError:
                    continue
                newest = max(newest, rid)
                url = m.get("url") or ""
                if m.get("nsfw") or m.get("spoiler") or not url or re.search(r"\.(gif|gifv|mp4)(\?|$)", url, re.I):
                    continue
                if not ok_title(m.get("title")):
                    continue
                out.append({"id": "r_" + pid, "src": sub, "url": url, "rid": rid})
                got += 1
            time.sleep(0.4)
        print(f"  r/{sub}: {got}")
    # reddit ids grow ~1.43M a day: use the newest id as "now" to estimate age
    fresh = []
    for m in out:
        age = (newest - m.pop("rid")) / 1.43e6
        if age <= MAX_AGE_DAYS:
            m["t"] = int(time.time() - age * 86400)
            fresh.append(m)
    return fresh


def arena():
    out, cutoff = [], time.time() - ARENA_MAX_DAYS * 86400
    for slug in ARENA:
        info = get_json(f"https://api.are.na/v2/channels/{slug}?per=1")
        if not info:
            continue
        n = info.get("length") or 0
        last = max(1, -(-n // 100))
        for page in (last, last - 1):
            if page < 1:
                continue
            d = get_json(f"https://api.are.na/v2/channels/{slug}/contents?per=100&page={page}")
            for b in (d or {}).get("contents", []):
                img = b.get("image") or {}
                url = (img.get("large") or img.get("display") or img.get("original") or {}).get("url")
                if b.get("class") != "Image" or not url or re.search(r"\.gif(\?|$)", url, re.I):
                    continue
                try:
                    t = datetime.fromisoformat(b["created_at"].replace("Z", "+00:00")).timestamp()
                except Exception:
                    continue
                if t < cutoff or not ok_title(b.get("title")) or not ok_title(b.get("description")):
                    continue
                out.append({"id": f"a_{b['id']}", "src": "arena", "url": url, "t": int(t)})
        print(f"  are.na/{slug}: {len(out)} total")
    return out


def previous():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repo:
        return []
    owner, name = repo.split("/", 1)
    url = f"https://{owner.lower()}.github.io/{name}/feed.json?{int(time.time())}"
    d = get_json(url, tries=1)
    return (d or {}).get("items", [])


def main():
    now = time.time()
    items = {}
    for m in previous():
        items[m["id"]] = m
    for m in reddit() + arena():
        items[m["id"]] = m
    keep = []
    for m in items.values():
        limit = ARENA_MAX_DAYS if m["src"] == "arena" else MAX_AGE_DAYS
        if now - m.get("t", now) <= limit * 86400:
            keep.append(m)
    keep.sort(key=lambda m: -m.get("t", 0))
    keep = keep[:6000]
    os.makedirs("_site", exist_ok=True)
    with open("_site/feed.json", "w") as f:
        json.dump({"updated": int(now), "items": keep}, f, separators=(",", ":"))
    print(f"feed.json: {len(keep)} memes")


if __name__ == "__main__":
    main()
