# Projekt 4 — Spiralni sustav napretka Eve, ciklus 9

Datum: 2026-12-28
Grana: `research/project4-window-cleanup-url-guard-2026-12-28`
PR: #35 — Draft, nije spojen
Status: izmjena koda i regresijski testovi potvrđeni na točnom headu GitHub Actions CI-jem; nije instalirano na lokalni staging Bridge.

## 1. Polazna kontrolna točka

Prethodni ciklus 8 potvrdio je URL provjeru starog Chrome prozora neposredno prije zahtjeva za zatvaranje. Stari prozor mora imati jedinstveni Chrome `omnibox`, dohvatljiv URL, HTTPS shemu i točan host `chatgpt.com` ili `chat.openai.com`. Novi prozor mora ostati vidljiv i u prednjem planu. Ako provjera ne uspije, čišćenje se zaustavlja.

## 2. Novi rubni slučaj pronađen pregledom

Identitet starog HWND-a (PID i klasa prozora) provjeravao se prije UI Automation čitanja URL-a. Budući da UI Automation može potrajati, između te provjere i `WM_CLOSE` postojao je mali TOCTOU/HWND-reuse prozor: stari HWND mogao bi biti uništen i ponovno dodijeljen drugom prozoru.

To nije dokaz da se zamjena dogodila na računalu. To je sigurnosni rubni slučaj koji je trebalo zatvoriti prije odobravanja koda.

## 3. Izvedena promjena

U `project-4-eva-independence/bridge_capabilities.py` neposredno prije `PostMessage(WM_CLOSE)` sada se ponovno provjeravaju:
- novi HWND postoji, vidljiv je i ostaje foreground;
- stari HWND postoji i vidljiv je;
- stari HWND i dalje ima očekivani PID;
- klasa starog prozora i dalje je `Chrome_WidgetWin_1`;
- PID i dalje pripada procesu `chrome`.

Ako bilo koja provjera ne prođe, funkcija prekida zatvaranje s `WINDOW_IDENTITY_CHANGED_BEFORE_CLOSE`. Nema `Stop-Process`, `.Kill()` ni zatvaranja cijelog Chrome procesa.

Dodana je regresijska provjera redoslijeda: čitanje URL-a, završna provjera PID-a i klase, pa tek onda `WM_CLOSE`.

## 4. Integritet instalacijskih pinova

Promjena izvornog koda promijenila je Git blob SHA-1, pa su oba staging instalera osvježena na isti nepromjenjivi commit:
- Source commit: `f89bf0933646fb0ded62192e03399d80b9dd1815`
- `bridge_capabilities.py`: `b61451a9b5941d0a2d9bd9414481641d67b1223c`
- `test_bridge_capabilities.py`: `74649b3c758c7efd0d267e3e3c1be2849014ff6f`
- `eva_local_bridge.py` ostaje nepromijenjen: `0287cce110fa6ce7612a06cdca91cc58b954a4ab`

Proširen je `test_staging_installer.py` tako da provjerava i drugi, window-cleanup staging installer, zajednički source commit te oba pripadajuća blob pina.

Prva dva CI pokušaja nakon izmjene ispravno su odbijena: prvo zbog zastarjelog pina izvornog koda, zatim zbog pogrešno kodiranog NUL separatora u novom testu Git blob hasha. Oba uzroka su ispravljena; neuspjele pokušaje ne računati kao prolaz.

## 5. Završna provjera točnog heada

CI status: PASS

- Code/test head at CI run: `96e4c86ee949369560b7e645e3d76ccd5934d240`
- GitHub Actions run: `52218198969`
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: PASS
- PowerShell sintaksa: PASS
- Ukupno: 6/6 poslova uspješno.

Nakon tog code/test heada dodani su samo dokumentacijski zapisi u ovoj grani; izvorni kod i testovi nisu mijenjani. Ovo potvrđuje testove i sintaksu u CI okruženju, ali ne potvrđuje Windows UI Automation ponašanje na korisnikovu računalu.

## 6. Lokalna operativna kontrola

