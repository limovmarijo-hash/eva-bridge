# Projekt 4 — Spiralni sustav napretka Eve, ciklus 42

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna točka: ciklus 41 / PR #98, head `d1718565c690bb23655b7203e25f95a8e2988e54`  
Radna grana: `research/project4-relay-strict-json-values-2026-12-28`

## 1. Cilj

Nastaviti neovisnu provjeru parsera staging Bridge v2. Ciklus 41 uklonio je dvosmislenost dupliciranih JSON ključeva. Ovaj ciklus provjerava jesu li preostale Python JSON ekstenzije i ekstremna ugniježđenja u skladu sa strogim JSON protokolom.

## 2. Nalaz

Pythonov `json.loads` po zadanim postavkama prihvaća `NaN`, `Infinity` i `-Infinity`, iako to nisu valjane JSON vrijednosti. Također, broj poput `1e999` može se pretvoriti u beskonačni float. Ugniježđeni objekt rezultata inače prolazi provjeru da je riječ o JSON objektu, pa te vrijednosti ne smiju biti tiho prihvaćene.

Ekstremna dubina ugniježđenja može izazvati `RecursionError`; protokolna granica mora vratiti kontroliranu pogrešku, a ne izložiti internu iznimku pozivatelju.

## 3. Izolirana izmjena

- Odbaci Pythonove nestandardne konstante putem `parse_constant`.
- Nakon parsiranja iterativno pregledaj objekte i nizove te odbaci svaki ne-finite float, uključujući vrijednosti nastale iz eksponenta poput `1e999`.
- Pretvori `RecursionError` u postojeću fail-closed protokolnu pogrešku.
- Dodaj regresije za NaN, oba predznaka Infinity, prevelik eksponent i pretjerano duboko ugniježđenje.
- Zadrži prethodnu zaštitu od dupliciranih ključeva i sve postojeće ugovore.

## 4. Granice

- Samo staging-only parser i izolirani testovi.
- Nema integracije s ActivationConsumerom, Relay klasom ili lokalnim Bridgeom.
- Nema stvarnog dispatcha, Lenovo izmjena, instalacije, Chrome/UIA, Task Schedulera, SQLite/Ollama promjena ili promjene stabilne desetominutne aktivacije.
- Nema promjene `main`; Draft ostaje ne-spojen.
- Nema plaćenih servisa, tajni ni financijskih aktivnosti.

## 5. Verifikacija

- Prvi CI na headu `e956cd500c4ba9d19e4dd93f92dcb7aa98fdbee2` potvrdio je da su regresije za NaN/Infinity/`1e999` prošle, ali je test dubine 1.200 razina bio preslab: Python 3.12 ga je valjano parsirao. Taj test nije dokazivao obradu `RecursionError`.
- Pokušaj s 10.000 razina i dalje je prolazio na Pythonu 3.14, što je pokazalo da se ne smijemo oslanjati na različite interne granice dekodera. Umjesto toga uvedena je eksplicitna, prenosiva granica od 256 razina prije parsiranja.
- Dodana je regresija da se zagrade unutar JSON stringova ne računaju kao strukturno ugniježđenje. Neovisnim pregledom ispravljen je i escape-sken koji mora prepoznati jedan obrnuti slash prije navodnika.
- Potrebna je nova puna CI provjera točnog završnog heada.
- Hosted testovi ne dokazuju lokalni Bridge dispatch niti stvarnu ChatGPT aktivaciju.

## 6. Sljedeći gate

Nakon CI-ja neovisno usporediti parser i staging adapter s točnim lokalnim Bridge v2 ugovorom. Ne spajati adapter s ActivationConsumerom niti stabilnom aktivacijom bez zasebnog dokaznog ciklusa.
