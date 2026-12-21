#!/usr/bin/env python3
"""Scanne les clips Twitch de la chaine et ecrit clips.json.
Variables d'environnement requises :
  TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET
Optionnel :
  TWITCH_LOGIN (defaut: kilvextv)
Aucune dependance : urllib standard.
"""
import os, sys, json, time, urllib.request, urllib.parse, urllib.error

CLIENT_ID = os.environ["TWITCH_CLIENT_ID"]
CLIENT_SECRET = os.environ["TWITCH_CLIENT_SECRET"]
LOGIN = os.environ.get("TWITCH_LOGIN", "kilvextv")


def get_token():
    body = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "client_credentials",
    }).encode()
    req = urllib.request.Request("https://id.twitch.tv/oauth2/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]


def helix(path, params, token):
    url = "https://api.twitch.tv/helix/" + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Client-Id": CLIENT_ID,
        "Authorization": "Bearer " + token,
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    token = get_token()
    users = helix("users", {"login": LOGIN}, token)
    if not users.get("data"):
        print("Utilisateur introuvable:", LOGIN, file=sys.stderr)
        sys.exit(1)
    bid = users["data"][0]["id"]
    print("broadcaster_id", LOGIN, "=", bid)

    clips, cursor, pages = [], None, 0
    while pages < 60:
        pages += 1
        params = {"broadcaster_id": bid, "first": 100}
        if cursor:
            params["after"] = cursor
        resp = helix("clips", params, token)
        for c in resp.get("data", []):
            clips.append({
                "s": c["id"],
                "t": (c.get("title") or "").strip(),
                "d": (c.get("created_at") or "")[:10],
                "dur": round(c.get("duration") or 0),
                "v": c.get("view_count") or 0,
                "th": c.get("thumbnail_url") or "",
                "url": c.get("url") or ("https://www.twitch.tv/%s/clip/%s" % (LOGIN, c["id"])),
            })
        cursor = (resp.get("pagination") or {}).get("cursor")
        if not cursor:
            break
        time.sleep(0.2)

    clips.sort(key=lambda x: x["d"], reverse=True)
    out = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "login": LOGIN,
        "count": len(clips),
        "clips": clips,
    }
    with open("clips.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("Ecrit", len(clips), "clips dans clips.json")


if __name__ == "__main__":
    main()
