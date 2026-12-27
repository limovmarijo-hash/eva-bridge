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

## Sljedeći tehnički zadatak
Izraditi sintetički CSV s namjerno ubačenim duplikatom, praznim iznosom i neispravnim datumom; zatim napraviti očišćeni XLSX/CSV i kontrolni sažetak. Svaki rezultat mora biti moguće reproducirati iz istog ulaza, bez ručnog prepravljanja brojki.
