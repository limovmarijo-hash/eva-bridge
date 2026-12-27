# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus: URL revalidacija prije zatvaranja starog ChatGPT prozora

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
Nacrt PR: #35, naslonjen na PR #34
Status: GitHub CI prošao; lokalna Lenovo/UI Automation provjera nije izvršena.

## 1. Polazna kontrolna točka
- Poznati dobar behavioral checkpoint ostaje `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`.
- Checkpoint commit: `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Zasebni checkpoint za uspješno slanje i cleanup: `5ce95af39a097036c66c6e4aee155e6649125096`.
- Istraživačka grana sa šest uzastopnih uspješnih desetominutnih Bridge ciklusa ostaje na potvrđenom commit-u `271b799eef60469d5f42aae0e4538787e8c3ba57`.
- Stabilna desetominutna aktivacija nije predmet ovog ciklusa.

## 2. Promatrani nedostatak
PR #34 provjeravao je ChatGPT URL starog prozora prije otvaranja novog prozora, a zatim prije WM_CLOSE provjeravao HWND, PID, vidljivost i Chrome klasu. URL nije bio ponovno provjeren neposredno prije zatvaranja. Promjena aktivne stranice između tih koraka mogla bi dovesti do zatvaranja prozora koji više nije ChatGPT.

## 3. Ograničeni popravak
Na zasebnoj grani:
- dohvatiti UI Automation stablo točno spremljenog starog HWND-a neposredno prije WM_CLOSE;
- iz ValuePattern vrijednosti izdvojiti apsolutne HTTP(S) URL-ove i zahtijevati točno jedan jedinstven URL;
- zahtijevati HTTPS i host `chatgpt.com` ili `chat.openai.com`;
- ne koristiti naslov prozora kao fallback za završnu provjeru;
- ako je URL nedostupan, dvosmislen, promijenjen ili nije ChatGPT, prekinuti cleanup bez WM_CLOSE;
- nakon UI Automation provjere ponovno provjeriti da je novi prozor foreground i da su oba HWND-a valjana;
- ne mijenjati rezultat već poslane poruke i ne ponavljati slanje zbog neuspjelog cleanup-a.

## 4. Regresije i naučene lekcije
Prva CI provjera otkrila je:
1. test je uspoređivao prvi tekst `PostMessage` (P/Invoke deklaraciju), a ne stvarni poziv WM_CLOSE;
2. staging installer nije imao osvježeni blob SHA za promijenjeni `bridge_capabilities.py`.

Druga provjera potvrdila je da je prva testna pogreška uklonjena, ali je otkrila da je još jedan staging installer zadržao staru blob-poveznicu. Osvježene su obje staging source-pinne i test sada traži stvarni poziv `$sent = [EvaPreviousChatGPTWindowCleanup]::PostMessage`.

Ovo je primjer zašto se ne smije proglasiti popravak uspješnim nakon samog upisa koda ili samo jednog prolaza.

## 5. Neovisna CI provjera
Završni GitHub Actions run:
- Run ID: `52187834831`
- Commit: `8b17e279ef1505b69074fbd3e41f4257f1d3ddd6`
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: svi uspješni.
- Svaka Python matrica pokrenula je 214 testova i prošla `py_compile`.
- PowerShell sintaksa prošla je u PowerShell 7 i Windows PowerShell 5.1.
- Rezultat cijelog workflowa: SUCCESS.

CI potvrđuje regresije u automatiziranom okruženju. Ne dokazuje stvarno ponašanje Windows UI Automation u Marijinoj prijavljenoj sesiji.

## 6. Zaštita i trenutačni status
- PR #35 ostaje Draft i nije spojen.
- PR #34 ostaje Draft; PR #35 je naslonjen na njegovu razvojnu granu.
- `main`, behavioral checkpoint grane, stabilni Bridge, desetominutni raspored, postojeći Windows zadaci, lokalne baze, Ollama modeli i Chrome prozori nisu mijenjani.
- Nije izvršena instalacija ni lokalni test; nema tvrdnje da je novi cleanup aktivan na Lenovo računalu.
- Ne pokretati instalacijski skript niti mijenjati stabilnu aktivaciju kao dio ovog ciklusa.

## 7. Sljedeći kontrolirani korak
Prije bilo kakvog usvajanja potrebna je zasebna, nadzirana lokalna provjera na staging kopiji:
1. stari prozor ostaje na ChatGPT URL-u i može se sigurno zatvoriti nakon uspješnog slanja;
2. ako se stari prozor prebaci na ne-ChatGPT URL, cleanup se preskače;
3. ako UI Automation ne može dohvatiti URL ili je rezultat dvosmislen, cleanup se preskače;
4. uspješno poslani tekst ostaje uspješan i ne ponavlja se;
5. novi prozor ostaje foreground.

Dok taj test ne prođe, zadržati poznati dobar baseline i ne instalirati promjenu.
