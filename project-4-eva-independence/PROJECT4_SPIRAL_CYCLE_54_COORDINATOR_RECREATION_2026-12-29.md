# Projekt 4 — Spiralni ciklus 54: ponavljanje zadatka nakon rekonstrukcije koordinatora

## Nalaz iz ciklusa 53

Ciklus 53 sada dokazuje da konfliktna ponovna uporaba ID-a ne mijenja izvorne bajtove zadatka. Pregled je također utvrdio da su svi postojeći replay pozivi koristili istu instancu `ThreadContinuationCoordinator`.

## Izolirana dopuna

- Nakon prve objave i identičnog replaya rekonstruirati novu instancu koordinatora nad istom potvrđenom datotekom stanja i istim privremenim Git CLI transportom.
- Ponoviti identičan zadatak s istim ID-om i UTC vremenom.
- Zahtijevati isti queued receipt i identične izvorne bajtove relay zapisa.
- Zadržati provjeru konflikta i nepromijenjenosti bajtova iz ciklusa 53.
- Uključiti ciklus u Python 3.10–3.14 i Windows PowerShell CI.

## Granice dokaza

Rekonstrukcija nove Python instance koordinatora u istom testnom procesu nije dokaz restarta zasebnog OS procesa, privatnog staging relaya, stvarnog Bridge dispatcha, desktop/UI unosa, ActivationConsumera ili stvarnog ChatGPT round-tripa. Privremeni bare Git repozitorij i sintetički zadaci/rezultati. Bez stabilne aktivacije, schedulera, lokalne Windows konfiguracije, SQLite/Ollama stanja ili promjena `main`.

Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
