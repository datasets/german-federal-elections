#!/usr/bin/env python3
"""Build German federal election results since 1949 from two open files of the Federal Returning Officer.

1. btw_ab49_datenbank_ergebnisse.csv: votes, turnout and seats by party, for Germany, every state and West/East.
2. btw_kerg.zip: one file per election with the count in every constituency.

Party columns in the constituency files are named differently each year. Each one is matched to the
party in file 1 by its national total of first and second votes, so a wrong match stops the build.

Usage: python3 scripts/build.py            download and build
       python3 scripts/build.py --archive  build from archive/ without the network
"""
import csv
import io
import re
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "DataHub (+https://datahub.io)"}
SITE = "https://www.bundeswahlleiterin.de/bundestagswahlen/"
FILES = {"votes": "btw_ab49_datenbank_ergebnisse.csv", "constituencies": "btw_kerg.zip"}

DATES = {1949: "1949-08-14", 1953: "1953-09-06", 1957: "1957-09-15", 1961: "1961-09-17", 1965: "1965-09-19",
         1969: "1969-09-28", 1972: "1972-11-19", 1976: "1976-10-03", 1980: "1980-10-05", 1983: "1983-03-06",
         1987: "1987-01-25", 1990: "1990-12-02", 1994: "1994-10-16", 1998: "1998-09-27", 2002: "2002-09-22",
         2005: "2005-09-18", 2009: "2009-09-27", 2013: "2013-09-22", 2017: "2017-09-24", 2021: "2021-09-26",
         2025: "2025-02-23"}
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]

STATES = {"Baden-Württemberg": "Baden-Württemberg", "Bayern": "Bavaria", "Berlin": "Berlin",
          "Brandenburg": "Brandenburg", "Bremen": "Bremen", "Hamburg": "Hamburg", "Hessen": "Hesse",
          "Mecklenburg-Vorpommern": "Mecklenburg-Western Pomerania", "Niedersachsen": "Lower Saxony",
          "Nordrhein-Westfalen": "North Rhine-Westphalia", "Rheinland-Pfalz": "Rhineland-Palatinate",
          "Saarland": "Saarland", "Sachsen": "Saxony", "Sachsen-Anhalt": "Saxony-Anhalt",
          "Schleswig-Holstein": "Schleswig-Holstein", "Thüringen": "Thuringia"}
REGIONS = {"Früheres Bundesgebiet und Berlin-West": "West", "Neue Länder und Berlin-Ost": "East"}

# The source's own spelling varies between years for these parties; one spelling keeps each as one series.
SPELLING = {"ödp": "ÖDP", "ZENTRUM": "Zentrum", "Familie": "FAMILIE", "Die Violetten": "DIE VIOLETTEN",
            "B90/Gr": "Bündnis 90/Grüne (East)", "Andere KWV": "Independents and voter groups",
            "sonstige": "Other", "KPD (Ost)": "KPD (founded 1990)"}
# Three different parties used the letters KPD.
KPD = {1976: "KPD (founded 1970)", 1983: "KPD (Marxist-Leninist)"}


def get(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500:
                raise
            error = e
        except OSError as e:
            error = e
        time.sleep(5 * (attempt + 1))
    raise SystemExit(f"could not fetch {url}: {error}")


def fetch():
    """Read the two files, finding their addresses on the page for the 1949 election."""
    if "--archive" in sys.argv:
        return {k: (ROOT / "archive" / v).read_bytes() for k, v in FILES.items()}
    page_url = SITE + "1949.html"
    page = get(page_url).decode("utf-8")
    out = {}
    for key, name in FILES.items():
        links = set(re.findall(r'href="([^"]*/' + re.escape(name) + r')"', page))
        assert len(links) == 1, f"expected one link to {name} on {page_url}, found {links}"
        out[key] = get(urljoin(page_url, links.pop()))
    return out


def election_date(year):
    if year in DATES:
        return DATES[year]
    page = re.sub(r"<[^>]+>", " ", get(f"{SITE}{year}.html").decode("utf-8"))
    m = re.search(r"Deutschen Bundestag\s*am (\d+)\. (" + "|".join(MONTHS) + rf") {year}", page)
    assert m, f"no election date found for {year}"
    return f"{year}-{MONTHS.index(m[2]) + 1:02d}-{int(m[1]):02d}"


def num(s):
    """German thousands points; a dash or blank means none."""
    s = s.strip().replace(".", "")
    return 0 if s in ("", "–", "-") else int(s)


def decode(b):
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252")


def rows_of(text):
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))


