# Projekt 4 — Spiralni sustav napretka Eve, ciklus 45

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 44 / PR #106, head `53106a0657e35b6d7d8418ed053f57939d2b64aa`
Radna grana: `research/project4-parser-contract-parity-cycle45-2026-12-28`

## 1. Cilj ciklusa

Nakon ciklusa 44, koji je ujednačio strogo parsiranje na lokalnom Bridgeu, neovisno provjeriti da staging relay i Bridge imaju jednaku semantiku za istu skupinu JSON ulaza. Dosadašnji testovi provjeravali su komponente odvojeno; prolazak zasebnih testova nije sam po sebi dokaz međusobne parnosti.

## 2. Izolirana provjera

Dodana je zajednička regresijska testna matrica koja izravno poziva oba dekodera i uspoređuje rezultate:
- valjani ugniježđeni JSON, escape znakovi, konačni brojevi i dubina točno 256;
- duplicirani ključevi na vrhu i u ugniježđenim objektima;
- NaN, Infinity, -Infinity i ekstremni eksponent 1e999;
- dubina iznad 256;
- ne-objektni korijeni i neispravan JSON.

Test ne mijenja produkcijski parser, Bridge, relay, redove, adaptere ni aktivacijski tok.

## 3. Granice

- Samo testni sloj i dokumentacija ciklusa.
- Bez lokalne instalacije, dispatcha, ActivationConsumer integracije ili promjene stabilne desetominutne aktivacije.
- Bez promjene `main`; PR ostaje naslagan na PR #106.
- Bez tajni, plaćenih servisa i financijskih aktivnosti.

## 4. Verifikacija

CI mora proći na točnom završnom commitu ove grane prije potvrde ciklusa. Testovi su dokaz semantičke parnosti parsera u pokrivenoj matrici, ne dokaz lokalnog Bridge round-tripa ili stvarne ChatGPT aktivacije.

## 5. Sljedeći gate

Ako CI potvrdi parnost, sljedeći zasebni ciklus može pregledati ugovor staging adaptera i njegovu izolaciju od stabilnih redova. Ne povezivati ga s ActivationConsumerom bez zasebnog dokaznog ciklusa.
