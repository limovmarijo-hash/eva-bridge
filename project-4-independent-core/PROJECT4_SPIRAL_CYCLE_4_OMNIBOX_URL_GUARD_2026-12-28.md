# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 4: strogo čitanje URL-a iz Chrome omnibox kontrole

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
Nastavak: PR #35, naslonjen na PR #34
Status pri zapisu: promjena koda i regresijskog testa predana na zasebnoj Draft grani; GitHub Actions pokrenut, rezultat još nije potvrđen. Lokalni Windows/UI Automation test nije izvršen.

## 1. Polazni baseline i zaštita
- Desetominutna aktivacija ostaje netaknuta.
- Poznati dobar behavioral checkpoint za otvaranje, unos i slanje ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c66c6e4aee155e6649125096`.
- `main`, stabilni Bridge, rasporedi, lokalne baze, Ollama i postojeći Chrome prozori nisu mijenjani.
- Nije pokrenut installer ni lokalna instalacija.

## 2. Problem koji je izoliran u ciklusu 3
Prethodna provjera obilazila je sve UI Automation potomke starog Chrome prozora i prihvaćala jedinstveni URL pronađen u bilo kojoj ValuePattern kontroli. To ne dokazuje da URL pripada adresnoj traci aktivne kartice. Sadržaj web-stranice ili druga kontrola mogla je proizvesti URL koji nije stvarni URL kartice.

## 3. Ograničena izmjena
U `bridge_capabilities.py` završna provjera prije WM_CLOSE sada:
1. dohvaća UIA korijen točno spremljenog starog HWND-a;
2. traži isključivo kontrolu s AutomationId `omnibox`;
3. zahtijeva točno jednu takvu kontrolu;
4. provjerava da kontrola pripada očekivanom Chrome PID-u i da je ControlType Edit;
5. čita URL iz njezina ValuePattern-a;
6. prihvaća samo HTTPS host `chatgpt.com` ili `chat.openai.com`;
7. pri nedostupnosti, višestrukim kontrolama, pogrešnom PID-u/tipu ili nevaljanom URL-u prekida cleanup prije WM_CLOSE.

Nije uveden fallback na naslov prozora ni na URL pronađen u proizvoljnom potomku. Ako Chrome verzija/okruženje ne izloži očekivani omnibox AutomationId, zatvaranje se odbija sigurno.

## 4. Regresijski test i instalacijski pinovi
- Test provjerava strogi AutomationId selektor, jedinstvenost kontrole, PID, ControlType i ValuePattern.
- Staging installer pinan je na nepromjenjivi commit `93eca6689638deca99a5cec752e5a5bc9904a88d`.
- SHA-1 Git blob za izvor: `8b955cd177daf6b66d4dc13a4a3b4e321fe600c8`.
- SHA-1 Git blob za test: `e62628d4e0585b1855f7bf6ee6a6329df88b07f7`.
- Commit koji ažurira pinove: `8c3ff2f232ceaf2a2097aafbc61fffa9adc09570`.

## 5. Dokaz i granice
GitHub Actions runovi za commitove `93eca6689638deca99a5cec752e5a5bc9904a88d` i `8c3ff2f232ceaf2a2097aafbc61fffa9adc09570` pokrenuti su; pri pisanju ove bilješke još su bili u redu čekanja. Ne proglašavati CI uspješnim dok se ne provjeri konačni zaključak svih jobova.

Čak i nakon uspješnog CI-ja, ostaje obvezna nadzirana lokalna staging provjera na Windowsu. Ona mora potvrditi da Chrome na stvarnoj sesiji izlaže adresnu traku s očekivanim AutomationId-om i da se:
- ChatGPT aktivna kartica može sigurno identificirati;
- ne-ChatGPT aktivna kartica odbija čak i ako drugi UIA potomak sadrži ChatGPT URL;
- nedostupna ili višestruka omnibox kontrola odbija;
- neuspjeli cleanup ne poništava već poslanu poruku i ne izaziva ponavljanje slanja;
- novi prozor ostaje foreground.

## 6. Sljedeći korak spirale
Prvo provjeriti CI za posljednji commit i pregledati diff. Zatim, samo u staging okruženju i uz lokalno dostupnu nadziranu sesiju, provesti ponašajne testove iz odjeljka 5. Dok ti dokazi ne postoje, PR #35 i PR #34 ostaju Draft, a poznati dobar baseline ostaje jedini odobreni postupak.

**Zaključak ciklusa 4:** poboljšana je preciznost identifikacije URL kontrole u kodu i staging installer je pinan na provjerljiv izvor. Nema tvrdnje o lokalnoj kompatibilnosti ni instalaciji.
