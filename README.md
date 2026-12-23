In 1976 the CDU/CSU and the SPD took 91% of second votes in West Germany. In 2025, in the whole country, they took 45%. Here are the results of all 21 German federal elections since 1949: votes, vote share and seats by party, and turnout, for the whole country, each state and each constituency.

## What stands out

- **The two largest parties of the past now share less than half the vote.** The CDU/CSU and the SPD together fell below 50% for the first time in 2021 and stood at 45% in 2025.
- **Turnout is back above 80%.** It peaked at 91% in 1972, fell to 71% in 2009 and reached 83% in 2025, the highest since 1987.
- **One vote in seven in 2025 went to a party that won no seat.** That is 6.8 million votes. The BSW, on 4.98%, was about 9,500 votes short of the 5% bar. Only 2013 had a larger share, at 16%.
- **More parties win seats than in the 1960s and 1970s.** Four did in every election from 1961 to 1980, counting CDU and CSU as two. Eight did in 2021 and seven in 2025. The most was 11, in 1949.

## Data

- `elections`: one row per election
- `party-votes` and `party-seats`: national votes, shares and seats by party
- `state-turnout` and `state-votes`: the same votes for the 16 states and, from 1990, for West and East
- `constituencies` and `constituency-votes`: turnout and votes by party in each constituency

## Caveats

- **CDU/CSU means two parties added together.** The CSU stands in Bavaria and the CDU in the other states.
- **First and second votes are kept apart.** Since 1953 each person has a first vote for a local candidate and a second for a party. The second decides the share of seats. In 1949 there was one, marked `single`.
- **Until 1987 this is West Germany without West Berlin**, and without Saarland in 1949 and 1953. West Berlin's parliament sent its own members, shown in the seat counts. The East first voted in 1990, when the 5% bar applied separately in East and West.
- **2021 includes the repeat vote** held in parts of Berlin on 11 February 2024.
- **Constituency numbers and borders change.** The same number in two elections is often a different place.
- **Winning a constituency did not always bring a seat in 2025.** Under new rules, 23 of the 299 winners did not enter the Bundestag.
- **Some parties below 5% have seats.** Most won constituencies. In 1949 the bar [applied state by state](https://www.bpb.de/kurz-knapp/hintergrund-aktuell/163866/60-jahre-fuenf-prozent-huerde/), and in 1990 the PDS and the East's Bündnis 90/Grüne passed it in the East alone. The SSW is [exempt](https://www.gesetze-im-internet.de/bwahlg/__4.html), as the party of a national minority.
- **Party names are grouped as the source groups them.** The PDS is listed under Die Linke, and the NPD under HEIMAT, the name it took in 2023. In the national files `name_at_election` gives the name used at the time; the state and constituency files have only the source's name. In 1990 the East's Bündnis 90/Grüne stood apart from the Greens.

## Source and licence

Die Bundeswahlleiterin (Federal Returning Officer), Wiesbaden: [results since 1949](https://www.bundeswahlleiterin.de/dam/jcr/24d8e745-920d-431a-893a-12805bc7ef40/btw_ab49_datenbank_ergebnisse.csv) and [constituency files](https://www.bundeswahlleiterin.de/dam/jcr/ce2d2b6a-f211-4355-8eea-355c98cd4e47/btw_kerg.zip). Licence: [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0), which allows any use with credit. It is not a Creative Commons licence; our CC-BY-4.0 tag is the closest standard label. Data changed: DataHub rearranged the files, translated labels and calculated the percentages.

## Upkeep

Checked and updated monthly by a scheduled job, though the numbers change only when the source adds or corrects an election. The next election is due between 26 January and 25 March 2029.
