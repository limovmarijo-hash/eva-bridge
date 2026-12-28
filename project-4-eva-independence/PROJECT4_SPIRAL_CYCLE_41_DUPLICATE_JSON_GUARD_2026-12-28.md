# Projekt 4 — Spiralni sustav napretka Eve, ciklus 41

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna točka: Draft PR #96, commit `08cbd2b8b17e47506939d07b4f266da5449c12bd`  
Radna grana: `research/project4-relay-duplicate-json-guard-2026-12-28`

## 1. Cilj ciklusa

Neovisno pregledati granice parsiranja staging Bridge v2 request/result JSON dokumenata. Ciklus 40 već je provjerio korelaciju task ID-a, točan skup polja, status, operaciju i vremenske granice. Ovaj ciklus traži dodatnu dvosmislenost parsera koja može zaobići provjeru točne sheme.

## 2. Nalaz

Pythonov zadani `json.loads` prihvaća ponovljene ključeve u JSON objektu i zadržava posljednju vrijednost. Primjerice, dokument s dva polja `status` može se parsirati kao da je imao samo jedno. Ista se dvosmislenost može pojaviti i u ugniježđenom objektu `result`.

To nije dopušteno za protokol koji zahtijeva točan skup polja i pouzdanu potvrdu rezultata.

## 3. Izolirani popravak

- `_decode_object` sada koristi `object_pairs_hook` i odbija ponovljene ključeve u svakom objektu, uključujući ugniježđene.
- Dvosmislen JSON vraća postojeći fail-closed protokolni error code; ne može postati uspješan rezultat.
- Dodana su dva negativna testa: duplicirani top-level `status` i duplicirani ključ unutar ugniježđenog `result`.

## 4. Granice

- Samo staging-only parser i izolirani testovi.
- Nema povezivanja s ActivationConsumerom, Relay klasom, lokalnim Bridgeom, Chrome/UIA, Task Schedulerom ili stabilnom desetominutnom aktivacijom.
- Nema dispatcha zadataka, promjene Lenovo računala, lokalne instalacije, SQLite/Ollama promjene, tajni, plaćenih servisa ili financijskih aktivnosti.
- PR ostaje Draft naslagan na PR #96; nema spajanja u `main`.

## 5. Verifikacija

- Nakon upisa ponovno su dohvaćeni izvorni modul i testovi.
- Očekivani rezultat je odbijanje dupliciranih ključeva prije semantičke validacije rezultata.
- CI mora proći na točnom završnom headu prije nego što se ciklus proglasi CI-verificiranim.
- Hosted testovi ne dokazuju lokalni Bridge dispatch niti stvarnu ChatGPT aktivaciju.

## 6. Sljedeći gate

Nakon CI provjere, usporediti parser s točnim lokalnim Bridge v2 ugovorom i tek zatim razmotriti izolirani staging adapter za Git read/create operacije. Ne spajati ga s ActivationConsumerom ili stabilnom aktivacijom bez zasebnog dokaznog ciklusa.
