# Projekt 2 — interni nacrt pilot-ponude: izvještaj raspoloživosti plovila

Datum: 2026-12-28  
Grana: `research/project2-other-income-pilot-2026-12-28`  
Status: interni nacrt; nije objavljen, poslan ni ponuđen. Koriste se isključivo sintetički podaci.

## 1. Hipoteza problema

Mali sezonski iznajmljivači plovila mogu primati upite i rezervacije kroz web-obrasce, telefon, WhatsApp i e-poštu. Ako ručno vode raspoloživost više plovila, možda im treba jednostavan mjesečni pregled zauzetih i slobodnih dana. Javne stranice potvrđuju različite kanale upita i ručne potvrde dostupnosti kod nekih kandidata, ali **ne dokazuju** da vode Excel tablice, da imaju problem ili da bi platili rješenje.

## 2. Usluga u jednoj rečenici

Iz minimalnog, anonimiziranog CSV izvoza pripremiti pregled zauzetosti i raspoloživosti svakog plovila po mjesecima, uz označavanje preklapajućih ili neispravnih rezervacija.

## 3. Minimalni ulazni podaci

Dva odvojena CSV izvora, bez podataka o gostima:

**A. Sezonska raspoloživost**
- `vessel_code`: operatorom generirani pseudonimni kod oblika `V` + 3–5 znamenki (npr. `V001`), bez naziva plovila, registracijske oznake ili identifikatora vlasnika; eventualnu tablicu preslikavanja operator zadržava lokalno i ne šalje se uz CSV. Oblik koda smanjuje slučajno unošenje slobodnog teksta, ali sam po sebi nije jamstvo anonimizacije;
- `season_start`: prvi raspoloživi datum;
- `season_end_exclusive`: prvi datum nakon završetka raspoloživosti.

**B. Rezervacije**
- `vessel_code`;
- `start_date`;
- `end_date_exclusive`;
- `status`: samo unaprijed dogovorene vrijednosti `confirmed`, `cancelled`, `inquiry`.

Datumski interval je poluotvoren: početni datum ulazi u rezervaciju, završni ne ulazi. Primjer: 1. srpnja do 2. srpnja znači jedan zauzeti dan. Ovu semantiku treba potvrditi s operatorom prije obrade; ako njegov izvoz koristi drukčije značenje, ne pretvarati ga automatski.

Ne traže se ime, prezime, telefon, e-pošta, slobodne napomene, broj osobne iskaznice, registracija plovila, cijena, polog, uplata, IBAN, porezni ni knjigovodstveni podaci, identifikator računa ili pristup rezervacijskom sustavu.

## 4. Izlazni izvještaj

Za svako plovilo i mjesec:
- raspoloživi dani u prijavljenoj sezoni;
- dani s potvrđenom rezervacijom;
- postotak zauzetosti = potvrđeni zauzeti dani / raspoloživi dani;
- broj početaka potvrđenih rezervacija;
- broj otkazanih rezervacija;
- broj upita koji nisu potvrđene rezervacije;
- upozorenja o preklapanju, nepoznatom plovilu, neispravnom datumu ili rezervaciji izvan sezone.

Zauzeti dani računaju se kao unija potvrđenih intervala, tako da se isti dan ne broji dvaput. Preklapanje dviju potvrđenih rezervacija za isto plovilo mora biti označeno kao konflikt, a ne tiho popravljeno. Rezervacije izvan sezone ili s nepoznatim statusom ne uključuju se u izračun bez ručne potvrde.

## 5. Granice usluge

Ovaj pilot nije:
- sustav za rezervacije ili stvarnovremensku dostupnost;
- knjigovodstvo, obračun prihoda, poreza ili PDV-a;
- obračun pologa, goriva, štete, kartičnih uplata ili povrata;
- optimizacija cijena, upravljanje gostima ili CRM;
- pravni, porezni ili računovodstveni savjet.

