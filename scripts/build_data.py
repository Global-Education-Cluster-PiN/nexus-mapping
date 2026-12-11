"""Download the Nexus mapping Excel from Box and write data.json for the dashboard.

Usage:
  python scripts/build_data.py                 # downloads from the BOX_URL environment variable
  python scripts/build_data.py path/to/file.xlsx   # uses a local file instead
Columns are read by position (A to AE), so keep the column order of the sheet.
"""
import datetime, io, json, os, re, sys, urllib.request
import openpyxl

SHEET = os.environ.get("SHEET_NAME", "Mapping Edu Hum-Dev ")
INCLUDE_CONTACTS = os.environ.get("INCLUDE_CONTACTS", "no").lower() == "yes"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data.json")

# column positions (0 = column A)
C = dict(country=0, status=1, contacts=2, inee=3, rwg=4, leg=6, legn=7, gpeca=8, ecw=9, gpe=10, gpet=11, gpem=12,
         gpe_link=13, na=14, jena=15, esa=16, esa_link=17, other=18, cs=19, cs_link=20, hnrp=21, aa=22, aa_link=23,
         nesp=25, nesp_link=26, tep=27, ar=28, mtr=29, cm=30)
DOCS = [  # (column, group, title, note column)
    ("jena", "needs", "Joint Education Needs Assessment", "na"), ("esa_link", "needs", "Education Sector Analysis", "esa"),
    ("other", "needs", "Other system reports", None), ("cs_link", "hum", "Education Cluster Strategy", "cs"),
    ("hnrp", "hum", "HNRP", None), ("aa_link", "hum", "Anticipatory action / preparedness plan", "aa"),
    ("nesp_link", "dev", "National Education Sector Plan", "nesp"), ("tep", "dev", "Transitional Education Plan", None),
    ("gpe_link", "dev", "GPE partnership compact", "gpet"), ("ar", "rev", "Annual review", None),
    ("mtr", "rev", "Mid-term NESP review", None)]
MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def load_bytes():
    if len(sys.argv) > 1:
        return open(sys.argv[1], "rb").read()
    url = os.environ.get("BOX_URL")
    if not url:
        sys.exit("No BOX_URL set and no local file given.")
    req = urllib.request.Request(url, headers={"User-Agent": "nexus-dashboard-refresh"})
    data = urllib.request.urlopen(req, timeout=60).read()
    if not data.startswith(b"PK"):
        sys.exit("The Box link did not return an Excel file. Use the DIRECT download link "
                 "(https://<org>.app.box.com/shared/static/<id>.xlsx) and check the share is 'People with the link'.")
    return data


def txt(v):
    if v is None:
        return ""
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%b %Y")
    return str(v).strip()


def years(t, prefer_last=False):
    nums = [int(x) for x in re.findall(r"(?<!\d)(20\d\d)(?!\d)", t or "")]
    if not nums:
        return None
    if len(nums) == 1:
        p = [nums[0], nums[0]]
    elif prefer_last and len(nums) >= 4:
        p = nums[2:4]
    else:
        p = nums[0:2]
    return [p[0], p[0]] if p[1] < p[0] else p


def yes(t):
    return t.lower().startswith("y")


def has_plan(t):
    l = t.lower().strip()
    return bool(l) and l not in ("n/a", "na", "none", "no", "tbc", "tbd") and not l.startswith(("n/a", "none"))


def status_code(s):
    l = s.lower()
    if "sector" in l: return "sec"
    if "transitioning" in l: return "tr"
    if "transition planned" in l: return "plan"
    if "halted" in l: return "halt"
    return "act"


def main():
    wb = openpyxl.load_workbook(io.BytesIO(load_bytes()))
    ws = wb[SHEET]
    today = datetime.date.today()
    yr = today.year
    out = []
    for row in ws.iter_rows(min_row=3):
        cells = list(row[:31]) + [None] * (31 - len(row[:31]))
        g = lambda k: txt(cells[C[k]].value) if cells[C[k]] is not None else ""
        if not g("country"):
            continue
        docs = []
        for key, grp, title, note in DOCS:
            cell = cells[C[key]]
            if cell is None:
                continue
            urls = []
            if cell.hyperlink and cell.hyperlink.target and not cell.hyperlink.target.startswith("mailto"):
                urls.append(cell.hyperlink.target)
            for u in re.findall(r"https?://\S+", txt(cell.value)):
                u = u.rstrip(".,;)")
                if u not in urls:
                    urls.append(u)
            nt = g(note) if note else ""
            if "http" in nt or len(nt) > 70:
                nt = ""
            for i, u in enumerate(urls):
                docs.append({"g": grp, "t": title + (f" ({i + 1})" if len(urls) > 1 else ""), "u": u, "n": nt})
        o = {"c": g("country"), "st": g("status"), "stc": status_code(g("status")),
             "leg": yes(g("leg")), "legn": g("legn"), "gpeca": g("gpeca"), "ecw": yes(g("ecw")), "gpe": yes(g("gpe")),
             "gpet": g("gpet"), "gpem": g("gpem"), "rewg": yes(g("rwg")), "na": g("na"), "esa": g("esa"), "cs": g("cs"),
             "aa": g("aa"), "aaY": has_plan(g("aa")), "nesp": g("nesp"), "tep": g("tep"), "ar": g("ar"), "mtr": g("mtr"),
             "cm": g("cm"), "r_cs": years(g("cs")), "r_nesp": years(g("nesp"), True),
             "r_gpe": years(g("gpet")) if yes(g("gpe")) else None, "docs": docs}
        if INCLUDE_CONTACTS:
            o["cc"], o["inee"] = g("contacts"), g("inee")
        ops = []
        r = o["r_nesp"]
        if r and r[0] != r[1] and yr <= r[1] <= yr + 2:
            ops.append({"k": "nesp", "t": f"NESP ends {r[1]}: renewal process likely under way or starting. Engage early in the sector analysis and plan design."})
        if not r or r[1] < yr:
            ops.append({"k": "nesp0", "t": "Mapped NESP has ended or is not available. Check the status of the next plan or a Transitional Education Plan."})
        if not o["r_cs"] or o["r_cs"][1] < yr:
            ops.append({"k": "cs", "t": "Mapped cluster strategy has ended. A strategy update is an entry point to align with sector plan priorities."})
        m = re.match(r"([A-Za-z]{3})\D*(20\d\d)", o["gpem"])
        if m and m.group(1).lower() in MON and datetime.date(int(m.group(2)), MON[m.group(1).lower()], 28) >= today:
            ops.append({"k": "gpe", "t": f"GPE compact update meeting expected {o['gpem']}. Prepare EiE inputs with the LEG."})
        if not o["aaY"]:
            ops.append({"k": "aa", "t": "No anticipatory action / preparedness plan mapped. See guidance on contingency planning with the MoE."})
        o["ops"] = ops
        out.append(o)
    if len(out) < 5:
        sys.exit(f"Only {len(out)} countries found: the sheet layout may have changed. data.json NOT updated.")
    payload = {"updated": today.isoformat(), "countries": out}
    new = json.dumps(payload, ensure_ascii=False, indent=1)
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    # ignore the date when comparing, so an unchanged Excel does not create a commit
    strip = lambda s: re.sub(r'"updated": "[^"]*"', "", s)
    if strip(new) == strip(old):
        print("No change in the mapping.")
        return
    open(OUT, "w", encoding="utf-8").write(new)
    print(f"data.json updated: {len(out)} countries, {sum(len(o['docs']) for o in out)} documents.")


if __name__ == "__main__":
    main()
