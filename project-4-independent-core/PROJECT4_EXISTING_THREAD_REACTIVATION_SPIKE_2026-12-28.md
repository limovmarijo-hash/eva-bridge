# Projekt 4 — Spiralni sustav napretka Eve
## Istraživački ciklus: nastavak u postojećem ChatGPT razgovoru

Datum: 2026-12-28 (Europe/Zagreb)  
Razvojna grana: `research/project4-existing-thread-reactivation-2026-12-28`  
Polazna kontrolna točka: `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`  
Polazni commit: `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`  
Status: izolirani kodni prototip; GitHub CI PASS na konačnom code/test headu `6866249314d3bef6b3c7c1794d9ed578413606c4` (run `52221172091`); lokalna Windows UI Automation provjera još nije potvrđena.

## 1. Problem koji se rješava

Potvrđeni desetominutni Bridge postupak `open_new_chatgpt_window_and_send` otvara novi prozor/razgovor i nakon slanja pokušava zatvoriti prethodni prozor. To dokazuje slanje poruke, ali ne i nastavak istog razgovora. Zahtjev nastavka u postojećem razgovoru zato ostaje zaseban.

Postojeća akcija `type_text_and_enter` već radi nad aktivnim prozorom, ali provjerava samo ChatGPT host. Sama provjera hosta ne razlikuje postojeći razgovor od početne stranice ili novog razgovora. Ovaj prototip uvodi zasebnu, strožu akciju bez promjene postojeće akcije.

## 2. Izolirana promjena

Dodana je nova Bridge akcija:

`continue_existing_chatgpt_thread_and_send`

Namjera:
- zahtijevati `expected_thread_id` iz neovisnog, unaprijed spremljenog lokalnog izvora;
- usporediti ID iz aktivnog URL-a s tim očekivanim ID-em; ID se ne smije prvi put naučiti iz istog prozora koji se zatim koristi kao dokaz;
- koristiti samo HWND koji je već u foregroundu;
- ne otvarati novi Chrome prozor;
- ne mijenjati aktivnu karticu ili URL;
- ne zatvarati nijedan postojeći prozor;
- fokusirati composer samo nakon provjere stvarnog conversation URL-a;
- poslati tekst i Enter tek nakon potvrde foregrounda i composera;
- vratiti opaženi thread ID i oznaku `same_thread`.

## 3. Fail-closed provjere

Za novu akciju prototip zahtijeva:
1. točno jedan Chrome UI Automation Edit element s AutomationId `omnibox`;
2. proces mora biti `chrome`, a klasa prozora `Chrome_WidgetWin_1`;
3. ValuePattern mora vratiti apsolutni HTTPS URL;
4. host mora biti `chatgpt.com` ili `chat.openai.com`;
5. putanja mora odgovarati samo `/c/<thread-id>` s ograničenim znakovima i duljinom;
6. ID iz aktivnog URL-a mora biti jednak neovisno predanom `expected_thread_id`;
7. nakon fokusa composera URL se ponovno čita i thread ID mora ostati jednak i početnom i očekivanom ID-u;
8. foreground HWND mora ostati isti prije i nakon provjere.

Početna stranica, nepoznata ruta, drugi host, nedostupan UIA element, nejedinstveni omnibox ili promijenjeni thread ID moraju prekinuti akciju prije slanja. Ne smije se pokušati fallback na novi prozor.

## 4. Testovi dodani u prototip

- strogi omnibox i /c/<id> selector;
- zahtjev za vraćenim valjanim thread ID-em;
- provjera redoslijeda ponovne provjere URL-a nakon fokusa composera;
- dispatch akcije na već aktivni HWND uz obvezan neovisni `expected_thread_id`;
- odbijanje nevaljanog ili neusklađenog očekivanog ID-a prije slanja;
- potvrda da se ne pozivaju `_open_new_chatgpt_window` ni `_close_previous_chatgpt_window`;
- odbijanje slanja ako se thread ne može potvrditi;
- stroga shema Bridge zahtjeva i odbijanje dodatnih parametara.

