# Provenance

Retrieved 2026-12-23 with the User-Agent `DataHub (+https://datahub.io)`. Both files are linked from https://www.bundeswahlleiterin.de/bundestagswahlen/1949.html, where the build script looks up their addresses.

| File | Address | sha256 |
|---|---|---|
| btw_ab49_datenbank_ergebnisse.csv | https://www.bundeswahlleiterin.de/dam/jcr/24d8e745-920d-431a-893a-12805bc7ef40/btw_ab49_datenbank_ergebnisse.csv | 9efffc24b559679ade291d8da63462e5523b43ac62064e759737c3ae01418484 |
| btw_kerg.zip | https://www.bundeswahlleiterin.de/dam/jcr/ce2d2b6a-f211-4355-8eea-355c98cd4e47/btw_kerg.zip | 02e7077f9358c9ef408741ee5d17123a43c28ea766b26a7ab338c08fcaeb7512 |

robots.txt: none (the address returns 404). The site has no consent pop-up and says it sets no cookies.

## Terms

- First lines of btw_ab49_datenbank_ergebnisse.csv: "(c) Die Bundeswahlleiterin, Statistisches Bundesamt (Destatis), 2026" and "Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0)".
- btw_kerg.zip: the 2025 file and the kerg2 files for 2017, 2021 and 2025 carry the same licence line. The other files carry a copyright line or none. The site's legal notice covers them: "Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellennachweis gestattet", for commercial and non-commercial use, with changes marked (https://www.bundeswahlleiterin.de/info/impressum.html).

## Left out

- Seats by state: for 2021 the state columns in the source add up to 736, the number before the repeat vote in Berlin, while its national total is 735.
- btw2021_kerg.csv (the count before the repeat vote): the build uses btw2021-w_kerg.csv, which includes it.

## Checked

Votes and seats for all parties match the tables on the source's web pages for each election from 1949 to 2009, except that the page for 1957 gives the FDP 44 seats where the file gives the FDP 43 and FDV (one West Berlin member) 1. The build also checks that constituencies add up to states, and states to the national total, for each party and election.
