# Slobodna Eva — Spiralni ciklus 232: miješana JSON dubina

## Nalaz
Ciklus 231 potvrđuje granicu dubine 256 s nizovima unutar objektnog korijena. Ovaj ciklus provjerava da se ista granica primjenjuje jednako na izmjenično ugniježđene objekte i nizove, a ne samo na jedan tip spremnika.

## Izolirana regresija
- Prihvatiti valjan objektni JSON ukupne dubine 256 s izmjeničnim objektima i nizovima.
- Odbiti isti oblik na dubini 257 kao `stored_task_invalid`.
- Potvrditi da odbijeni zahtjev ne uzrokuje čitanje grane `results-v2`; trag mora sadržavati samo točnu putanju zahtjeva u `requests-v2`.

## Sigurnosne granice
Test-only, fail-closed. Bez produkcijskih promjena, ActivationConsumer, Bridge, lokalnog runtimea, schedulera, Chrome/UIA, fokusa, tipkanja, Entera, navigacije ili slanja poruka. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` i `read_only=true` ostaju nepromijenjeni. Bez tajni, plaćenih servisa ili novih ovisnosti. Draft/nespojeno; naslagano na Spiral 231, ne na `main`. Potrebni su exact-head Python 3.10–3.14 i Windows CI.