Izvještaj pokazuje samo zauzetost prema dostavljenim i potvrđenim intervalima. Ne dokazuje stvarnu raspoloživost ako operator nije evidentirao servis, kvar, blokadu ili privatno korištenje plovila. Takvi dani mogu se uključiti tek kroz zaseban anonimizirani kalendar blokada, uz jasnu definiciju.

## 6. Kontrola kvalitete i prihvatni kriteriji

Prije bilo kakvog razgovora o stvarnim podacima, sintetički prototip mora dokazati:
1. točno računanje poluotvorenih intervala i razdvajanje po mjesecima;
2. potvrđene rezervacije ulaze u zauzetost, a otkazane i upiti ne ulaze;
3. preklapanja se prijavljuju i ne stvaraju dvostruko brojanje;
4. nepoznata plovila, statusi i datumi stvaraju upozorenja, bez nagađanja;
5. zbroj zauzetih dana nikad ne prelazi raspoložive dane bez eksplicitnog konflikta;
6. izlaz se može reproducirati iz istog ulaza, čiji se SHA-256 bilježi;
7. nema osobnih ni financijskih podataka u ulazu, izlazu ili zapisnicima.

## 7. Sigurnost, privatnost i pravni preduvjeti

- Za sada samo sintetički podaci; ne prihvaćati stvarne datoteke.
- Prije stvarne obrade utvrditi tko je voditelj, a tko izvršitelj obrade, pravnu osnovu, ugovor o obradi ako je potreban, sigurnosne mjere, rok čuvanja i dokazivo brisanje.
- Ne prikupljati osobne podatke koji nisu nužni; ne koristiti gostujuće podatke za testiranje.
- Prije bilo kakve komercijalne ponude provjeriti odgovarajući hrvatski pravni/porezni oblik i obveze.
- Apostrofna neutralizacija CSV-a je samo ublažavanje rizika, ne univerzalno jamstvo za svaki Excel/LibreOffice uvoznik. Kompatibilnost treba provjeriti u ciljnoj aplikaciji prije bilo kakve isporuke.

## 8. Komercijalna provjera — bez kontaktiranja

Trenutačno nema potvrđenog kupca, prihvaćene ponude ni prihoda. Ne određivati cijenu na temelju pretpostavke. U budućem, izričito odobrenom razgovoru prvo provjeriti:
- vode li doista odvojenu evidenciju raspoloživosti;
- koliko često ručno spajaju podatke;
- što im sadašnji sustav već automatski rješava;
- bi li platili za izvještaj koji rješava konkretan, ponavljajući problem.

Ne slati e-poštu, ne zvati, ne slati obrasce i ne nuditi uslugu bez izričitog odobrenja. Javno objavljen kontakt nije dopuštenje za kontaktiranje.

## 9. Sljedeći tehnički korak

Napraviti odvojeni prototip i testove s potpuno sintetičkim podacima. Ne mijenjati postojeći generički CSV demonstrator niti XLSX/CSV produkcijski kod. Ako sintetički testovi ne dokažu točnost i jasne granice, promijeniti ili napustiti hipotezu prije bilo kakvog tržišnog pokušaja.


## Prototype verification — 2026-12-28

Pinned local Bridge task `20261228044540000000000000000000` ran against commit `0e2ef643442cfcddc8451a49fa74ace7a571f7e3`. All six downloaded source/fixture files matched their expected Git blob SHAs; Python 3.14 compilation passed; all 12 tests passed (7 nautical occupancy tests + 5 generic CSV-cleaner tests); the synthetic CLI demonstration completed and its output was independently parsed.

Synthetic demonstration result: 2 vessels, 3 monthly rows, 2 overlap issues. Vessel V001 in July has 31 available days, 4 unique booked days, 12.90% utilization, 3 confirmed booking starts, 1 cancellation, 1 inquiry and 1 overlap-conflict day. No personal or financial fields are accepted by the strict input schema.

This verifies only the prototype's synthetic logic on the local Python 3.14 environment. It does **not** establish Microsoft Excel/LibreOffice import compatibility, legal readiness, market demand, willingness to pay, or permission to process real customer data. No customer data was used and no operator was contacted.
