# Projekt 2 — Hrvatska: kontrolna lista za KPD 2025 i Fiskalizaciju 2.0

Datum provjere: 2026-12-28 (Europe/Zagreb)  
Razvojna grana: `research/project2-kpd-2027-readiness-2026-12-28`  
Status: istraživačka bilješka; nije pravno ni porezno mišljenje. Nema izmjena PAPER trgovanja ni produkcijskog koda.

## 1. Potvrđene službene činjenice

### KPD 2025 i prijelaz 2026./2027.
Važna razlika: **KPD 2025 nije prvi put uveden 1. siječnja 2027.** Odluka NN 151/2024 stupila je na snagu 1. siječnja 2025. i donijela KPD 2025. Njome je KPD 2015 prestao važiti, uz prijelazno dopuštenje da se KPD 2015 za statističke i analitičke potrebe koristi do 31. prosinca 2026.

Za potrebe Zakona o fiskalizaciji Porezna uprava izričito upućuje na važeći statistički standard **KPD 2025**. Stavke robe/usluga u eRačunu povezuju se s odgovarajućom šesteroznamenkastom brojčanom oznakom KPD-a.

Izmjene i dopune KPD 2025 objavljene u NN 119/2026 stupaju na snagu **1. siječnja 2027.** Porezna uprava navodi da obveznici koji na računima iskazuju KPD oznake od tog datuma moraju iskazivati ispravne oznake prema izmijenjenoj klasifikaciji. Zato se postojeće šifre prije 2027. moraju provjeriti prema službenoj tablici promjena; neke se brišu, umeću ili mijenjaju.

KPD je klasifikacija proizvoda/usluga, a ne isto što i NKD klasifikacija djelatnosti. Ne dodjeljivati šifru usluzi samo prema općem marketinškom nazivu. Za konkretnu uslugu treba provjeriti opis, napomene i granice odgovarajuće stavke u službenom stablu KPD-a.

**Preliminarni kandidat za usko definiranu uslugu tehničke obrade klijentovih tabličnih podataka:** KPD 63.10.11 — „Usluge obrade podataka”. Naziv se pojavljuje u službenoj Odluci KPD 2025, ali to još nije potvrda da baš ova usluga čišćenja/normalizacije CSV/XLSX-a pripada toj stavci. Klasifikaciju treba potvrditi prema stvarnom opisu isporuke i službenim objašnjenjima DZS-a; ne koristiti ovaj kandidat kao odobrenu šifru na računu.

Službeni izvori:
- Odluka KPD 2025, NN 151/2024: https://narodne-novine.nn.hr/clanci/sluzbeni/full/2024_12_151_2491.html
- Porezna uprava — eRačun, faze obveze i obvezna šesteroznamenkasta KPD oznaka: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/eracun
- Porezna uprava — klasifikacija roba i usluga u eRačunu: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/bezgotovinski-racuni-novosti/o/klasifikacija-roba-i-usluga-u-eracunu
- Porezna uprava — izmjene KPD oznaka od 1. 1. 2027.: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/bezgotovinski-racuni-novosti/o/izmjene-kpd-sijecanj-2027
- DZS KLASUS: https://web.dzs.hr/app/klasus/ClassificationVersionFrm.aspx?id=19680808
- Tablica promjena KPD-a za 2027.: https://porezna-uprava.gov.hr/UserDocsImages/Fiskalizacija/Fiskalizacija_eRacun/Tablica%20s%20izmjenama%20Klasifikacije%20proizvoda%20po%20djelatnostima%202025.%20%E2%80%93%20KPD%202025..pdf

### Fiskalizacija 2.0 i eRačuni
Zakon o fiskalizaciji, NN 89/2025:
- čl. 38. st. 1. t. 1. obuhvaća domaće porezne obveznike upisane u registar PDV-a;
- čl. 38. st. 1. t. 2. obuhvaća obveznike poreza na dohodak od samostalne djelatnosti i poreza na dobit koji nisu upisani u registar PDV-a;
- čl. 48. st. 1. t. 6. uključuje KPD uz količinu i vrstu/opseg isporučenih dobara/usluga u podacima za fiskalizaciju eRačuna;
- čl. 80. određuje da relevantne odredbe o eRačunima i fiskalizaciji stupaju na snagu 1. siječnja 2026., dok čl. 38. st. 1. t. 2. i t. 3. te odredbe o izdavanju eRačuna putem MIKROeRAČUN-a stupaju na snagu **1. siječnja 2027.**

Porezna uprava dodatno pojašnjava operativni raspored: tijekom 2026. puna obveza razmjene i izdavanja/fiskalizacije eRačuna u domaćem B2B segmentu odnosi se na obveznike PDV-a; obveznici izvan sustava PDV-a u 2026. imaju obvezu zaprimanja i fiskalizacije zaprimanja eRačuna, a od 1. siječnja 2027. širi se i obveza izdavanja/fiskalizacije izdavanja.

Operativna posljedica za ovaj projekt: ako se pilot ikada pretvori u stvarnu samostalnu djelatnost koja izdaje domaće račune drugim poslovnim subjektima, prije prvog takvog računa mora se utvrditi primjenjuje li se obveza eRačuna i koji je točan šesteroznamenkasti KPD za svaku stavku usluge. Za 2027. treba primijeniti i izmjene KPD-a koje stupaju na snagu tog datuma. Ne pretpostavljati da PDF račun ili običan CSV/XLSX automatski zadovoljavaju zakonsku obvezu eRačuna.

