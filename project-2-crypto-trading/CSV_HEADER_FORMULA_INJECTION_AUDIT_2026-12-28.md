# Projekt 2 — dodatni audit CSV zaglavlja i formula-injection rizika

Datum: 2026-12-28 (Europe/Zagreb)
Grana: `research/project2-csv-header-neutralization-audit-2026-12-28`
Vrsta: read-only statički pregled; bez promjene izvršnog koda, bez lokalne instalacije i bez stvarnih podataka.

## Opseg i provenijencija

Pregledana je izolirana implementacija:
- `project-2-crypto-trading/other-income-pilot/clean_csv_pilot.py`
  - blob SHA-256 identifikator Git objekta: `b7c58c55996da89bf67ac2973b8c843bed77eb89`
- `project-2-crypto-trading/other-income-pilot/test_clean_csv_pilot.py`
  - blob SHA: `9aff26e7ee4791c67c91e15e495c55c320563e69`

To je zaseban pilot modul. Ne smije se miješati s ranijim `other_income_csv_pilot_demo.py`, koji ima drugi blob i drukčiju CSV/XLSX putanju.

## Nalaz

Funkcija `neutralize_for_spreadsheet()` primjenjuje apostrof na nepouzdane vrijednosti ćelija koje počinju s `=`, `+`, `-`, `@` nakon određenih početnih razmaka/kontrolnih znakova ili izravno s tab/CR/LF.

Međutim, `clean_csv()`:
1. čita `reader.fieldnames` u `headers`;
2. provjerava duplikate, obvezna polja i kolizije rezerviranih izlaznih naziva;
3. dopušta dodatne stupce;
4. poziva `_write_csv(cleaned_path, list(headers) + list(OUTPUT_FIELDS), cleaned_rows)`.

U `_write_csv()` poziv `writer.writeheader()` zapisuje nazive stupaca izravno. Na zaglavlja se ne primjenjuje `neutralize_for_spreadsheet()`.

Zato dodatni naziv stupca poput `=1+1`, `+SUM(A1:A2)`, `@cmd` ili naziv s početnim razmacima pa formulom može proći provjeru obveznih polja i biti zapisan neizmijenjen u prvom retku izlaznog `cleaned.csv`.

Ovo je statički dokaz nedostatka u putanji zapisivanja. Nije izvršen Excel/LibreOffice import i ne tvrdimo da je ponašanje u određenoj aplikaciji praktično reproducirano.

## Preporučeni izolirani ispravak

- Zadržati izvorne nazive stupaca za parsiranje i pristup podacima.
- Neutralizirati samo njihove prikazane vrijednosti u zaglavlju spreadsheet-facing CSV-a; ne mijenjati izvorni ulaz.
- Osigurati da transformirana zaglavlja ostanu pravilno poravnata s izvornim ključevima redaka.
- Dodati eksplicitnu sljedivost: SHA-256 izvornog ulaznog sadržaja te evidenciju izvornih i prikazanih naziva stupaca ili njihovih hash-eva.
- Ne mijenjati kanonski CSV/XLSX demo ni postojeću granu `main`.

## Obvezni regresijski testovi prije prihvaćanja

1. Dodatni stupci s nazivima koji počinju s `=`, `+`, `-`, `@`.
2. Formula nakon običnih razmaka, NBSP-a i BOM-a.
3. Početni tab, CR i LF.
4. Više dodatnih stupaca, kako bi se dokazalo da mapiranje redaka ostaje poravnato.
5. Obični nazivi stupaca ostaju nepromijenjeni.
6. Obvezni nazivi stupaca i dalje se validiraju prema izvornim, neprepravljenim imenima.
7. Izvorna datoteka ostaje bajtno nepromijenjena, a SHA-256 odgovara ulaznim bajtovima.
8. Postojećih pet testova ostaje zeleno; zatim provjera u Excelu/LibreOfficeu ako je aplikacija dostupna.

## Status i granice

- Potvrđeno: izvorni kod ne neutralizira zaglavlja izlaznog CSV-a.
- Potvrđeno: dodatna zaglavlja nisu odbijena ako ne kolidiraju s rezerviranim izlaznim poljima.
- Nije provedeno: izmjena koda, izvršavanje regresijskih testova, Excel/LibreOffice round-trip.
- Nije promijenjeno: `main`, postojeći pilot, izvorni podaci, lokalni Bridge, Windows zadaci ili bilo koja stabilna funkcionalnost.

Do prolaska navedenih testova CSV pilot se ne smije opisivati kao potpuno zaštićen od formula-injection rizika niti koristiti za stvarne klijentske datoteke.