Read-only Bridge rezultat za aktivaciju `88543a3f3ada4beca24dddb622d817d3` potvrđuje:
- `open_new_chatgpt_window_and_send`: completed;
- ciljna stranica `chatgpt.com`, composer fokusiran;
- tekst je poslan prije Entera;
- prethodni prozor je zatvoren, a čišćenje je prijavljeno kao uspješno.

Read-only dijagnostika na računalu `DESKTOP-PACH8IP` potvrdila je da je `EVA Local Bridge (Staging)` u stanju Running. Zadatak `EVA - ChatGPT activation every 10 minutes` bio je Ready; posljednje pokretanje `2026-12-28 04:31:31 +01:00`, `LastTaskResult=0`.

Dodatna read-only provjera odvojene GPT-Handoff komponente:
- `consumer.log` ponavljao je `handoff_rejected ... reason=handoff_expired` za dva stara događaja, a potrošač je prijavljivao `status=idle`.
- Događaj `0837fbdf2efd00e75d9b78900508c120` istekao je 2026-12-25 13:09:17 UTC; u `results` grani ima samo receipt `submitted_attempted` od 12:11:32 UTC.
- Događaj `d5743603081cb1ca8e616ce19a63cb86` istekao je 2026-12-24 22:05:45 UTC; u pregledanoj `results` grani nema activation receipt.
- Trenutačni repozitorijski izvor `gpt_activation_consumer.py` poziva `validate_handoff_event(..., allow_expired=True)` i predviđa trajno označavanje isteklog događaja. Ponavljano odbijanje zato upućuje na moguću razliku lokalne verzije ili lokalnog statea; to još nije potvrđeno.
- Nisu mijenjani ni brisani događaji, receipts, consumer konfiguracija ili proces. Ovaj stari handoff put ne koristiti za nove zadatke dok se ne razjasni; sadašnji desetominutni aktivacijski zadatak radi odvojeno.

Naknadna zakazana aktivacija u 04:41:01 (+01:00), task `2b16da6c6676443aa48f4b75b3069286`, također je završila `success` u 04:41:35:
- 859 tekstualnih jedinica poslano je u novi ChatGPT prozor;
- Enter je poslan nakon teksta, composer je bio fokusiran, host je `chatgpt.com);
- prethodni prozor pronađen je, zahtjev za zatvaranje poslan i zatvaranje potvrđeno;
- `window_cleanup_success=true`.
Ovo je izravna potvrda da se aktivacija nastavila nakon ranije provjere u 04:31. To nije dokaz da je novi PR #35 kod instaliran; lokalna aktivacija nije mijenjana.

Sljedeća zakazana aktivacija u 04:51:01 (+01:00), task `a65141212e994507b143004179eed716`, također je završila `success` u 04:52:06:
- ponovno je poslano 859 tekstualnih jedinica;
- Enter nakon teksta, fokusiran composer i `chatgpt.com) potvrđeni;
- prethodni HWND pronađen i zatvoren; `window_cleanup_success=true`.
Dvije uzastopne zakazane aktivacije (04:41 i 04:51) tako su potvrđene nakon ciklusa pregleda. 

