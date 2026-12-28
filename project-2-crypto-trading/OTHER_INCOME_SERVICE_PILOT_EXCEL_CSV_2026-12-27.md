# Pilot ponuda — sređivanje Excel/CSV evidencije
Datum izrade: 2026-12-27
Status: interni nacrt za provjeru potražnje; nije objavljen i ne predstavlja prihvaćanje narudžbi.

## Hipoteza
Mali obrti i lokalne uslužne tvrtke povremeno imaju izvoz prodaje ili troškova u Excel/CSV obliku koji je neuredan, dupliciran ili težak za pregled. Mogli bi platiti za jasno ograničen rezultat: očišćenu tablicu i jednostavan mjesečni pregled.

Ovo je hipoteza za provjeru, ne potvrđena tržišna potražnja.

## Ponuda u jednoj rečenici
„Od vaše Excel/CSV evidencije napravim urednu, preglednu tablicu i jednostavan sažetak po mjesecima i kategorijama — bez promjene vašeg izvornog dokumenta.”

## Ciljni prvi kupac
Mali lokalni pružatelj usluga ili trgovina koja već koristi Excel/CSV, ali nema vremena redovito čistiti i sažimati podatke. Ne ciljati velike sustave, složene računovodstvene procese ni klijente koji traže integracije.

## Točno definirani pilot-opseg
Ulaz:
- jedna CSV ili XLSX datoteka;
- najviše jedan jasno definiran skup evidencija;
- podaci bez nepotrebnih osobnih podataka kupaca.

Izlaz:
1. kopija očišćene tablice s dosljednim datumima, nazivima stupaca i formatima;
2. označeni duplikati, prazna polja i očite nelogičnosti — bez samovoljnog izmišljanja ili popravljanja nepoznatih vrijednosti;
3. jednostavan sažetak: broj zapisa, ukupni iznosi ako postoje, mjesečni zbrojevi i raspodjela po jednoj odabranoj kategoriji;
4. kratka napomena o svim pretpostavkama i neriješenim stavkama.

Prihvat isporuke: klijent može otvoriti datoteku u uobičajenom Excelu ili kompatibilnom programu; sažeci se mogu ručno provjeriti prema očišćenim redovima.

## Izričita isključenja
- Nije knjigovodstvo, porezni obračun, revizija ni financijski savjet.
- Nisu uključeni bankovni pristupi, lozinke, API ključevi ni spajanje na poslovne račune.
- Nema automatskog slanja poruka, pristupa tuđim sustavima ni trajnog hostinga.
- Nema jamstva da su izvorni podaci točni; nepoznate vrijednosti ostaju označene.
- Ne prihvaćati osjetljive ili nepotrebne osobne podatke. Prije stvarne obrade tuđih podataka treba utvrditi zakonitu osnovu, ugovorene uloge i potrebne mjere zaštite.

## Demonstracijski primjer
Koristiti isključivo sintetičke podatke. Primjer stupaca:
`datum, oznaka_naloga, kategorija, opis, iznos_eur`

Primjer kontrola:
- neispravan ili neprepoznatljiv datum → označiti za provjeru;
- ponovljena oznaka naloga → označiti kao mogući duplikat, ne brisati automatski;
- prazan iznos → označiti, ne pretvoriti u nulu;
- mjesečni zbroj → izračunati samo iz valjanih numeričkih iznosa i prikazati broj uključenih redova.

## Cijena i ekonomika
Ne postavljati cijenu napamet. Prvo napraviti sintetički demonstracijski primjer i izmjeriti stvarno vrijeme izrade. Zatim provjeriti razumije li ciljna skupina rezultat i smatra li ga korisnim. Tek nakon toga testirati jednu fiksnu pilot-cijenu koja pokriva očekivano vrijeme, eventualne naknade i dorade. Bilježiti neto prihod po stvarno utrošenom satu; ne računati upite ili pohvale kao prihod.