def share(part, whole):
    return f"{100 * part / whole:.2f}"


def vote_types(year):
    """1949: one vote each. Since 1953: a first vote for a candidate and a second for a party."""
    return [("single", 0)] if year == 1949 else [("first", 0), ("second", 1)]


def read_votes(blob):
    rows = rows_of(blob.decode("utf-8-sig"))
    assert any("Datenlizenz Deutschland" in r[0] and "by-2-0" in r[0] for r in rows[:5]), "licence line changed"
    h = next(i for i, r in enumerate(rows) if r[0] == "Merkmal/Partei")
    head = [tuple(" ".join(c.replace("-\n", "-").split()) for c in t) for t in zip(*rows[h:h + 3])]
    col = {}
    for j, t in enumerate(head):
        if any(t):
            assert t not in col, f"column twice: {t}"
            col[t] = j
    areas = {"Deutschland": "Germany", **STATES, **REGIONS}
    votes, name_note = {}, {}
    measures = {"Wahlberechtigte": "eligible", "Wählende": "voters", "ungültige Stimmen": "invalid",
                "gültige Stimmen/Sitze insgesamt": "valid"}
    totals, seats = defaultdict(dict), {}
    for r in rows[h + 3:]:
        label, year = r[0].strip(), r[1].strip()
        if not label:
            continue
        year = int(year)
        cells = {en: tuple(num(r[col[(de, t, "Anzahl")]]) for t in ("Erststimmen", "Zweitstimmen"))
                 for de, en in areas.items()}
        # Our shares are calculated from the counts; they must round to the source's own.
        seat = {k: num(r[col[("Deutschland", a, b)]]) for k, a, b in [
            ("seats", "Sitze einschl. Abgeordnete BE", "Gesamt"),
            ("constituency_seats", "Sitze einschl. Abgeordnete BE", "Wahlkreis"),
            ("list_seats", "Sitze einschl. Abgeordnete BE", "Landesliste"),
            ("women", "Sitze einschl. Abgeordnete BE", "Gesamt Frauen"),
            ("without_west_berlin", "Sitze ohne Abgeordnete BE", "Gesamt")]}
        if label in measures:
            for area, v in cells.items():
                totals[year, area][measures[label]] = v
            if measures[label] == "eligible":
                totals[year, "Germany"]["age"] = int(re.search(r"(\d+) Jahre und älter", r[2])[1])
            if measures[label] == "valid":
                seats[year, None] = seat
            continue
        party = KPD.get(year, label) if label == "KPD" else SPELLING.get(label, label)
        for k, t in enumerate(("Erststimmen", "Zweitstimmen")):
            theirs = r[col[("Deutschland", t, "%")]].strip().replace(",", ".")
            if cells["Germany"][k]:
                ours = 100 * cells["Germany"][k] / totals[year, "Germany"]["valid"][k]
                assert abs(ours - float(theirs)) <= 0.0501, (party, year, t, ours, theirs)
        assert (year, party) not in votes, (year, party)
        votes[year, party] = cells
        m = re.search(r"Parteiname (?:von |bis )?[\d-]+: (.+)$", r[2])
        name_note[year, party] = m[1].strip() if m else (label if label not in ("Andere KWV", "sonstige") else party)
        seats[year, party] = seat
    return votes, name_note, totals, seats


