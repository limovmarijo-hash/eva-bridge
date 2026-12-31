# Projekt 4 — Spiralni ciklus 222: revizija porijekla identiteta i granice aktivacije istog razgovora

Datum: 2026-12-31 (Europe/Zagreb)  
Polazni razvojni head: `5110400264bb3c7cb939460726e14b6e1bdbe132` (PR #496, ciklus 221)  
Opseg: read-only revizija postojećeg UIA probea, potvrde thread identiteta i puta aktivacije. Bez izmjena produkcijskog koda.

## 1. Neovisno potvrđeno stanje

- PR #496 ostaje Draft/open/unmerged. Exact-head GitHub Actions: 6/6 uspješnih poslova (Python 3.10–3.14 i PowerShell).
- PR #495 ostaje Draft/open/unmerged. Exact-head GitHub Actions: 6/6 uspješnih poslova.
- Za Projekt 2 PR #494 exact-head `946c0a4db95d014793e1320cee9cac57be541894`: 48 check-runs, 44 success, 4 skipped, 0 failure; Windows i Python 3.10–3.14. Windows testni log potvrđuje 50/50 testova.
- `main` je ponovno dohvaćen na `24fddee8897894127caff9e29293e08325443023`. GitHub API pritom izričito vraća `protected = false` i isključene obvezne statusne provjere. Zato se zabrana mergea u ovom radu provodi kao strogo operativno pravilo, a ne kao tehnički nametnuta branch protection postavka. Nema mergea.

## 2. Trenutačna granica read-only UIA probea

`project-4-eva-independence/Inspect-EvaExistingChatSession.ps1`:
- provjerava identitet foreground HWND-a, PID-a i instance procesa prije serijalizacije;
- odbacuje kandidata kada se foreground prozor promijeni;
- URL-om izvedeni thread ID ostaje samo kandidat;
- izlaz eksplicitno postavlja `thread_id_candidate_is_trusted = false`, `thread_identity_verified = false`, `send_authorized = false`, `read_only = true` i `message_sent = false`.

Zaključak: ovaj probe može pomoći u dijagnostici prozora, ali njegov rezultat sam po sebi ne smije autorizirati slanje.

## 3. Postojeći izvor potvrđenog thread stanja

- `Start-Eva-HandoffActivation.ps1` pronalazi novootvoreni Chrome prozor s ChatGPT naslovom, provjerava stabilnost prozora, vlasnički PID i klasu prozora te čita ChatGPT omnibox.
- Thread ID uzima prije i poslije hvatanja odgovora i odbija rezultat ako se ID promijeni.
- Odgovor mora sadržavati početni i završni marker s istim correlation ID-em.
- `gpt_activation_consumer.py` provjerava correlation ID, thread ID, odgovor i ograničenje veličine te objavljuje receipt sa statusom `response_received`, thread ID-em i SHA-256 sažetkom odgovora.
- `thread_identity_state.py` prihvaća samo takav potvrđeni receipt, validira event/correlation ID, hash i vrijeme te atomarno sprema minimalno stanje.
- `thread_continuation_adapter.py` čita to spremljeno stanje i priprema Bridge `desktop_action` s akcijom `continue_existing_chatgpt_thread_and_send` i neovisno spremljenim `expected_thread_id`.

Ovo je stvaran postojeći temelj za neovisno porijeklo očekivanog ID-a. Ipak, pregledani adapter nije povezan s `ActivationConsumer` niti je dokazana integracija u stabilnu desetominutnu aktivaciju.

## 4. Kritična razlika u ponašanju aktivacije

Trenutačni `Start-Eva-HandoffActivation.ps1` izričito pokreće Chrome s `--new-window https://chatgpt.com/`. To je event-driven put koji otvara novi prozor i čeka korelirani odgovor. Nije isto što i cilj aktualne faze: ponovno aktivirati isti postojeći ChatGPT razgovor svakih deset minuta.

Ne smije se zato taj novi-prozor put prikazivati kao dovršena reaktivacija postojećeg razgovora. Ne smije se ni povezati s postojećom stabilnom aktivacijom bez zasebnog dokaza i nadzirane provjere.

## 5. Sljedeći siguran korak — ciklus 223

Na izoliranoj razvojnoj grani definirati i testirati uski koordinator za postojeći razgovor:
1. Očekivani thread ID čita isključivo iz prethodno potvrđenog lokalnog receipt/state zapisa; nikada iz istog aktivnog URL-a koji će zatim biti provjeren.
2. Read-only UIA provjera mora potvrditi isti foreground HWND, vlasnički PID i instancu procesa te kanonski ChatGPT host i točnu putanju razgovora.
3. Svako nepodudaranje, nedostajući ili zastarjeli state, nepotpun UIA inventar ili promjena foreground prozora završava bez slanja.
4. Dispatch ide samo kroz postojeći Bridge `desktop_action` ugovor s `expected_thread_id`; nema otvaranja novog prozora kao fallbacka.
5. Testovi moraju dokazati da se ne poziva dispatcher pri svakoj neuspjeloj provjeri i da se ne mijenjaju `main`, stabilni scheduler, Bridge, Chrome sesija, SQLite ili Ollama.

Dok se ovaj uski put ne dokaže, `thread_identity_verified = false` i `send_authorized = false` ostaju ispravne vrijednosti read-only probea. Ne tvrdi se da je lokalni Lenovo UIA ili stvarni ChatGPT round-trip testiran.

## 6. Granice i odluke

- Nema promjena stabilnog Lenovo runtimea, desetominutnog schedulera, Bridgea, Chrome sesije, SQLite baze ili Ollama modela.
- Nema instalacije, fokusiranja prozora, čitanja sadržaja dokumenta radi ove revizije, slanja poruke ili promjene dozvola.
- Nema plaćenih servisa, novih ovisnosti, tajni, live tradinga ili spajanja PR-ova.
- GitHub CI dokazuje samo testove i parsiranje u CI okruženju; ne dokazuje stvarni lokalni rad.

**Zaključak ciklusa 222:** postoji izolirana osnova za potvrđeni thread state i Bridge continuation adapter, ali aktualni event consumer još koristi novi prozor. Sljedeći razvojni korak mora spojiti postojeći identitet s postojećim razgovorom kroz fail-closed koordinator, bez diranja stabilnog sustava.
