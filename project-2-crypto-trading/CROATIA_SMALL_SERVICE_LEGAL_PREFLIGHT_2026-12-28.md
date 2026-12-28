# Projekt 2 — pravni i porezni preduvjeti za mali uslužni pilot u Hrvatskoj

Datum provjere: 2026-12-28
Radna grana: `research/project2-croatia-income-legal-preflight-2026-12-28`
Status: istraživačka bilješka iz javnih službenih/strukovnih izvora; nije pravno ni porezno mišljenje i ne odobrava početak naplate.

## Svrha

Prije bilo kakve naplate za pilot sređivanja Excel/CSV evidencija potrebno je razlikovati:
1. povremeni primitak koji se eventualno može zakonito tretirati kao drugi dohodak;
2. samostalnu i trajnu tržišnu uslužnu djelatnost koja po svojoj naravi može zahtijevati registrirani obrt ili drugi odgovarajući oblik;
3. domaću radinost ili sporedno zanimanje, ako su konkretna djelatnost i osobni status podobni za taj režim.

Ne smije se odabrati povoljniji naziv samo radi izbjegavanja obveza. Klasifikacija ovisi o stvarnom načinu, kontinuitetu i okolnostima rada.

## Nalazi iz izvora

### 1. Obrt je kontinuirana tržišna djelatnost

Portal Obrtnog registra opisuje obrt kao samostalno i trajno obavljanje dopuštene gospodarske djelatnosti na tržištu. Navodi slobodne, vezane i povlaštene obrte. Stoga ponavljana ponuda usluge čišćenja i izvještavanja za više klijenata ne smije se automatski tretirati kao jednokratni honorar; stvarni obrazac rada mora se klasificirati prije prihvaćanja posla.

Izvor: https://portor.gov.hr/index.php/pitanja-i-odgovori/

### 2. Drugi dohodak nije isto što i trajna samostalna djelatnost

START-ov službeni FAQ razlikuje primitke od drugog dohotka (primjerice naknade prema ugovoru o djelu i autorske honorare) od vođenja obrta. U istom FAQ-u navodi da se umirovljeniku mirovina ne obustavlja za određene primitke od drugog dohotka, dok vođenje obrta može imati drukčije posljedice za obvezno osiguranje i isplatu mirovine.

Ovo je opća razlika, ne zaključak o osobnom statusu bilo koje osobe. Ugovor o djelu nije univerzalna zamjena za registraciju djelatnosti i ne smije se koristiti ako stvarni odnos ili trajnost posla ne odgovaraju tom pravnom obliku.

Izvor: https://start.gov.hr/st/cesta-pitanja.html

### 3. Posebni režimi: domaća radinost i sporedno zanimanje

Portal Obrtnog registra navodi da Zakon o obrtu uređuje domaću radinost i sporedno zanimanje. U navedenim slučajevima osobe koje su osigurane po drugoj osnovi ili su korisnici određenih mirovina mogu obavljati te djelatnosti bez uspostave svojstva osiguranika i bez obustave mirovine, uz zakonske iznimke.

To nije automatsko pravo za svaku računalnu/uslužnu aktivnost. Treba provjeriti je li točno određena djelatnost dopuštena u tom režimu, uvjete upisa u odgovarajuću evidenciju, limite i osobni status.

Izvor: https://portor.gov.hr/index.php/pitanja-i-odgovori/

### 4. Paušalno oporezivanje obrta — objavljeni iznosi za 2026.

Hrvatska obrtnička komora objavljuje sedam razreda godišnjih primitaka do 60.000 EUR. Godišnji paušalni porez iznosi od 203,40 EUR u prvom razredu do 1.080,00 EUR u sedmom razredu; plaća se kvartalno.

HOK za 2026. navodi mjesečne doprinose od 290,98 EUR kada je obrt jedina djelatnost. Za obrt uz radni odnos navodi godišnje doprinose po razredu, od 296,64 EUR do 1.575,00 EUR. Te dvije tablice nisu međusobno zamjenjive i iznosi ovise o osnovi osiguranja i konkretnom statusu.