Treća zakazana aktivacija, task `4c4b875e3be146a4a82619a8b159e4d3`, bila je zakazana za 05:01:01, a uspješno je završila u 05:03:05:
- 859 tekstualnih jedinica poslano je; Enter nakon teksta, composer fokusiran, `chatgpt.com);
- prethodni prozor pronađen i zatvoren; `window_cleanup_success=true`.
Ovo je uspjeh, ali završetak kasnio je približno 2 minute u odnosu na zakazani trenutak. Istodobno je radio 97-sekundni per-minute P2 zadatak; redoslijed je u skladu s mogućim čekanjem u Bridge redu, ali uzročnost nije dokazana. Ubuduće rasporediti dugotrajne lokalne analize izvan desetominutnih aktivacijskih trenutaka i ne mijenjati stabilni scheduler.

Četvrta zakazana aktivacija, task `940f3619ea8c4d37af7755069146ae38`, bila je zakazana za 05:11:01 i uspješno je završila u 05:11:38:
- 859 tekstualnih jedinica poslano je; Enter je poslan nakon teksta, composer je ostao fokusiran;
- prethodni prozor pronađen i zatvoren; `window_cleanup_success=true`;
- trajanje same desktop akcije 17,028 sekundi.
Ova aktivacija završila je približno 37 sekundi nakon zakazanog vremena. Stabilni scheduler nije mijenjan. Nastaviti izbjegavati dugotrajne Bridge zadatke neposredno prije aktivacijskih termina.

Peta zakazana aktivacija, task `59efaeba4bb3424493f4c20e49c6a233`, bila je zakazana za 05:21:01 i uspješno je završila u 05:21:50:
- 859 tekstualnih jedinica poslano je; Enter nakon teksta, composer fokusiran;
- prethodni prozor pronađen i zatvoren; `window_cleanup_success=true`;
- trajanje desktop akcije 16,937 sekundi.
Završetak je bio 49 sekundi nakon zakazanog vremena. Stabilni scheduler ostaje neizmijenjen.

Šesta zakazana aktivacija, task `12c831e2491a4123b845973f40745a35`, bila je zakazana za 05:31:01 i uspješno je završila u 05:32:43:
- 859 tekstualnih jedinica poslano je; Enter nakon teksta, composer fokusiran;
- prethodni prozor pronađen i zatvoren; `window_cleanup_success=true`;
- trajanje same desktop akcije 16,899 sekundi.
Aktivacija je kasnila približno 102 sekunde. Neposredno prije nje bio je pokrenut lokalni zadatak preuzimanja i analize velikih arhiva koji je istekao nakon 420 sekundi; aktivacija je čekala završetak/prekid tog zadatka. Ovo potvrđuje da se dugi lokalni Bridge zadaci ne smiju pokretati unutar sigurnosnog razmaka prije zakazane aktivacije. Ubuduće: za zadatke s timeoutom većim od 60 sekundi ostaviti najmanje 3 minute rezerve prije sljedeće aktivacije; za duge analize koristiti kraće, odvojene faze. Scheduler nije mijenjan.

Sedma zakazana aktivacija, task `71da93f991824963b0d83bf0b7ea329a`, bila je zakazana za 06:41:01 i uspješno je završila u 06:41:32:
- 859 tekstualnih jedinica poslano je; Enter nakon teksta, composer fokusiran;
- prethodni prozor pronađen i zatvoren; `window_cleanup_success=true`;
- trajanje desktop akcije 16,991 sekundi.
Završetak je bio 31 sekundu nakon termina. Nakon prethodnog dugog zadatka, kratki završni zadaci završeni su prije termina; scheduler ostaje neizmijenjen.











**Važna granica kontinuiteta:** obje potvrde koriste akciju `open_new_chatgpt_window_and_send`: novi prozor otvara se na općem hostu `chatgpt.com), a prethodni prozor se zatvara. To potvrđuje automatsko slanje prompta, ali samo po sebi **ne dokazuje nastavak istog razgovora/thread-a**. Budući da je postojeća desetominutna procedura označena kao stabilna i zaštićena, u ovom ciklusu nije mijenjana. Zahtjev "isti razgovor" ostaje zasebna, neispunjena/neprovjerena projektna stavka; ne smije se proglasiti riješenim na temelju ovih uspješnih desktop receipts.

Nijedna datoteka lokalnog Bridgea, stabilni zadatak, staging instalacija ni desetominutni raspored nije mijenjan ovim ciklusom. Novi kod nije instaliran na računalo.

Odvojena legacy skripta `Close-Eva-OldChatGPTWindows.ps1` nije mijenjana ni pokretana; ne poistovjećivati je s novom provjerom točnog HWND-a.

## 7. Sljedeći kontrolirani korak

PR #35 ostaje Draft. Prije eventualne lokalne instalacije potrebno je zasebno pregledati cijeli diff i pokrenuti staging instalacijski test uz očuvanje stabilnog Bridgea. Ne spajati PR automatski i ne mijenjati aktivnu desetominutnu aktivaciju.

**Zaključak ciklusa 9:** otkriven je i zatvoren dodatni rubni slučaj identiteta prozora; oba staging instalera sada su vezana uz točan pregledani izvor; točan CI head prolazi svih šest provjera. Lokalna funkcionalnost ostaje netaknuta.
