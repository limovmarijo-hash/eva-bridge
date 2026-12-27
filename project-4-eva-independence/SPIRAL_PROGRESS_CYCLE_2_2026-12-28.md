# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 2: stvarna potvrda aktivacije i read-only provjera lokalnog stanja

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `checkpoint/project4-spiral-cycle-2-2026-12-28`  
Polazište: ciklus 1, commit `136a2edb1fbdc5c5d5d67738dda9ff64ad23faa7`  
Vrsta: provjera uživo preko EVA Local Bridgea; bez promjene koda, rasporeda ili konfiguracije.

## 1. Potvrđeni događaji

### A. Desetominutna aktivacija
Bridge je vratio uspješan rezultat za zadatak `daab8dcd94c0440fb8a3b24b485ea4d4`:
- novi ChatGPT prozor otvoren;
- cijela poruka (859 znakova) unesena;
- Enter poslan nakon teksta;
- composer ostao fokusiran;
- prethodni prozor pronađen i zatvoren;
- čišćenje prozora uspješno;
- trajanje 16,857 sekundi.

To je Bridgeov strukturirani rezultat s `status=success`, a ne samo zapis o stavljanju zahtjeva u red.

### B. Read-only lokalna provjera
Zadatak `4509f94455d7dc34784bf6736c3b72ee` izvršen je s `status=success`, `exit_code=0`, trajanje 2,219 sekundi. Potvrđeno je:
- desetominutni zadatak u Task Scheduleru: `Ready`, posljednji rezultat `0`, sljedeće izvršavanje prikazano za 00:41:41;
- posljednje izvršavanje prikazano za 00:31:31;
- staging EVA Local Bridge i staging GPT Handoff Consumer: `Running`;
- primarni (ne-staging) Bridge i Consumer: `Disabled`;
- procesna provjera pronašla je očekivane Python procese za EVA.

Staging Bridge log sadrži uspješna izvršenja desetominutne aktivacije u nizu, uključujući 23:31, 23:41, 23:51, 00:01, 00:11, 00:21 i 00:31 (lokalno vrijeme). Ovaj niz je dokaz zabilježenih izvršenja, ne jamstvo buduće neprekidne dostupnosti.

## 2. Važno odstupanje koje se ne smije prikriti

Stari dvosatni zadatak, koji je ranije određen kao zadatak koji treba ostaviti netaknutim i zanemariti, u ovom read-only očitanju nije bio prikazan kao `Disabled`: stanje mu je bilo `Ready`, posljednji rezultat `1`, a sljedeće izvršavanje prikazano za 02:00.

To je nesklad između ranije namjere ("neaktivan") i trenutačnog očitanja rasporeda. Nije promijenjen, zaustavljen, pokrenut ni obrisan. Izričito pravilo očuvanja ostaje na snazi: ne dirati taj zadatak. Prije bilo kakvog budućeg zahvata potreban je zaseban dokaz o njegovu okidaču i akciji; samo stanje `Ready` i vrijeme sljedećeg izvršavanja ne dokazuju što će akcija učiniti.

## 3. Pouka o protokolu Bridgea

Prvi pokušaj read-only dijagnostike poslan je sa `schema_version=1` i odbijen je kodom `capability_requires_schema_v2`. Isti zadatak zatim je ispravno poslan sa `schema_version=2` i uspješno izvršen. Ovo je potvrđena kompatibilnosna granica trenutnog Bridgea: nove zahtjeve treba slati prema v2 shemi. Odbijeni pokušaj nije promijenio lokalni sustav.

## 4. Što nije učinjeno

- Nije mijenjan desetominutni zadatak, njegov raspored, skripta ni konfiguracija.
- Nije mijenjan stari dvosatni zadatak.
- Nije restartan Bridge, Consumer, Chrome ni računalo.
- Nije mijenjan `main`, nije spojen PR i nije instaliran nijedan neprovjereni patch.
- Nisu čitane niti kopirane baze, tokeni, vjerodajnice ili privatni podaci.
- Nije provedena nova lokalna provjera UI-ja izvan uspješne aktivacije zabilježene u rezultatu.

## 5. Procjena i sljedeći korak spirale

Glavna stabilna funkcionalnost desetominutne aktivacije ima svježu potvrdu uspješnog slanja i svježe očitanje Task Schedulera. Zato se ne radi dodatni test slanja niti promjena automatizacije.

Sljedeći najmanje rizičan korak jest samo pročitati definiciju starog dvosatnog zadatka (Enabled, okidač, ponavljanje i akcija) te usporediti je s ranijom namjerom, bez pokretanja ili izmjene zadatka. Zatim provjeriti sljedeći očekivani desetominutni ciklus samo preko postojećih logova/rezultata. Ne mijenjati ništa dok se ne utvrdi stvarno ponašanje.

## 6. Kriteriji zatvaranja ciklusa

- Uspješna aktivacija potvrđena je strukturiranim Bridge rezultatom.
- Desetominutni raspored i staging procesi provjereni su read-only putem lokalnog Bridgea.
- Nesklad starog dvosatnog zadatka zabilježen je otvoreno, bez prikrivanja i bez neovlaštene promjene.
- Stabilne funkcionalnosti i poznata dobra kontrolna točka ostale su netaknute.
- Sve tvrdnje o lokalnom stanju ograničene su na vrijeme i podatke konkretnog očitanja.

**Status ciklusa:** djelomično dovršen; sljedeća read-only provjera starog dvosatnog zadatka ostaje otvorena.