# Projekt 4 — Spiralni sustav napretka Eve, ciklus 44

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 43 / PR #104, head `78a0d113118e0ec358a9ced311cf1eade767341f`
Radna grana: `research/project4-bridge-strict-json-parity-2026-12-28`

## 1. Neovisni nalaz

Ciklus 43 uskladio je staging relay s Bridgeovim terminalnim ishodom `task_expired`. U nastavku pregleda ugovora pronađena je razlika na granici JSON parsiranja: staging relay odbacuje duplicirane ključeve, nestandardne konstante i prekomjernu dubinu, dok je lokalni Bridge u nekoliko ulaznih putanja koristio obični `json.loads`.

Pythonov zadani JSON dekoder prihvaća duplicirane ključeve (zadnja vrijednost pobjeđuje) i može pretvoriti ekstremni eksponent poput `1e999` u beskonačni float. Različito tumačenje istog dokumenta na relay i Bridge strani narušava jednoznačnost protokola.

## 2. Izolirana korekcija

- Uvesti Bridgeov strogi JSON dekoder s odbijanjem dupliciranih ključeva, nestandardnih konstanti, ne-finitnih brojeva i dubine veće od 256.
- Primijeniti ga na taskove, handoff događaje, uvezene GPT potvrde, postojeće handoff zapise, inbox konfliktne provjere i lokalnu konfiguraciju.
- Zadržati postojeće sheme, allowliste, grane redova i operativna ponašanja.

## 3. Regresijski testovi

Dodati testove za duplicirani ključ u tasku, duplicirani ugniježđeni ključ u handoff događaju, ne-finitni numerički sadržaj i prekomjernu dubinu.

## 4. Granice

- Samo parsiranje JSON-a i izolirani testovi.
- Bez promjene stabilnih redova, ActivationConsumer toka, desetominutne aktivacije, Task Schedulera ili lokalne instalacije.
- Bez stvarnog Bridge dispatcha, pristupa privatnim lokalnim podacima, tajni, plaćenih servisa ili financijskih aktivnosti.
- Bez izmjene `main`; nema spajanja PR-ova.

## 5. Verifikacija

Draft ostaje otvoren dok puni Python 3.10–3.14 i Windows CI ne prođu na točnom završnom headu. Hosted CI nije dokaz lokalnog Bridge round-tripa.
