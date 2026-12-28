# Projekt 2 — kontrolna točka XLSX sigurnosti, 2026-12-28

## Opseg
Neovisna provjera najnovijeg draft PR-a #37 nakon osvježavanja testova za XLSX formula-injection. Ova bilješka ne mijenja produkcijski CSV/XLSX kod i ne koristi stvarne podatke.

## Provjereno stanje
- PR #37: `research/project2-xlsx-safety-refresh-2026-12-28`, draft, otvoren.
- Bazna grana: `research/project2-data-ingest-2026-12-28`, commit `98c21d4b3de5dd356376cea09b14bfaf4d2fbb97`.
- Head commit pregledan: `ed3f6347d6966e8faa8b44399f419fdb4420f788` (završni evidencijski commit; testni sadržaj naslijeđen iz prethodnog testnog commita na istoj PR grani).
- Izmjene PR-a ograničene su na testnu datoteku i GitHub Actions workflow; produkcijski kod nije promijenjen.
- Workflow run `52205403872` za završni head commit završen je SUCCESS za Python 3.10, 3.11, 3.12, 3.13 i 3.14. Svaka matrica instalirala je openpyxl i izvršila sintetičke pilot testove.
- Testni slučajevi obuhvaćaju formula-prefikse ASCII i full-width znakova, tabulator/CR/LF/početne razmake, tekst u svim tekstualnim stupcima, odsutnost XLSX formula i očuvanje valjanog negativnog iznosa kao numeričke ćelije.

## Neovisna statička provjera
Pregledao sam postojeći `other_income_csv_pilot_demo.py` i novi testni diff:
- Izvorni CSV ostaje neizmijenjen.
- Nepouzdana tekstualna polja u XLSX-u eksplicitno se pohranjuju kao tekst.
- Iznosi se pretvaraju u numeričke ćelije samo za redove sa statusom OK; označeni iznosi ostaju tekst.
- Sažetak se računa samo iz redova bez oznaka problema.
- Negativan iznos koji je valjan broj ne smije se neutralizirati kao formula.

Ovo je statička revizija i pregled CI statusa; nije lokalno izvršavanje testa niti Excel/LibreOffice round-trip test.

## Ograničenja koja ostaju
- Kanonski CSV je strojno čitljiv izlaz, ali nije proglašen sigurnim za izravno otvaranje u Excelu/LibreOfficeu.
- XLSX formula-safety testovi u CI-ju ne dokazuju ponašanje stvarnih uredskih aplikacija nakon otvaranja, spremanja i ponovnog otvaranja.
- PR #37 ostaje Draft; ne spajati ga automatski.
- Stariji PR #36 ostaje netaknut; #37 je osvježena grana i sada ima uspješan CI.
- Nema klijentskih podataka, kontakata, poslovne isporuke ni prihoda.

## Sljedeći korak
Zasebno testirati sintetički XLSX u Excelu i/ili LibreOfficeu kroz otvaranje, spremanje i ponovno otvaranje. CSV ostaje s upozorenjem dok se ne definira politika neutralizacije koja čuva dokaz izvornog teksta i prođe vlastite regresije. Ne koristiti Binance Vision podatke ili izvedenice u ovom podprojektu.

**Status:** testni sloj PR-a #37 prošao je CI na pet Python verzija; CSV spreadsheet-safety i stvarni uredski round-trip ostaju NEPROVJERENI.