Objavljeni HOK iznosi:
- paušalni porez: godišnji primitci 0–11.300 EUR → 203,40 EUR; 11.300,01–15.300 EUR → 275,40 EUR; 15.300,01–19.900 EUR → 358,20 EUR; 19.900,01–30.600 EUR → 550,80 EUR; 30.600,01–40.000 EUR → 720,00 EUR; 40.000,01–50.000 EUR → 900,00 EUR; 50.000,01–60.000 EUR → 1.080,00 EUR.
- obrt kao jedina djelatnost: HOK navodi osnovicu 797,20 EUR i ukupne mjesečne doprinose 290,98 EUR.
- obrt kao druga djelatnost uz radni odnos: HOK navodi godišnje doprinose po razredima, uz godišnje rješenje Porezne uprave.

Izvor: https://www.hok.hr/gospodarstvo-i-savjetovanje/obrtnicka-pocetnica/pausalno-oporezivanje-dohotka

### 5. Računi, evidencije i registracija

START-ov FAQ navodi obvezu upisa u Registar poreznih obveznika, vođenja propisanih evidencija/poslovnih knjiga te izdavanja računa za prodaju ili obavljenu uslugu, osim kada zakon propisuje drukčije. Službeni portal gov.hr navodi postupak osnivanja obrta i rokove za početak rada/prijavu početka djelatnosti.

Izvori:
- https://start.gov.hr/st/cesta-pitanja.html
- https://gov.hr/hr/osnivanje-obrta/1356

### 6. Sezonski obrt

START-ov FAQ navodi da se obrtne djelatnosti mogu obavljati sezonski najdulje devet mjeseci unutar kalendarske godine te da se doprinosi plaćaju za razdoblje sezonskog obavljanja. To može biti relevantno samo ako je djelatnost doista sezonska; nije opće rješenje za povremeni rad.

Izvor: https://start.gov.hr/st/cesta-pitanja.html

## Što to znači za CSV/XLSX pilot

- Tehnički demo ostaje sintetički i ne smije se koristiti za stvarne klijentske podatke dok nisu riješeni pravni oblik, zaštita podataka, ugovorni uvjeti i stvarni Excel-kompatibilni test.
- Jedan izolirani probni zadatak ne daje automatski pravo na kontinuirano oglašavanje ili redovito pružanje usluge bez odgovarajuće registracije.
- Ne nuditi knjigovodstvo, porezne izračune, reviziju ili financijski savjet; usluga je ograničena na tehničko sređivanje datoteka i jasno označavanje anomalija.
- Ne preuzimati osobne podatke kupaca, bankovne izvode, pristupne podatke ni povjerljive poslovne datoteke. Prvi razgovor o problemu može biti bez razmjene datoteka.
- Ne računati bruto primitke kao zaradu: u izračunu održivosti treba odbiti porez, doprinose, eventualne komorske i administrativne troškove, naknade, vrijeme komunikacije i dorada.

## Odluka i otvorene točke

Trenutačno nije moguće pouzdano odabrati pravni/porezni put bez provjere konkretne djelatnosti i osobne osnove osiguranja. Zato:
1. ne otvarati obrt i ne prihvaćati naplatu samo na temelju ove bilješke;
2. prije prvog plaćenog posla zatražiti individualno službeno pojašnjenje od Porezne uprave/HOK-a ili kvalificiranog računovođe/pravnika o klasifikaciji točne usluge i odgovarajućem statusu;
3. posebno provjeriti aktualne propise za 2027. prije početka rada u novoj kalendarskoj godini;
4. do tada nastaviti samo nekomercijalnu tehničku pripremu i istraživanje potražnje bez prikupljanja klijentskih podataka.

## Sljedeći tehničko-istraživački korak

Nastaviti s dokazom kvalitete sintetičkog CSV/XLSX izlaza i s neutralnim istraživanjem problema kod ciljne skupine, bez kontakta u tuđe ime, bez masovnih poruka i bez naplate. Excel/LibreOffice aplikacijski test ostaje zaseban otvoreni tehnički kriterij.
