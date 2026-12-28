# Projekt 4 — Spiralni sustav napretka Eve, ciklus 66

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: ciklus 65 / PR #133, head `2cc69c6ef06124aac8e00f74f96563d039fc1be3`.

## 1. Neovisni nalaz

Pregled `Relay.import_gpt_responses` potvrdio je da su inbox i `processed` direktorij zaštićeni zajedničkim fail-closed helperom. Završna `processed/<event_id>.json` putanja provjerava se zasebno prije čitanja receipt sadržaja. Taj izravni `Path.is_junction()` poziv već je obuhvaćen vanjskim `OSError` fail-closed rukovanjem, ali nije imao izravnu regresiju za nedostupnu junction metadata provjeru.

## 2. Izolirana promjena

- Dodati sintetički test s postojećim `processed` direktorijem i regularnom receipt ciljnom datotekom.
- Simulirati `PermissionError` samo na junction metadata probeu te ciljne datoteke.
- Potvrditi prekid nakon početnog read-only `git ls-tree`, prije čitanja udaljenog receipt sadržaja.
- Potvrditi da postojeća processed datoteka ostaje byte/text nepromijenjena i da novi inbox receipt nije stvoren.
- Bez produkcijskog koda, parsera, instalera, aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #133 / ciklus 65.
- Sintetička filesystem regresija; ne dokazuje race-free sandbox ni Lenovo runtime.
- Bez promjena na `main`, bez mergea, bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Test commit: `b35e20c7ef7665dd2310744fa4178342c21b7229`.
- Exact-head GitHub Actions run `52412134591`: **SUCCESS, 6/6 poslova** — Python 3.10–3.14 i Windows PowerShell provjere.
- Novi processed-target metadata-error test prošao je u Python matrici i Windows testnom poslu.

**Status:** Draft razvojna grana; no merge to `main`.