## Besplatna provjera potražnje — bez objave i bez troška
1. Napraviti jedan demonstracijski ulaz i izlaz sa sintetičkim podacima.
2. Pripremiti kratki opis ponude i sliku/tablicu prije-poslije.
3. Razgovarati s malim brojem poznatih ili javno dostupnih poslovnih kontakata samo uz dopušten i primjeren način kontakta; bez masovnih poruka.
4. Postaviti neutralno pitanje o problemu, ne tražiti osobne ili poslovno povjerljive datoteke.
5. Zabilježiti broj razgovora, stvarno postojeće probleme, zahtjeve za ponudom i razloge odbijanja.
6. Ne otvarati plaćene platforme, oglase, pretplate ili kupnje alata prije dokaza potražnje i provjere pravnog/poreznog puta.

## Mjerila odluke
Nastaviti samo ako nekoliko razgovora potvrdi isti konkretan problem i barem jedan sugovornik zatraži detaljnu ponudu. Prije prihvaćanja plaćanja provjeriti odgovarajući oblik registracije, porezne obveze, doprinose, izdavanje računa i pravila zaštite podataka u Hrvatskoj. Ako nema potvrđene potrebe, promijeniti nišu ili obustaviti ovu hipotezu.

## Tehnički demo — stanje 2026-12-27
- Dodan je `other_income_csv_pilot_demo.py`: iz istog determinističkog sintetičkog skupa izrađuje ulazni CSV, očišćenu kopiju i mjesečni CSV sažetak.
- Namjerno su uključeni mogući duplikat, prazan iznos i neispravan datum. Takvi redovi ostaju u očišćenom izlazu s oznakom za provjeru; ne brišu se niti se nepoznate vrijednosti popunjavaju.
- Mjesečni sažetak uključuje samo redove bez oznaka za provjeru, uz broj uključenih redova i zbroj. To je konzervativno pravilo demonstracije, ne knjigovodstvena obrada.
- Dodan je `test_other_income_csv_pilot_demo.py` s četiri testa: označavanje anomalija, neizmijenjenost izvora, odbijanje neočekivane sheme i prazan ulaz.
- Oba datoteke ponovno su dohvaćene s grane i potvrđeni su njihovi Git blob SHA-ovi. Izvršavanje testova nije potvrđeno: dostupno izvršno okruženje nije moglo razriješiti `raw.githubusercontent.com`, a za ovaj repozitorij nije pronađen push CI run za taj commit. Stoga se testovi vode kao napisani, ali neizvršeni.
- XLSX izlaz još nije implementiran; trenutna verzija je CSV-only. Nije korištena stvarna korisnička ili klijentska datoteka, nije kontaktiran nijedan poslovni subjekt i nije ostvarena zarada.

Sljedeći tehnički korak: izvršiti testove u pouzdanom Python okruženju, zatim po potrebi dodati XLSX izvoz tek nakon potvrde ponašanja CSV jezgre.


## Dodatna kontrola kvalitete CSV demonstracije — 27.12.2026.

Tijekom pregleda implementacije otkriven je rizik lažnog označavanja duplikata: više stavki može legitimno dijeliti istu oznaku naloga. Pravilo je zato suženo tako da se kao mogući duplikat označava ponovljeni normalizirani puni red (datum, oznaka naloga, kategorija, opis i iznos), a ne samo ponovljena oznaka naloga.

Time se čuva više različitih stavki istog naloga, dok se identičan ponovljeni red izdvaja za provjeru i ne ulazi drugi put u sažetak. Četiri fokusirane izolirane provjere logike prošle su: identičan duplikat i legitimna druga stavka istog naloga, prazan ulaz, odbijanje neočekivane sheme te nepromijenjenost izvorne datoteke. To je provjera logike u izoliranom testnom okruženju; nije tvrdnja da je cijeli repozitorijski testni paket pokrenut.

Promjena koda i testa:
- `937e45d2bd758e1b281bee242a12a610ef7a9f16` — ispravak prepoznavanja duplikata;
- `722cd03059fdd7a8a3233a04fef2c67638e4fcae` — regresijski test višestavčanog naloga.


## Izvršena izolirana provjera testova — 27.12.2026.

Nakon dohvaćanja aktualnih datoteka iz grane, testni paket je pokrenut u zasebnom privremenom Python okruženju (ne na korisnikovu Windows računalu):
- 5/5 testova prošlo;
- obuhvaćeni su sintetički demo, duplikat nasuprot legitimnoj drugoj stavci istog naloga, neizmijenjenost izvora, odbijanje neočekivane sheme, prazan ulaz te novi slučaj iznosa s dijelom centa;
- rezultat: OK, bez korištenja stvarnih klijentskih podataka.

