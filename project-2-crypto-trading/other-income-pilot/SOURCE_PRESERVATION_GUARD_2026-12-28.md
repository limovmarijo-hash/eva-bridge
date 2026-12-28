# Projekt 2 — CSV pilot: zaštita izvornog ulaza

Datum: 2026-12-28
Grana: `research/project2-csv-header-formula-guard-2026-12-28`
PR #39: Draft, nije spojen
Vrsta: sintetički pilot; bez stvarnih klijentskih podataka.

## Pronađeni problem

Pregled `clean_csv_pilot.py` otkrio je da bi se izvorna datoteka mogla prepisati ako se zove `cleaned.csv`, `issues.csv` ili `summary.json), a izlazni direktorij je isti direktorij. To bi prekršilo temeljno obećanje pilota da izvor ostaje neizmijenjen.

## Izvedena zaštita

Prije čitanja i obrade ulaza skripta sada provjerava sva tri izlazna odredišta:
- odbija identičnu kanonsku putanju;
- odbija simboličku poveznicu koja vodi na izvor;
- odbija hard-link alias istog izvornog objekta;
- pri pogrešci provjere putanje zaustavlja se prije pisanja.

Dodane su regresijske provjere za sva tri moguća imena izlaza, simboličku poveznicu i hard-link alias; nakon svakog odbijanja test potvrđuje da su izvorni bajtovi nepromijenjeni. Dodatno su testirana zaglavlja s vodećim razmacima, tabulatorom, CR/LF, BOM-om i full-width formula-prefiksima. README dokumentira zaštitu.

## Verifikacija

- Code/test head: `6a9670f3c51ea855f1e9c0ab098cc226f319abdb`
- GitHub Actions run: `52217987815`
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: PASS (5/5).
- CI je pokrenut na točnom code/test headu.
- Naknadna dokumentacija ne mijenja izvršni kod.

## Ograničenja

- Pilot i dalje koristi samo sintetičke podatke.
- Nije odobren za stvarne klijentske podatke niti je produkcijski proces knjigovodstva.
- Excel/LibreOffice test otvaranja, spremanja i ponovnog otvaranja nije proveden; CSV spreadsheet-safety zato ostaje NEPROVJERENO.
- Pravna/porezna podobnost, GDPR uloge, sigurnost, zadržavanje i brisanje podataka ostaju zasebni preduvjeti.
- Nema plaćenih servisa, pretplata ni stvarnih financijskih aktivnosti.

## Sljedeći kontrolirani korak

Prije bilo kakve isporuke odraditi zasebni Excel/LibreOffice open-save-reopen test u izoliranom okruženju. Do tada zadržati samo sintetičku demonstraciju i ne tvrditi univerzalnu sigurnost CSV-a.
