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
- Ta usporedba nije jednaka: bid strana ima 40 dodatnih i 40 nedostajućih razina te 94 razlike količina; ask strana ima 30 dodatnih i 30 nedostajućih razina te 92 razlike količina.
- Završna usporedba međusnimke prolazi; final_snapshot_matches = true.
- Nema reset snapshotova, delta update-ID gapova ni update-ID regresija. CRC i potpuna konzumacija arhiva potvrđeni su u izvještaju.

## Tumačenje i odluka
Dokaz upućuje na prekid/izostanak 38 update-ID događaja prije međusnimke. Završna međusnimka ponovno se usklađuje, ali to ne dokazuje da je prethodno rekonstruirano stanje bilo potpuno. Ne smije se ukloniti fail-closed provjera, preskočiti ne-reset međusnimka ili promijeniti prag samo kako bi sedmodnevna provjera postala zelena.

Postojeći sintetički test već pokriva upravo ovu klasu: ne-reset snapshot s preskočenim update ID-jevima mora ostati neuspješan, iako završna međusnimka odgovara. Stoga ovaj ciklus ne duplicira test ni produkcijski kod; bilježi stvarni arhivski nalaz i zadržava ga za daljnje istraživanje.

## Granice dokaza
Ovo je opisni nalaz iz javnog povijesnog arhiva i izvještaja. Ne dokazuje uzrok izostanka događaja (izvorni feed, arhiviranje ili semantika update ID-ja), izvršivost naloga, popunjenost, queue position, profitabilnost ili trgovačku prednost. Nema live tradinga, računa, naloga, sredstava, tajni, plaćenih servisa ili lokalnih runtime promjena.

Status ostaje REVIEW_REQUIRED. PR je Draft/unmerged i složen na ciklus 101, ne na main.
