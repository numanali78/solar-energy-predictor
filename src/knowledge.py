import json
import re
from pathlib import Path
from urllib.parse import quote
import requests

COUNTRIES = {}
for row in json.loads((Path(__file__).resolve().parents[1] / "data" / "countries.json").read_text(encoding="utf8")):
    for alias in [row["name"]["common"], row["name"]["official"], row["cca3"], *row["altSpellings"]]:
        if len(alias) >= 3 or alias in ("UK", "US", "UAE"):
            COUNTRIES[alias.casefold()] = row


def fact(question):
    q = question.casefold().strip(" ?.!")
    if re.search(r"\b(old|former|first|previous|before|previously|history|why|when|rate|exchange|price|population|past|was|tha|thi|kab|president|minister|latest|current|now|today|\d+)\b",q):
        return
    fields = []
    if re.search(r"\b(capitals?|darul hukumat|darul hukoomat)\b",q):
        fields.append("Capital")
    if re.search(r"\bcurrenc(y|ies)\b",q):
        fields.append("Currency")
    if not fields:
        return
    name = re.sub(r"\b(what|is|are|the|of|and|capital|city|currency|ka|ki|kya|hai|batao|darul hukumat|darul hukoomat)\b|['’]s\b"," ",q)
    country = COUNTRIES.get(" ".join(name.split()))
    if not country:
        return
    values = {"Capital":", ".join(country["capital"]),
              "Currency":", ".join(v["name"]+" ("+code+")" for code,v in country["currencies"].items())}
    if all(values[k] for k in fields):
        return country["name"]["common"]+" · "+" · ".join(k+" — "+values[k] for k in fields)+"\n\nSource — https://github.com/mledoze/countries (local snapshot)"


def topic_for(question):
    q = question.strip(" ?!.")
    match = re.fullmatch(r"(?i)(?:what is|who is|who was|define|explain) (?:an? |the )?(.+)|(.+?) (?:kya hai|kon hai|kaun hai)",q)
    if match:
        topic = (match[1] or match[2]).strip()
        if re.fullmatch(r"[\w -]{2,70}",topic) and len(topic.split()) <= 6:
            return topic[0].upper()+topic[1:]


def reference(topic):
    slug = quote(topic.replace(" ","_"),safe="")
    r = requests.get("https://en.wikipedia.org/api/rest_v1/page/summary/"+slug,
                     headers={"User-Agent":"SolarEnergyPredictor/1.0 (local educational app; python-requests)"},
                     timeout=(3,6))
    r.raise_for_status()
    page = r.json()
    if page.get("type") != "standard" or not page.get("extract"):
        return
    text = page["extract"]
    url = "https://en.wikipedia.org/wiki/"+quote(page["title"].replace(" ","_"),safe="")
    return text[:1200], url
