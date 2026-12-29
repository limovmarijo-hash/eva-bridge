# Project 4 — Spiralni ciklus 52: nepromjenjivost i ponavljanje zadataka kroz Git CLI relay

## Nalaz iz prethodnih ciklusa

Ciklusi 46–51 proširili su provjere stvarnog Git CLI transporta na istek, točan rok, stanje neposredno prije roka, vremenski prozor rezultata, terminalne Bridge pogreške i korelaciju identiteta zadatka.

## Izolirane regresije

- Ponoviti potpuno isti zadatak s istim ID-om, sadržajem i vremenom te potvrditi idempotentno prihvaćanje.
- Ponovno upotrijebiti isti ID s različitim sadržajem i zahtijevati `RelayConflict`; postojeći zapis ne smije biti prepisan.
- Zadržati provjere potvrđenog istog razgovora, vremenskih granica, terminalnih pogrešaka, korelacije rezultata, nepromijenjenog worktreeja i dopuštenih relay grana.

## Granice dokaza

Privremeni bare Git repozitorij i sintetički zadaci/rezultati. Nema privatnog staging relaya, stvarnog Bridge dispatcha, desktop/UI unosa, ActivationConsumera ni stvarnog ChatGPT round-tripa. Nema stabilne aktivacije, schedulera, lokalne Windows konfiguracije, SQLite/Ollama stanja ni promjena `main`.

Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
