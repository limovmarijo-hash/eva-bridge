# Projekt 4 — Spiralni ciklus 53: očuvanje izvornih bajtova pri konfliktu ID-a

## Nalaz iz ciklusa 52

Ciklus 52 provjerio je da je identična ponovna predaja nepromjenjivog zadatka idempotentna te da ponovna uporaba istog ID-a s drukčijim sadržajem izaziva `RelayConflict`. Neovisno je utvrđeno da test još nije izravno uspoređivao izvorne bajtove zapisa prije i nakon konflikta.

## Izolirana dopuna

- Pročitati i sačuvati izvorne bajtove zadatka nakon prve objave u privremeni Git CLI relay.
- Ponoviti identičan zadatak i provjeriti idempotentan rezultat.
- Pokušati objaviti drukčiji sadržaj pod istim ID-om i zahtijevati `RelayConflict`.
- Ponovno pročitati zapis i usporediti cijeli niz bajtova s izvornikom, ne samo dekodirana polja.
- Uključiti novi ciklus u postojeći Python 3.10–3.14 i Windows PowerShell CI.

## Granice dokaza

Privremeni bare Git repozitorij i sintetički zadaci/rezultati. Nema privatnog staging relaya, stvarnog Bridge dispatcha, desktop/UI unosa, ActivationConsumera ili stvarnog ChatGPT round-tripa. Nema stabilne aktivacije, schedulera, lokalne Windows konfiguracije, SQLite/Ollama stanja ni promjena `main`.

Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