Službeni izvori:
- Zakon: https://narodne-novine.nn.hr/clanci/sluzbeni/full/2025_06_89_1233.html
- Porezna uprava — eRačun i faze obveze: https://porezna.gov.hr/fiskalizacija/bezgotovinski-racuni/eracun
- Pravilnik o eRačunu, NN 11/2026: https://narodne-novine.nn.hr/clanci/sluzbeni/full/2026_01_11_88.html
- Upute i aplikacije Porezne uprave: https://e-porezna.porezna-uprava.hr/

## 2. Troškovni okvir — samo orijentacijski podaci za 2026.

Hrvatska obrtnička komora na svojoj informativnoj stranici za paušalno oporezivanje navodi za 2026.:
- paušalne razrede primitaka do 60.000 EUR;
- ako je obrt jedina djelatnost, mjesečne obvezne doprinose od 290,98 EUR;
- ako je obrt druga djelatnost uz radni odnos, godišnje doprinose prema razredu primitaka; objavljena tablica počinje s 296,64 EUR za najniži razred i doseže 1.575,00 EUR za najviši navedeni razred;
- paušalni porez zasebno se plaća kvartalno.

Ovi iznosi nisu osobni izračun niti dokaz da je paušalni obrt najbolji ili dostupan oblik za konkretnu osobu. HOK-ova tablica za drugu djelatnost izričito govori o obrtu uz radni odnos; ne prenositi je automatski na umirovljenike, nezaposlene ili druge statuse. Prije odluke treba provjeriti status osiguranja, djelatnost, primitke, PDV prag/uvjete i važeće propise za godinu početka.

Izvor: https://www.hok.hr/gospodarstvo-i-savjetovanje/obrtnicka-pocetnica/pausalno-oporezivanje-dohotka

## 3. Zaštita podataka za CSV/XLSX pilot

AZOP navodi da se uloge voditelja i izvršitelja obrade određuju prema stvarnim okolnostima i stvarnom utjecaju na svrhe i ključna sredstva obrade, a ne samo prema nazivu u ugovoru. Ako se podaci obrađuju u ime naručitelja, uloga izvršitelja i ugovor/pravni akt moraju biti razmotreni za konkretnu obradu.

Za pilot to znači:
- ostati na sintetičkim podacima;
- ne prihvaćati stvarne klijentske datoteke dok nisu utvrđene uloge, pravna osnova, dokumentirane upute, sigurnost, pristup, rokovi čuvanja i brisanje;
- izbjegavati posebne kategorije i nepotrebne osobne podatke;
- ne predstavljati tehničko čišćenje CSV/XLSX-a kao knjigovodstvo, porezno savjetovanje, reviziju ili jamstvo GDPR usklađenosti.

Izvori:
- https://azop.hr/ugovor-izmedu-voditelja-obrade-i-izvrsitelja-obrade/
- https://azop.hr/pravni-temelji-za-obradu-osobnih-podataka-clanak6-gdpr/

## 4. Konkretni preduvjeti prije komercijalnog pilota

1. Precizno opisati svaku ponuđenu uslugu (npr. tehnička provjera i normalizacija tabličnih podataka; ne knjigovodstvena obrada).
2. U službenom DZS stablu KPD 2025 pronaći odgovarajuću stavku za stvarnu uslugu; zabilježiti opis i obrazloženje, a ne pogađati šifru.
3. Provjeriti primjenjivost eRačuna/Fiskalizacije 2.0 prema stvarnom poreznom statusu i vrsti kupca, osobito fazu koja vrijedi od 1. 1. 2027.
4. Prije 1. 1. 2027. provjeriti svaku korištenu KPD oznaku prema službenoj tablici izmjena NN 119/2026.
5. Izraditi usporedbu ukupnih obveza prema stvarnom statusu osiguranja i poreznom režimu; HOK-ove iznose tretirati kao početne indikatore, ne kao konačan obračun.
6. Tek nakon toga razmotriti minimalni komercijalni test, bez stvarnih osobnih podataka dok nisu riješeni GDPR i ugovorni preduvjeti.
7. Zadržati sintetičku demonstraciju i postojeće sigurnosne testove. Excel/LibreOffice open-save-reopen provjera i dalje je zaseban otvoreni prihvatni test.

## 5. Odluka za Projekt 2

**Nema odobrenja za stvarne klijentske podatke, naplatu, knjigovodstvenu uslugu ili komercijalno predstavljanje kao usklađenog proizvoda.** Najkorisniji sljedeći tehničko-istraživački korak jest klasificirati precizno definiranu tehničku uslugu prema službenom KPD 2025, zatim provjeriti njezin računovodstveno-porezni put za stvarni status pružatelja i uskladiti KPD oznaku s izmjenama od 1. 1. 2027. Do tada pilot ostaje sintetički.

Ova bilješka ne mijenja PAPER-only pravila trgovanja, ne poziva vanjske plaćene usluge i ne uvodi nikakvu stvarnu financijsku aktivnost.
