# Projekt 2 — ciklus 102: forenzička klasifikacija međusnimke 2026-12-17

## Opseg i provenijencija
Ova bilješka klasificira rezultat sedmodnevne povijesne/PAPER provjere pokrenute na točnom headu ciklusa 101:
- PR: #428
- Head: ed5c48814aedf2d76be822246713c5a27f66cd44
- GitHub Actions run: 52764565155
- Artefakt: bybit-btc-multiday-price-match-cycle101
- Artefakt ID: 18250195750
- Razdoblje: 2026-12-14 do 2026-12-20 UTC

## Potvrđeni rezultat
Šest od sedam dnevnih provjera prolazi. Jedini neuspjeh je 2026-12-17:
- trade_integrity_passed = true
- utc_day_bounds_passed = true
- book_integrity_passed = false
- failed_evidence_fields: audit.book_checks_passed, book.all_snapshot_comparisons_match
- snapshot_count = 3; postoje dvije usporedbe nakon početne bazne snimke.
- Prva međusnimka koja se uspoređuje ima update_id 1763700; neposredno prethodni događaj je delta update_id 1763661.
- Razlika je 39 u update ID-ju, odnosno 38 preskočenih ID-jeva. snapshot_update_id_gap_events = 1; snapshot_update_ids_skipped = 38.
- Prethodni delta ima cts = 1797497785381 i seq = 873621608987; međusnimka ima cts = 1797497789280 i seq = 873621634102. Razmak cts iznosi 3 899 ms, a razlika seq 25.115.
- `seq` je Bybitov cross-sequence identifikator, a ne jamčeno uzastopni brojač za jedan simbol. Zato se razlika 25.115 bilježi kao provenijencijski podatak, ali se ne tumači kao 25.115 izgubljenih BTCUSDT poruka niti kao dokaz samostalnog kontinuitetnog kvara.
- Ta usporedba nije jednaka: bid strana ima 40 dodatnih i 40 nedostajućih razina te 94 razlike količina; ask strana ima 30 dodatnih i 30 nedostajućih razina te 92 razlike količina.
- Završna usporedba međusnimke prolazi; final_snapshot_matches = true.
- Nema reset snapshotova, delta update-ID gapova ni update-ID regresija. CRC i potpuna konzumacija arhiva potvrđeni su u izvještaju.

## Tumačenje i odluka
Potvrđen je nesklad kontinuiteta update-ID-ja od 38 ID-jeva između prethodnog delta događaja i međusnimke te stvarno nepodudaranje rekonstruirane knjige na toj međusnimci. Razlika cross-sequence (`seq`) sama po sebi nije dokaz broja propuštenih poruka jer Bybit navodi da `seq` nije nužno uzastopan. Završna međusnimka ponovno se usklađuje, ali to ne dokazuje da je prethodno rekonstruirano stanje bilo potpuno. Točan uzrok ostaje neklasificiran: izostanak u izvornom feedu, arhiviranju ili druga semantika događaja. Ne smije se ukloniti fail-closed provjera, preskočiti ne-reset međusnimka ili promijeniti prag samo kako bi sedmodnevna provjera postala zelena.

Postojeći sintetički test pokriva ne-reset snapshot s preskočenim update ID-jevima kada je sama međusnimka nepodudarna, ali nije pokrivao slučaj u kojem se međusnimka podudara unatoč preskočenim ID-jevima. Pregledom `book_ok` utvrđeno je da se brojač `snapshot_update_id_gap_events` tada ne provjerava samostalno. Taj nedostatak nije bio vidljiv u izvornom sedmodnevnom nalazu jer je međusnimka 17.12. bila nepodudarna. Ciklus 103 zasebno dodaje fail-closed uvjet i regresiju za podudarnu međusnimku nakon jaza; ciklus 102 ostaje samo forenzička bilješka i ne mijenja izvršni kod.

## Granice dokaza
Ovo je opisni nalaz iz javnog povijesnog arhiva i izvještaja. Ne dokazuje uzrok izostanka događaja (izvorni feed, arhiviranje ili semantika update ID-ja), izvršivost naloga, popunjenost, queue position, profitabilnost ili trgovačku prednost. Nema live tradinga, računa, naloga, sredstava, tajni, plaćenih servisa ili lokalnih runtime promjena.

Status ostaje REVIEW_REQUIRED. PR je Draft/unmerged i složen na ciklus 101, ne na main.