Tijekom pregleda otkriven je rizik tihog zaokruživanja iznosa s više od dvije značajne decimale. Implementacija je dopunjena tako da se takav iznos označi za ručnu provjeru i sačuva u izvornom tekstualnom obliku, umjesto da se uključi u zbroj nakon zaokruživanja.

Git potvrde na istraživačkoj grani:
- 36e5555a8152cc783a5938c5c958382f98143719 — odbijanje tihog zaokruživanja iznosa;
- 740fea755ba9354b170d1d4d2fc4f8e42b2d6b89 — regresijski test za iznos 1.005 EUR.

Ograničenje: ovo je prolaz izoliranog testnog paketa nad dohvaćenim sadržajem grane, a ne provjera na lokalnom Windows računalu, niti puni test svih projekata. XLSX izvoz i stvarni rad s klijentskim datotekama još nisu implementirani/provedeni. Sljedeći korak ostaje zasebno planiranje XLSX podrške uz očuvanje CSV ponašanja; prije stvarne naplate i dalje vrijede sve pravne i operativne kontrolne točke iz zasebnog dokumenta.


## Neobavezni XLSX izvještaj — 27.12.2026.

Nakon što je CSV jezgra prošla izolirane testove, dodan je neobavezni Excel izvoz:
- dvije radne tablice: Ocisceno i Sazetak;
- zaglavlja, zamrznuti prvi red, filtri i prilagođene širine stupaca;
- samo validirani iznosi i sažeci pretvaraju se u numeričke ćelije; iznosi označeni za provjeru ostaju tekst;
- tekst iz izvora izričito se zapisuje kao tekstualna ćelija, uključujući vrijednosti koje počinju znakom jednakosti, kako se ne bi izvršavale kao formule;
- XLSX je neobavezna CLI mogućnost i zahtijeva besplatni Python paket openpyxl; CSV postupak ostaje osnovni i ne zahtijeva taj paket.

Izolirana provjera aktualnog koda i testova u privremenom Python okruženju: 6/6 testova prošlo, uključujući provjeru da tekst nalik Excel formuli ostaje tekst, valjani iznos postaje numerička ćelija, a iznos s dijelom centa ostaje tekst za ručnu provjeru. To nije lokalni test na korisnikovu računalu. XLSX izvoz još nije validiran s različitim verzijama Excela/LibreOffice niti sa stvarnim klijentskim datotekama.


Dodatna provjera naredbenog retka: CLI je pokrenut s opcijom --xlsx-output u zasebnom privremenom direktoriju. Proces je završio s kodom 0 i stvorio XLSX datoteku (6.188 bajtova); ulazni skup bio je isključivo sintetički. Ovo potvrđuje osnovni CLI put u ovom izoliranom okruženju, ne lokalnu instalaciju korisnika.


## Prototype boundary — 2026-12-28

The first technical demonstrator is deliberately narrower than the future offer:
- CSV input only (semicolon delimiter by default); XLSX import/export is not implemented or advertised yet.
- Standard-library Python only; no paid service, subscription, API key, or external data transfer.
- Synthetic sample data only; no real client files or personal data.
- Original rows and values are preserved; duplicate IDs are flagged, not deleted; invalid dates/amounts remain visible and are not guessed.
- Monthly/category totals include only rows with both valid dates and valid amounts.
- The demonstrator is not bookkeeping, tax advice, audit, or a production-ready client-data processor.

The next acceptance gate is a local Bridge run of the unit tests and synthetic sample, followed by verification of the generated CSV/JSON outputs. Only after that should the offer be considered technically demonstrated; demand and Croatian legal/tax readiness remain separate gates.


## Local synthetic CSV test result — 2026-12-28

The standard-library CSV demonstrator and its tests were fetched from this research branch and executed through the user's local EVA Bridge staging environment.

- Bridge task: `91e8f74c6b6d4a0f8a5c1e2d3f4b6071`
- Result: `status=success`, `exit_code=0`, duration 2.388 seconds.
- Unit tests: 3/3 passed.
- Synthetic input rows: 9; cleaned output rows: 9 (none deleted).
- Issues reported: 4 (one duplicate ID, one invalid date, one blank date, one blank amount).
- All valid amount values: €1,522.81; monthly total using only rows with both valid date and amount: €1,487.81.
- Output directory: `%LOCALAPPDATA%\EVA\Project2-OtherIncome-Pilot-2026-12-28\output`.

