# Projekt 2 — CSV formula-injection acceptance test plan
Datum: 2026-12-28
Grana: `research/project2-evidence-and-other-income-2026-12-27`
Vrsta: sigurnosni testni plan i odluka o formatu; bez promjene izvršnog koda.
Status: otvorena kontrolna točka prije bilo kakve isporuke CSV datoteke korisniku.

## 1. Novi dokaz i što iz njega slijedi

Pregledana je aktualna OWASP dokumentacija za CSV Injection / Formula Injection:
- https://community.owasp.org/attacks/CSV_Injection
- https://owasp.github.io/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/07-Injection/21-CSV_Injection
- https://cwe.mitre.org/data/definitions/1236.html

OWASP potvrđuje:
- Excel/Calc mogu protumačiti nepouzdanu ćeliju kao formulu, a rizik se ostvaruje pri otvaranju datoteke.
- Rizični početci uključuju `=`, `+`, `-`, `@`, tabulator, CR, LF i u nekim okruženjima njihove full-width Unicode varijante.
- Napadač može koristiti navodnike i separatore da zatvori jednu ćeliju i započne novu s formulom; nije dovoljno pregledati samo prvi znak cijelog izvornog polja.
- Uobičajeno stavljanje apostrofa i navodnika nije pouzdana univerzalna zaštita nakon što se CSV u Excelu spremi i ponovno otvori.
- Tabulator ispred formula-prefiksa unutar navodnicima omeđene ćelije opisan je kao opaženo Excel-otpornije ponašanje, ali tabulator ostaje dio podataka i može pokvariti strojni uvoz.
- Ne postoji univerzalna CSV sanitizacija sigurna za sve proračunske programe i sve daljnje potrošače.

## 2. Odluka za trenutačni pilot

1. Ne proglašavati postojeći CSV izlaz sigurnim za izravno otvaranje u Excelu ili LibreOfficeu kada sadrži nepouzdana tekstualna polja.
2. CSV ostaje strojno čitljiv izlaz s izvornim tekstualnim vrijednostima; mora biti jasno označen kao takav i ne smije se automatski otvarati u proračunskoj tablici.
3. Za ljudski pregled koristiti XLSX izvoz. Tekstualna polja moraju ostati tekstualne ćelije; samo eksplicitno validirani numerički iznosi smiju biti numeričke ćelije.
4. Ne dodavati tiho tabulator/apostrof u postojeći CSV jer bi to mijenjalo sadržaj, utjecalo na strojni uvoz i narušilo sljedivost.
5. Ako se kasnije zatraži CSV namijenjen izravnom otvaranju u Excelu, izraditi zaseban, jasno imenovan spreadsheet-safe izvoz uz očuvanje izvornog kanonskog CSV-a i zasebno testirati Excel i LibreOffice. Ne tvrditi univerzalnu sigurnost.

## 3. Obvezni testni slučajevi prije isporuke

Testirati svaku tekstualnu kolonu, ne samo opis. Ulazi moraju uključiti:
- `=1+1`, `+1+1`, `-1+1`, `@SUM(1,1)`;
- početni tabulator, CR, LF i kombinacije kontrolnih znakova;
- full-width `＝`, `＋`, `－`, `＠`;
- vodeće razmake pa formula-prefiks;
- ugrađene navodnike, zareze i točka-zarez koji pokušavaju započeti novu ćeliju;
- tekst nalik `=HYPERLINK(...)` i vrijednosti koje pokušavaju izaći iz navodnicima omeđenog polja.

Za XLSX:
- otvoriti radnu knjigu s formulama uključenima (ne `data_only`);
- provjeriti da svaka nepouzdana tekstualna ćelija ima tip string i da nema formula tipa;
- provjeriti da samo validirani iznosi i sažeci imaju numerički tip;
- provjeriti da su nevaljani iznosi i izvorni tekst sačuvani kao tekst;
- ponovno učitati spremljeni XLSX i ponoviti provjere.

Za CSV:
- provjeriti sirove bajtove i parsiranu strukturu ćelija nakon izvoza;
- provjeriti da navodnici/separatori ne mogu stvoriti dodatnu ćeliju;
- u zasebnom izoliranom testu otvoriti CSV u Excelu i LibreOfficeu, zatim spremiti i ponovno otvoriti te provjeriti da se formula ne aktivira;
- ako nema pristupa tim aplikacijama, taj dio označiti NEPROVJERENO, ne pretpostavljati prolaz.

## 4. Kriteriji prihvata

- Izvorna datoteka ostaje neizmijenjena.
- Svaka transformacija je eksplicitna, dokumentirana i reverzibilna ili je jasno označeno da nije reverzibilna.
- Nema formule u XLSX tekstualnim poljima.
- CSV se ne predstavlja kao spreadsheet-safe bez provjere u ciljanim aplikacijama, uključujući spremanje i ponovno otvaranje.
- Testni izvori su isključivo sintetički; bez stvarnih klijentskih podataka.
- Neuspješan ili nedostupan test dobiva status NEPROVJERENO / ODBIJENO, nikad VERIFIED.

## 5. Trenutačno stanje i sljedeći korak

- Statički pregled izvornog koda ranije je utvrdio da se CSV tekstualne vrijednosti zapisuju bez neutralizacije formula-prefiksa.
- Postojeći XLSX test potvrđuje da opis koji počinje s `=HYPERLINK(...)` ostaje tekst, ali ne pokriva cijeli skup prefiksa, kontrolnih znakova, separatora ni ponašanje nakon spremanja i ponovnog otvaranja u Excelu/LibreOfficeu.
- Ovaj dokument ne mijenja izvršni kod i ne tvrdi da je CSV rizik otklonjen.
- Sljedeći tehnički korak: proširiti sintetičke regresijske testove za sve gore navedene slučajeve, a zatim ih izvršiti u izoliranom Python okruženju. Aplikacijske testove Excel/LibreOffice provesti zasebno; bez njih CSV spreadsheet-safety ostaje NEPROVJERENO.

## 6. Granica projekta

Projekt 2 ostaje PAPER-only za kripto istraživanje. Ovaj CSV/XLSX pilot pripada odvojenom podprojektu Ostali načini zarade i ne koristi Binance Vision podatke ili izvedenice. Nema kontaktiranja poslovnih subjekata, obrade klijentskih podataka, objave ponude ni prihoda u ovoj kontrolnoj točki.
