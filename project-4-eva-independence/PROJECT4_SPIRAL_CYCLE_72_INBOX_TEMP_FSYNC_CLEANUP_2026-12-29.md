# Projekt 4 — Spiralni ciklus 72: cleanup privremene datoteke nakon fsync pogreške

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #142 / ciklus 71, koji je pokrio cleanup nakon završne inbox target metadata probe pogreške.

## 1. Neovisni nalaz

Pregled `Relay.import_gpt_responses` potvrđuje da se privremena datoteka stvara prije JSON serijalizacije, flush-a i `os.fsync`. Postojeći ciklus 71 dokazuje cleanup kada kasnija finalna target symlink provjera ne uspije. Nedostajao je zaseban dokaz cleanup-a kada sama sinkronizacija privremene datoteke baci `OSError`.

## 2. Izolirana promjena

- Dodan test koji dopušta stvarni `tempfile.mkstemp`, a zatim prisiljava `os.fsync` da baci `OSError`.
- Test potvrđuje da je receipt dohvaćen, fsync pozvan, import odbijen, privremena datoteka uklonjena i finalni inbox target nije stvoren.
- Produkcijski Bridge kod nije mijenjan; samo regresijski test, branch-specific CI trigger i evidencija ciklusa.

## 3. Granice

- Naslagano na PR #142 / ciklus 71.
- Sintetički filesystem i mock Git; ne dokazuje Lenovo runtime ni race-free filesystem.
- Bez promjena na `main`, bez mergea, instalera, aktivacije, tajni, novih ovisnosti ili plaćenih servisa.
- Projekt 4 i dalje ne šalje samostalne izvještaje korisniku; aktualna faza ostaje reaktivacija postojeće ChatGPT konverzacije.

## 4. Verifikacija

Čeka se hosted CI na točnom PR headu. Lokalni Lenovo runtime nije testiran.