def check_votes(votes, totals, seats):
    years = sorted({y for y, _ in votes})
    assert years[:21] == sorted(DATES), years
    for y in years:
        parties = [p for yy, p in votes if yy == y]
        for area in ["Germany", *STATES.values(), *(REGIONS.values() if y >= 1990 else [])]:
            t = totals[y, area]
            for k in (0, 1):
                assert sum(votes[y, p][area][k] for p in parties) == t["valid"][k], (y, area, k)
                # The Saarland count was 80 second votes short of its voters in 1980, and 1 short in 1983.
                gap = t["voters"][k] - t["valid"][k] - t["invalid"][k]
                assert gap == ({1980: 80, 1983: 1}.get(y, 0) if k and area in ("Germany", "Saarland") else 0), (y, area, k, gap)
        for p in parties:
            for k in (0, 1):
                assert sum(votes[y, p][s][k] for s in STATES.values()) == votes[y, p]["Germany"][k], (y, p, k)
                if y >= 1990:
                    assert votes[y, p]["West"][k] + votes[y, p]["East"][k] == votes[y, p]["Germany"][k], (y, p, k)
            s = seats[y, p]
            assert s["constituency_seats"] + s["list_seats"] == s["seats"], (y, p)
            if y == 1949:
                assert votes[y, p]["Germany"][0] == votes[y, p]["Germany"][1], p
        for key in ("seats", "constituency_seats", "list_seats", "women"):
            assert sum(seats[y, p][key] for p in parties) == seats[y, None][key], (y, key)
    return years