Ovi testovi su trenutačno samo kod i statičke/regresijske provjere. Ne predstavljaju dokaz ponašanja stvarnog Chrome UI Automation stabla na Lenovo računalu.

## 4a. CI rezultat

GitHub Actions run `52221172091` na konačnom code/test headu `6866249314d3bef6b3c7c1794d9ed578413606c4`:
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: PASS;
- `py_compile`: PASS na svih pet verzija;
- Windows PowerShell syntax job: PASS;
- provjere neovisnog `expected_thread_id` i odbijanja nepodudarnog razgovora: uključene u prolazni testni skup.

Tijekom razvoja otkrivene su i ispravljene regresije u testnim očekivanjima, kompatibilnosti izlaznog oblika postojećih desktop akcija i hash-pinnovima staging instalera. Najnoviji testovi potvrđuju da nova akcija zahtijeva valjani očekivani ID te odbija slanje kada ID iz aktivnog URL-a nije jednak neovisno predanom ID-u.

CI potvrđuje Python testove, sintaksu i konzistentnost pinova. Ne potvrđuje stvarni UI Automation AutomationId, URL dohvat ni ponašanje Chrome prozora na Lenovo računalu.

## 5. Granice i očuvanje stabilnog sustava

- Nije mijenjana grana `main`.
- Nije mijenjana stabilna desetominutna aktivacija, njezina skripta, Windows Task Scheduler, Bridge staging instalacija ni lokalna konfiguracija.
- Nije izvršena instalacija na Lenovo računalu.
- Postojeća akcija `open_new_chatgpt_window_and_send` ostaje neizmijenjena.
- Postojeća akcija `type_text_and_enter` ostaje neizmijenjena.
- Prototip se ne smije automatski usvojiti samo zato što CI prođe.

## 6. Otvoreni prihvatni testovi

Prije bilo kakvog lokalnog staging usvajanja potrebno je, na odvojenoj staging kopiji i uz postojeći stabilni postupak netaknut:
1. očitati stvarni UIA AutomationId adresne trake na trenutačnoj Chrome verziji; potvrditi da je to doista `omnibox`;
2. dobiti očekivani thread ID iz pouzdanog lokalnog zapisa, ne iz trenutačnog omniboxa;
3. potvrditi da aktivni postojeći razgovor ima `/c/<thread-id>` putanju i da se ID točno podudara s neovisno spremljenim očekivanim ID-em;
4. poslati bezopasnu testnu poruku i potvrditi da se pojavila u istom razgovoru;
5. provjeriti da se URL/thread ID nije promijenio i da nije otvoren novi prozor;
6. provjeriti da se pri nedostajućem/nevaljanom očekivanom ID-u, početnoj ChatGPT stranici, drugoj domeni, nečitljivom URL-u, pogrešnom ID-u ili dvosmislenom UIA stablu ne šalje ništa;
7. ponoviti test u dva odvojena ciklusa i sačuvati Bridge potvrde.

Ako Chrome UIA ne izlaže stabilan i jedinstven `omnibox` ili stvarna putanja nije podržana, prototip treba ostati neinstaliran i prilagoditi ga na temelju stvarno opaženog UIA stabla.

## 7. Sljedeći korak

Pokrenuti GitHub CI na ovoj izoliranoj grani i pregledati svaki testni rezultat. Ako CI prođe, zadržati status `CI-verified / local-UIA-unverified`. Tek nakon toga planirati zasebnu, nadziranu Lenovo staging provjeru. Stabilna desetominutna aktivacija ostaje nepromijenjena do eksplicitne odluke nakon dokaza.

**Zaključak:** ovo je prvi izolirani prototip koji semantički razlikuje nastavak postojećeg razgovora od pukog slanja poruke na ChatGPT host. Još nije potvrđen u stvarnom Windows/Chrome okruženju i nije aktivan.
