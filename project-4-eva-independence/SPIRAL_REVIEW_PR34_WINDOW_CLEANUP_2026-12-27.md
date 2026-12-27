# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus pregleda PR #34: sigurno zatvaranje prethodnog ChatGPT prozora

Datum: 27.12.2026. (Europe/Zagreb)
Radna grana: research/project4-spiral-cycle-1a6998cf-2026-12-27
Status: statički pregled koda i CI dokaza; bez lokalne instalacije ili promjene stabilne aktivacije.

## 1. Polazna kontrolna točka
- Poznati dobar korisnički potvrđeni checkpoint: `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`.
- Potvrđeni Bridge ciklus `1a6998cfcd2c455289aa439d88969542`: `success`, `completed=true`, Enter nakon teksta, composer fokusiran, prethodni ChatGPT prozor zatvoren; rezultatni zapis navodi 16,89 s.
- Ta potvrda vrijedi za taj pojedinačni Bridge zadatak. Ne dokazuje trenutno stanje Windows Task Schedulera ni buduće cikluse.

## 2. Promatrani kandidat
PR #34, "Safely close the previous ChatGPT window after a successful send":
- head commit: `4003eeed5cb3abb0a59d6bc9d88cd959c879ec6c`;
- ciljna grana: poznati checkpoint `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`, ne `main`;
- PR ostaje Draft i nije spojen;
- GitHub Actions provjere za Python 3.10–3.14 i PowerShell sintaksu prikazane su kao uspješne za taj head commit.

## 3. Što je dobro
- Prije slanja identificira se točno prethodni foreground Chrome prozor i pokušava se potvrditi ChatGPT identitet.
- Novi HWND mora ostati foreground prije slanja i prije cleanup-a.
- Zatvaranje koristi graceful WM_CLOSE, ne prekida Chrome proces.
- Cleanup se izvršava tek nakon Enter slanja.
- Neuspjeh cleanup-a odvojen je od uspjeha slanja kako se poruka ne bi ponovno slala samo zato što stari prozor nije zatvoren.
- Instalacijski skript cilja izolirani staging direktorij, provjerava staging marker i SHA-ove, radi backup, compile/test i restart staging zadatka. To ipak nije dokaz da je instalacija sigurna za trenutačni lokalni raspored bez zasebne provjere.

## 4. Pronađeni sigurnosni nedostatak — zaustavna točka
U `_open_new_chatgpt_window()` ChatGPT URL starog prozora provjerava se prije pokretanja novog prozora. U `_close_previous_chatgpt_window()` neposredno prije WM_CLOSE provjeravaju se HWND, vidljivost, Chrome klasa i PID, ali ne i trenutačni URL/aktivni tab starog prozora.

Ako se tijekom vremena između te dvije faze stari prozor navigira na drugu stranicu ili se aktivni tab promijeni, isti HWND/PID/klasa mogu ostati valjani. Tada bi cleanup mogao zatvoriti Chrome prozor koji više nije ChatGPT. To je suprotno zahtjevu da se ne zatvaraju nepovezani prozori.

### Poduzeta radnja
Na PR #34 ostavljen je pregledni komentar (GitHub comment ID `8132511311`) sa zahtjevom da se trenutačni URL točno tog starog prozora ponovno provjeri neposredno prije WM_CLOSE. Ako URL nije dostupan, nejasan ili nije `chatgpt.com` / `chat.openai.com`, cleanup mora biti preskočen i prijavljen kao neizvršen. Dodati regresijske testove za promijenjeni URL, ne-ChatGPT tab i nedostupni URL. Uspjeh slanja mora ostati sačuvan bez ponavljanja poruke.

## 5. Spiralna odluka
- Promatrati: uspješni prethodni checkpoint i novi PR.
- Usporediti: nova funkcionalnost je odvojena od poznate osnovne putanje, ali identitet starog prozora nije potpuno ponovno potvrđen u trenutku zatvaranja.
- Ograničiti promjenu: zatražena je samo dodatna provjera identiteta neposredno prije zatvaranja i pripadajući regresijski testovi.
- Testirati: postojeći CI je uspješan za objavljeni head, ali ne pokriva još pronađeni scenarij promjene aktivnog URL-a.
- Verificirati: pregledni komentar je objavljen; izmjena i novi testovi još nisu napravljeni ni potvrđeni.
- Očuvati: PR ostaje Draft; ne spajati ga i ne instalirati dok se nedostatak ne riješi i ponovno ne testira.

## 6. Zaštita stabilnog sustava
U ovom ciklusu nije korišten lokalni EVA Bridge/PowerShell pristup jer nije dostupan u ovoj ChatGPT sesiji. Nisu mijenjani:
- stabilna desetominutna aktivacija ni njezine datoteke, zadaci, konfiguracije ili dozvole;
- `main`, stabilni Bridge, lokalna SQLite baza, Ollama ili modeli;
- Chrome prozori ili Windows Task Scheduler.
Nije pokrenuta nova aktivacija niti instalacijski skript.

## 7. Sljedeći kontrolirani korak
Pričekati popravak u zasebnoj razvojnoj grani, zatim ponovno pregledati diff, regresijske testove i CI. Nakon toga zasebno procijeniti staging instalaciju; ne dirati poznatu dobru desetominutnu aktivaciju. Ako se identitet starog prozora ne može dokazati u trenutku zatvaranja, sigurniji ishod je ne zatvarati ga.


## 8. Dodatna pasivna provjera kontinuiteta — šest uzastopnih ciklusa

Nakon izrade ove kontrolne točke pregledani su odgovarajući zahtjevi na `requests-v2` i rezultati na `results-v2`. Za svih šest task ID-eva zahtjev i rezultat podudaraju se, a rezultat navodi `status=success`, `enter_sent_after_text=true`, `composer_focused=true`, `window_cleanup_success=true` i 859 poslanih tekstualnih jedinica:

| UTC vrijeme zahtjeva | Task ID | Završetak UTC | Trajanje (s) | Rezultat |
|---|---|---|---:|---|
| 22:01 | `1a6998cfcd2c455289aa439d88969542` | 22:01:31 | 16,890 | success |
| 22:11 | `9ded609222394d2981a427af53600cea` | 22:11:27 | 17,124 | success |
| 22:21 | `8b2c497fd8d547daac80c3855b5259a1` | 22:21:47 | 16,823 | success |
| 22:31 | `b23e5c99811740eca2dfd4411d37f0c9` | 22:31:41 | 16,915 | success |
| 22:41 | `0229188615cb4b31a6f0dcc24edb8c9f` | 22:41:27 | 16,742 | success |
| 22:51 | `21efbc048d654f719a834f287ad4c9c4` | 22:51:28 | 18,635 | success |

To je snažniji dokaz ponovljivosti nego jedan izolirani ciklus: šest uzastopnih rezultata u razmacima od deset minuta ima jednaka ključna polja uspjeha. I dalje je to dokaz zabilježenih Bridge zahtjeva/rezultata, ne izravan nadzor Task Schedulera ili jamstvo budućih ciklusa.

Za korisnikov ID `21efbc048d654f719a834f287ad4c9c4` potvrđen je i puni rezultat: 859 tekstualnih jedinica, Enter nakon teksta, composer fokusiran, novi prozor ostao foreground, prethodni prozor zatvoren, trajanje 18,635 s.

Ova provjera bila je isključivo čitanje GitHub zapisa. Nije dodan novi zadatak, nije izvršena aktivacija iz ove sesije i nije diran lokalni raspored.