def read_constituencies(blob, votes, totals, years):
    z = zipfile.ZipFile(io.BytesIO(blob))
    names = {}
    for n in z.namelist():
        m = re.fullmatch(r"btw(\d{4})(-w)?_kerg\.csv", n)
        if m and (int(m[1]) not in names or m[2]):   # -w: 2021 with the February 2024 repeat in Berlin
            names[int(m[1])] = n
    assert set(DATES) <= set(names) and set(names) == set(years), sorted(names)
    info, results = [], []
    for y in years:
        rows = rows_of(decode(z.read(names[y])))
        h = next(i for i, r in enumerate(rows) if "Wahlberechtigte" in [c.strip() for c in r])
        width = max(i for i, c in enumerate(rows[h]) if c.strip()) + 1
        first = [i for i, c in enumerate(rows[h]) if c.strip() == "Wahlberechtigte"][0]
        grouped = "Endgültig" in rows[h + 2]           # since 2005: four columns per party, with the last result
        cols, label = defaultdict(dict), ""
        for j in range(first, width + (3 if grouped else 0)):
            if j < len(rows[h]) and rows[h][j].strip():
                label, start = " ".join(rows[h][j].split()), j
            if grouped:
                if j - start == 0 or j - start == 2:
                    assert rows[h + 2][j] == "Endgültig" and rows[h + 1][j] == ("Erststimmen" if j == start else "Zweitstimmen"), (y, j)
                    cols[label][0 if j == start else 1] = j
            else:
                sub = rows[h + 1][j].strip() if y > 1949 else ""
                for k in {"Erststimmen": [0], "Zweitstimmen": [1], "": [0, 1]}[sub]:
                    assert k not in cols[label], (y, label)
                    cols[label][k] = j
        data = [r for r in rows[h + 2:] if r and r[0].strip().isdigit()]
        de_states = {s.lower(): en for s, en in STATES.items()}
        de_states["baden-wuerttemberg"] = "Baden-Württemberg"
        areas = [r for r in data if r[1].strip().lower() in de_states and
                 (int(r[0]) > 900 or (r[2].strip() == "99" and int(r[0]) <= 16))]
        nation = [r for r in data if r[1].strip().lower().startswith("bundesgebiet")]
        assert len(nation) == 1, y
        seen = {id(r) for r in areas + nation}
        seats_rows = sorted((r for r in data if id(r) not in seen), key=lambda r: int(r[0]))
        numbers = [int(r[0]) for r in seats_rows]
        assert numbers == list(range(1, len(numbers) + 1)), (y, len(numbers))
        code = {}
        for r in areas:
            en = de_states[r[1].strip().lower()]
            code[r[0].strip().lstrip("0")] = en
            if grouped:                                # 901 in the state's own row, 1 in its constituencies' rows
                code[str(int(r[0]) % 100)] = en
            elif r[2].strip():
                code[r[2].strip()] = en

        def cell(r, c, k):
            return num(r[cols[c][k]]) if k in cols[c] and cols[c][k] < len(r) else 0

        fixed = {"eligible": 0, "voters": 0, "invalid": 0, "valid": 0}
        for c in list(cols):
            for key, start in [("eligible", "Wahlberechtigte"), ("voters", "Wähle"), ("invalid", "Ungültige"), ("valid", "Gültige")]:
                if c.startswith(start) and not c.startswith("Wählerg"):
                    fixed[key] = c
        party_cols = [c for c in cols if c not in fixed.values()]
        total = {p: v["Germany"] for (yy, p), v in votes.items() if yy == y}
        match = {}
        for c in party_cols:
            got = (cell(nation[0], c, 0), cell(nation[0], c, 1))
            if got == (0, 0):
                continue
            hits = [p for p, v in total.items() if v == got]
            assert len(hits) == 1 and hits[0] not in match.values(), (y, c, got, hits)
            match[c] = hits[0]
        assert set(match.values()) == {p for p, v in total.items() if v != (0, 0)}, y
        state_sum = defaultdict(int)
        for r in seats_rows:
            number, state = int(r[0]), code[r[2].strip().lstrip("0")]
            t = {key: tuple(cell(r, c, k) for k in (0, 1)) for key, c in fixed.items()}
            # Where a file gives voters once, the second column is the same number.
            for key in ("eligible", "voters"):
                if t[key][1] == 0:
                    t[key] = (t[key][0], t[key][0])
                assert t[key][0] == t[key][1], (y, number, key)
            assert t["eligible"][0] >= t["voters"][0] > 0, (y, number)
            for k in (0, 1):
                assert t["valid"][k] + t["invalid"][k] <= t["voters"][k], (y, number)
                assert sum(cell(r, c, k) for c in match) == t["valid"][k], (y, number, k)
                for c, p in match.items():
                    state_sum[state, p, k] += cell(r, c, k)
                for key in ("eligible", "voters", "valid", "invalid"):
                    state_sum[state, key, k] += t[key][k]
            name = " ".join(r[1].split())
            info.append([y, number, name, state, t["eligible"][0], t["voters"][0], share(t["voters"][0], t["eligible"][0])]
                        + (["", "", t["valid"][0]] if y == 1949 else [t["valid"][0], t["valid"][1], ""]))
            for vote, k in vote_types(y):
                for c, p in match.items():
                    n = cell(r, c, k)
                    if n:
                        results.append([y, number, vote, p, n])
        # Every state must add up to the other file, party by party.
        for s in STATES.values():
            for k in (0, 1):
                for p in match.values():
                    assert state_sum[s, p, k] == votes[y, p][s][k], (y, s, p, k, state_sum[s, p, k], votes[y, p][s][k])
                for key in ("eligible", "voters", "valid", "invalid"):
                    assert state_sum[s, key, k] == totals[y, s][key][k], (y, s, key)
    return info, results


