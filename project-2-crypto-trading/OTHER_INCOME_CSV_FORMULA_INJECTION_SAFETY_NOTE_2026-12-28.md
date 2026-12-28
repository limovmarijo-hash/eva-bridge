# Projekt 2 — sigurnosna napomena za CSV izlaz i formule u tablicama

Datum: 2026-12-28
Grana: research/project2-evidence-and-other-income-2026-12-27
Vrsta: pregled koda i operativna sigurnosna napomena; bez promjene izvršnog koda.

## Nalaz

Pregledani su:
- `other_income_csv_pilot_demo.py`
- `test_other_income_csv_pilot_demo.py`
- `OTHER_INCOME_SERVICE_PILOT_EXCEL_CSV_2026-12-27.md`
- `OTHER_INCOME_PILOT_DELIVERY_SOP_AND_DATA_MINIMIZATION_2026-12-27.md`

XLSX izvoz izričito pohranjuje tekstualna polja kao tekstualne ćelije. Postojeći regresijski test provjerava da opis koji počinje formulom `=HYPERLINK(...)` ostaje tekst, a ne formula, u XLSX-u.

CSV nema tipove ćelija. Funkcija koja piše očišćeni CSV trenutačno zapisuje tekstualne vrijednosti bez neutralizacije formula-prefiksa. Ako se takav CSV otvori u proračunskoj tablici, aplikacija može protumačiti tekst koji počinje znakovima kao što su `=`, `+`, `-` ili `@` kao formulu. To je poznata klasa rizika CSV/formula injection.

## Odluka za pilot

1. Ne predstavljati CSV izlaz kao siguran za izravno otvaranje u Excelu ili drugoj proračunskoj tablici kada izvor sadrži nepouzdana tekstualna polja.
2. Za ljudski pregled u Excelu koristiti XLSX izvoz, uz postojeću provjeru tekstualnih ćelija.
3. CSV koristiti kao strojno čitljiv podatkovni izlaz samo uz jasno upozorenje i bez automatskog otvaranja u proračunskoj tablici.
4. Prije isporuke stvarnom klijentu dodati i testirati eksplicitnu politiku neutralizacije formula-prefiksa za CSV, uz očuvanje izvornog teksta u odvojenom kontroliranom zapisu ili uz jasno dokumentiranu transformaciju.
5. Ne mijenjati postojeću CSV jezgru samo radi brzog zaobilaženja: prvo definirati kako će se očuvati dokaz izvornog sadržaja, kako će se označiti transformacija i kako će se testirati kompatibilnost u Excelu/LibreOfficeu.

## Granica dokaza

Ovo je statički nalaz iz pregleda izvornog koda i testova, ne rezultat pokretanja Excela/LibreOfficea. Nije izvršena izmjena koda, nisu obrađeni klijentski podaci i nije promijenjen postojeći pilot. Prethodno zabilježeni izolirani prolaz 6/6 testova odnosi se na postojeći testni skup; ne pokriva sigurnost CSV-a od formula injectiona.

## Sljedeći korak

Prije bilo kakve stvarne isporuke dodati ciljane regresijske testove za CSV tekstualna polja s prefiksima `=`, `+`, `-`, `@`, tabulatorom i početnim razmacima, te odabrati i dokumentirati sigurnu reprezentaciju koja ne gubi sljedivost izvornog teksta. Zatim provjeriti izlaz u neovisnom čitaču i u Excel-kompatibilnoj aplikaciji.


## Isolated CSV pilot implementation — 2026-12-28

The existing XLSX/CSV demonstration core was not modified. A separate standard-library CSV pilot module was added under `other-income-pilot/` with an explicit apostrophe-neutralization layer for spreadsheet-facing output, original-field SHA-256 logging, and five regression tests.

Local Bridge task `d3f26e0a9c174dc7a2a3a96f3a5b7c8d` passed all five tests and confirmed four risky cells were neutralized in a synthetic formula-payload file. The machine has neither LibreOffice nor a registered Excel COM class, so actual spreadsheet-application import behavior remains unverified. Do not treat the mitigation as a universal guarantee or process real client files yet.