This verifies the small CSV CLI path and its stated synthetic rules in the local Python 3.14 environment. It does not replace the earlier independently verified XLSX demonstration, add XLSX support to this CLI, establish demand, or make the service ready for real customer data. No outreach or paid work occurred.


## CSV formula-injection safety gate — 2026-12-28 update

A prior static review identified that raw CSV text fields can be interpreted as spreadsheet formulas when opened in Excel-compatible software. The first local CSV run therefore remains a functional test only, not a safe-delivery acceptance.

The v2 pilot code now:
- prefixes spreadsheet-facing untrusted text beginning with `=`, `+`, `-`, or `@` after leading whitespace, or beginning with tab/CR/LF;
- leaves successfully parsed dates and numeric amounts unchanged;
- records which output fields were neutralized;
- includes a SHA-256 for the original value in the issue log and a SHA-256 for the untouched source file;
- adds regression tests for formula prefixes, leading whitespace, tab/CR, and valid negative numeric amounts.

The updated code has been committed to this research branch. A fresh local Bridge run in a separate v2 staging directory is queued as task `91e8f74c6b6d4a0f8a5c1e2d3f4b6072`. Until that run passes and the output is checked in an Excel-compatible application, do not claim the CSV export is verified safe for spreadsheet use or use real customer data.


## Narrower customer-segment hypothesis — seasonal boat rental

The adjacent public prospect screen suggests testing the generic cleanup component with small seasonal boat-rental operators rather than assuming a large property manager needs another reporting tool. A bounded, non-accounting deliverable could summarize an anonymised booking export into booked days per vessel, monthly utilisation counts, booking-channel counts and cancellations.

The input should contain only pseudonymous booking reference, vessel code, date range, channel and booking status. Exclude guest names/contact details, ID documents, payment/deposit records, bank data, tax data and booking-account credentials. Do not calculate occupancy percentage unless the operator supplies a reliable vessel-availability calendar/denominator.

Public booking forms and WhatsApp channels are only workflow signals; they do not prove manual spreadsheets or willingness to pay. Heros Plus is deprioritised because its public offer already advertises owner reporting and a booking platform. The nautical segment remains a hypothesis requiring an authorised problem interview; no business has been contacted.


### Pinned-commit v2 test result — 2026-12-28

The exact-commit run completed successfully through the local Bridge:
- Task: `d3f26e0a9c174dc7a2a3a96f3a5b7c8d`
- Exit code: 0; duration 2.604 seconds.
- Unit tests: **5/5 passed**.
- Nine synthetic rows preserved; four data-quality issues reported; monthly total €1,487.81.
- A separate formula-payload CSV neutralized four risky cells (`@REF`, `=HYPERLINK`, leading-whitespace formula text, and an invalid formula-like amount). The issue log also records the original field hash and neutralization flag.
- LibreOffice was not installed in the checked environment.

This verifies the Python neutralization logic and the generated CSV contents, but not yet actual Excel/LibreOffice import behavior. A separate read-only Excel COM check is queued as task `ea665f203d755d8996007889601cd9fc`. No real customer data has been used.


### Spreadsheet application check — 2026-12-28

The read-only Excel COM check (`ea665f203d755d8996007889601cd9fc`) returned `Class not registered`; LibreOffice was also not installed. Therefore the output was **not** opened in an actual Excel-compatible application on this machine. The code-level neutralization tests passed, but application-level compatibility remains unverified. Keep the CSV pilot restricted to synthetic data until a compatible spreadsheet application can be used for a controlled import test.


### Additional neutralization hardening — 2026-12-28

The neutralization detector was extended to include non-breaking spaces and a leading UTF-8 BOM before formula prefixes. Regression cases for both were added. Fresh pinned-commit Bridge task `8ba6dcc3978c6149a971d48f847fd700` completed with exit code 0: all five tests passed again, the nine-row synthetic sample remained unchanged, and the generated summary policy now accurately documents NBSP/BOM handling. This is still code-level verification only; the Excel/LibreOffice application-level gate remains open.