def write(name, header, rows):
    keys = header.index("votes") if "votes" in header else 2
    assert len({tuple(r[:keys]) for r in rows}) == len(rows), f"{name}: repeated key"
    with open(ROOT / "data" / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def main():
    blobs = fetch()
    votes, names, totals, seats = read_votes(blobs["votes"])
    years = check_votes(votes, totals, seats)
    info, results = read_constituencies(blobs["constituencies"], votes, totals, years)
    (ROOT / "data").mkdir(exist_ok=True)

    order = {y: sorted((p for yy, p in votes if yy == y),
                       key=lambda p: (-votes[y, p]["Germany"][1], -votes[y, p]["Germany"][0], p)) for y in years}
    elections, party, seat_rows, turnout, state = [], [], [], [], []
    for y in years:
        t, ps = totals[y, "Germany"], order[y]
        kind = 1                                       # the vote that sets the seats: second vote, or 1949's only vote
        valid = t["valid"][kind]
        winners = [p for p in ps if seats[y, p]["seats"]]
        union = votes[y, "CDU"]["Germany"][kind] + votes[y, "CSU"]["Germany"][kind]
        spd = votes[y, "SPD"]["Germany"][kind]
        unseated = sum(votes[y, p]["Germany"][kind] for p in ps if p not in winners)
        elections.append([y, election_date(y), t["age"], t["eligible"][0], t["voters"][0], share(t["voters"][0], t["eligible"][0]),
                          valid, t["invalid"][kind], share(union, valid), share(spd, valid), share(union + spd, valid),
                          "" if y == 1949 else share(unseated, valid),
                          len([p for p in winners if p != "Independents and voter groups" and seats[y, p]["without_west_berlin"]]),
                          seats[y, None]["seats"], seats[y, None]["seats"] - seats[y, None]["without_west_berlin"] if y < 1990 else "",
                          seats[y, None]["women"]])
        for vote, k in vote_types(y):
            for p in ps:
                n = votes[y, p]["Germany"][k]
                if n:
                    party.append([y, vote, p, names[y, p], n, share(n, t["valid"][k])])
        for p in winners:
            s = seats[y, p]
            seat_rows.append([y, p, names[y, p], s["seats"], s["constituency_seats"], s["list_seats"],
                              s["without_west_berlin"] if y < 1990 else "", s["women"]])
        for area in [*STATES.values(), *REGIONS.values()]:
            a = totals[y, area]
            if not a["eligible"][0]:
                continue
            kind_of = "state" if area in STATES.values() else "region"
            turnout.append([y, area, kind_of, a["eligible"][0], a["voters"][0], share(a["voters"][0], a["eligible"][0])]
                           + (["", "", a["valid"][0]] if y == 1949 else [a["valid"][0], a["valid"][1], ""]))
            for vote, k in vote_types(y):
                for p in ps:
                    n = votes[y, p][area][k]
                    if n:
                        state.append([y, area, kind_of, vote, p, n, share(n, a["valid"][k])])

    write("elections", ["year", "election_date", "minimum_voting_age", "eligible_voters", "voters", "turnout_percent",
                        "valid_votes", "invalid_votes", "cdu_csu_percent", "spd_percent", "cdu_csu_spd_percent",
                        "votes_without_seats_percent", "parties_with_seats", "seats", "west_berlin_seats", "women_elected"], elections)
    write("party-votes", ["year", "vote", "party", "name_at_election", "votes", "share_percent"], party)
    write("party-seats", ["year", "party", "name_at_election", "seats", "constituency_seats", "list_seats",
                          "seats_without_west_berlin", "women"], seat_rows)
    write("state-turnout", ["year", "area", "area_type", "eligible_voters", "voters", "turnout_percent",
                            "valid_first_votes", "valid_second_votes", "valid_single_votes"], turnout)
    write("state-votes", ["year", "area", "area_type", "vote", "party", "votes", "share_percent"], state)
    write("constituencies", ["year", "constituency_number", "constituency", "state", "eligible_voters", "voters", "turnout_percent",
                             "valid_first_votes", "valid_second_votes", "valid_single_votes"], info)
    write("constituency-votes", ["year", "constituency_number", "vote", "party", "votes"], results)


if __name__ == "__main__":
    main()
