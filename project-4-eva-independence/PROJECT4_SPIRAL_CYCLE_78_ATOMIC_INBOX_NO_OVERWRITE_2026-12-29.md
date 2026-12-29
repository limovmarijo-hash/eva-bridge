# Projekt 4 — Spiralni sustav napretka Eve, ciklus 78

## Neovisni nalaz i test-first dokaz

Pregled `Relay.import_gpt_responses` otkrio je race između prethodne provjere `target.exists()` i poziva `os.replace()`. Drugi pisac mogao je stvoriti inbox target u tom prozoru, nakon čega bi `os.replace()` tiho prebrisao njegov sadržaj.

- Prvi test-only PR head `226dea01d6f3238df7c1ed60ad44d485c2fae1e2`, CI run [52428577735](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52428577735): regresija je pala na očekivanom mjestu; `imported` je bio 1 umjesto 0. Time je potvrđeno da se konkurentno stvoreni target prepisuje.
- Nakon uvođenja atomskog create-if-absent objavljivanja, test je promijenjen tako da simulira drugog pisca neposredno na granici `os.link()`.

## Izolirana korekcija

- Zamijenjen je `os.replace(temp, target)` s `os.link(temp, target)`, koji atomskim stvaranjem hard-linka ne prepisuje postojeći target.
- Ako target nastane konkurentno, postojeći sadržaj se provjerava: symlink/junction i neispravan target se odbijaju; identičan receipt ostaje idempotentan; različit sadržaj se odbija kao `gpt_response_inbox_conflict`.
- Postojeći `finally` uklanja privremenu datoteku i nakon uspjeha i nakon odbijanja.
- Ažuriran je SHA-1 blob pin staging instalera za `eva_local_bridge.py` na `988e2aae4b43ec691a56bffedc076d12bcbc3c90`; immutable `SourceCommit` je `3eb5cc875ac21975c08fb1749b6b218064fd4e36`, čiji je dohvaćeni blob neovisno provjeren.
- Nema izmjena stabilnog instalera ili stabilnog runtimea; promijenjen je samo Project 4 staging installer u izoliranoj grani.

## Verifikacija

- Završni PR head: `64783540900aae45b8b098bc398b0409d7679cc6`.
- GitHub Actions run [52428780371](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52428780371): **SUCCESS, 6/6 jobs** — Python 3.10–3.14 i Windows.
- Python 3.10: **361 tests passed**, 7 platform-specific skips; nova race regresija prošla.
- Windows: **82/82 `test_local_bridge.py` tests passed**; nova regresija izvršena i potvrdila `gpt_response_inbox_conflict`. Dodatne Windows suites: 20, 27, 8 i 28 testova prošle; PowerShell 7 i Windows PowerShell 5.1 sintaksne provjere prošle.
- Staging installer integrity test prolazi uz novi source blob pin.
- Hosted CI potvrđuje sintetički test i Windows runner; ne dokazuje Lenovo runtime, lokalni Bridge dispatch, stvarnu desetominutnu ChatGPT aktivaciju ni opću race-free izolaciju datotečnog sustava.

## Granice

Draft only; nema promjena na `main`, nema mergea, lokalne instalacije, promjena Task Schedulera ili stabilnog Bridgea/Consumera. Bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
