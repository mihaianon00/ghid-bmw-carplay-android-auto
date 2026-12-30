"""Citește ultima versiune (release, inclusiv pre-release) a fiecărui proiect din ghid și scrie versiuni.json.

Rulează zilnic din GitHub Actions. Fără dependențe: doar biblioteca standard Python.
Dacă s-a schimbat ceva față de versiuni.json, scrie lista schimbărilor în schimbari.md (pentru issue-ul de notificare).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

REPOS = [
    "valinet/nbt-aacp",
    "JayJay3071/nbt-android-auto",
    "kdrcoding/bmw-headunit-carplay",
    "aurimelisprojects/nbt-wireless",
    "Kammelleon/myNBT-iD4-Apps",
    "mmsa-tech/nbt-tool",
    "cosminr86/f10-idrive-dashboard",
    "st1ng/nbtevo-carplay-advanced",
    "Sq00ky/Supra-iDrive6-Android-Auto",
    "LeongKY/HUD-Plus",
    "CalgonDD/Custom-ID6-Apps",
    "Jiraiya43/EntryNav2-Android-Auto",
    "oguzkarcan/EntryNav2-CarPlay",
    "CallMeLewis/EntryNav-Apps",
    "wdijahah/bmw-cic-mmi",
    "josemalm32/bmw-cic-androidauto",
    "robertnisipeanu/mgu-store",
    "pachi81/GlucoDataAuto",
    "pachi81/GlucoDataHandler",
    "cars-done/NBT-EVO-ID4-AACP",
    "ftojke/BMW-iDrive6-CarPlay-HUD",
    "inotbarnacle/iDriveDeck",
    "Metsavend/nbt-drivestats",
    "hu-craft1/NBTmonitor",
    "josemalm32/cic-bmw-diagnostics",
    "josemalm32/cic-live-monitor",
    "Wozzify/EWESB-Coder-Cic",
    "tom-pryor/nbtapps",
    "Yalozo/nbt-aad-usb-tools",
    "Carsmoto/MGU-Apps",
    "fskop123-lab/easy-aacp-app",
    "wangshihao0726-lang/bmw-cic-sport-data",
    "cauliflowermossgrape/idrive7-apps",
    "robertnisipeanu/idrive-apps",
]

# Doar urmărite: NU apar în ghid, dar o schimbare la ele deschide tot un issue de notificare.
WATCH = {
    "DennexA/NBT-Carplay-AndroidAuto": "reîmpachetare valinet fără sursă; verifică dacă a publicat codul (surse/analiza-dennexa.md)",
    "Viaszx/BMW_HU_Info": "fără program de descărcat din 2023; verifică dacă a publicat ceva",
}

TOKEN = os.environ.get("GITHUB_TOKEN", "")
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "ghid-bmw-versiuni"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def info(repo, commits=False):
    try:
        rel = [] if commits else get(f"https://api.github.com/repos/{repo}/releases?per_page=5")
        rel = [r for r in rel if not r.get("draft")]
        if rel:
            r = rel[0]
            return {"tag": r.get("tag_name") or "", "name": (r.get("name") or "").strip(), "date": (r.get("published_at") or "")[:10],
                    "pre": bool(r.get("prerelease")), "url": r.get("html_url") or f"https://github.com/{repo}/releases"}
        c = get(f"https://api.github.com/repos/{repo}/commits?per_page=1")
        if c:
            return {"tag": "", "name": "", "date": c[0]["commit"]["committer"]["date"][:10], "pre": False,
                    "url": f"https://github.com/{repo}/commits"}
    except Exception as e:  # un proiect indisponibil nu oprește restul
        print(f"{repo}: {e}", file=sys.stderr)
    return None


def main():
    path = "versiuni.json"
    old = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f).get("proiecte", {})
    new = {}
    for repo in REPOS + list(WATCH):
        i = info(repo, commits=repo in WATCH)  # la cele urmărite: ultimul commit (ex. publicarea sursei)
        new[repo] = i if i else old.get(repo)
    changes = []
    for repo, i in new.items():
        o = old.get(repo)
        if i and o and (i.get("tag"), i.get("date")) != (o.get("tag"), o.get("date")):
            note = f" — _doar urmărit, nu e în ghid: {WATCH[repo]}_" if repo in WATCH else ""
            changes.append(f"- **{repo}**: {o.get('tag') or o.get('date')} → **{i.get('tag') or i.get('date')}** ({i.get('date')}) {i.get('url')}{note}")
    if new == old:
        print("Nicio schimbare.")
        return
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"verificat": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "proiecte": new}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    if changes:
        with open("schimbari.md", "w", encoding="utf-8") as f:
            f.write("Versiuni noi la proiectele din ghid. Verifică dacă textul de compatibilitate din ghid mai e corect:\n\n")
            f.write("\n".join(changes) + "\n")
    print(f"{len(changes)} schimbări.")


if __name__ == "__main__":
    main()
