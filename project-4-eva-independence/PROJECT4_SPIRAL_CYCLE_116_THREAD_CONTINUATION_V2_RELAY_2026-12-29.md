# Projekt 4 — Spiralni sustav napretka Eve, ciklus 116

Datum: 2026-12-29  
Polazna točka: PR #282 / Spiralni ciklus 115, head \`25612bf164b1c58068122207555f21799cb8846e\`  
Radna grana: \`research/project4-thread-continuation-v2-relay-cycle116-2026-12-29\`

## 1. Novi cilj

Ciklus 38 ranije je izradio provenance-checked adapter za nastavak postojećeg ChatGPT razgovora, a kasniji ciklusi izradili su zaseban Bridge v2 staging relay. Nedostajao je uski sloj koji ih povezuje bez uključivanja stabilnog ActivationConsumera.

## 2. Izolirana dopuna

Dodana je \`thread_continuation_relay.py\`:

- gradi isključivo v2 \`desktop_action\` zadatak za \`continue_existing_chatgpt_thread_and_send\`;
- \`expected_thread_id\` čita iz prethodno potvrđenog lokalnog stanja, nikad iz aktivnog prozora ili proizvoljnog argumenta;
- odbija nedostajuće/zastarjelo stanje, pogrešnu akciju, nevaljani task ID, tekst i rok;
- šalje zadatak samo preko injektiranog staging relay klijenta;
- čita samo korelirani rezultat s istim task ID-em;
- razlikuje \`success\`, \`error\`, \`expired\` i \`timeout\`; \`queued\` nikad ne predstavlja uspješno izvršenje;
- ne uvodi fallback na novi ChatGPT prozor i ne ponavlja neuspjeli desktop zadatak automatski.

## 3. Regresije

Novi testovi koriste memorijski Git adapter i stvarni \`StagingBridgeTaskRelay\` validator:

- točan v2 continuation task iz potvrđenog thread stanja;
- isključivo \`requests-v2\` / \`results-v2\`, bez dodira stabilnih \`requests\` / \`results\`;
- identičan duplikat idempotentan, konfliktni isti ID odbijen bez overwritea;
- missing/stale thread state ne stvara task;
- pogrešna desktop akcija i nevaljani TTL odbijeni;
- timeout i expiry ostaju različiti statusi;
- Bridge error nije prikazan kao uspjeh;
- uspjeh se prihvaća samo uz isti task ID i \`desktop_action\` operaciju.

## 4. Zaštitne granice

- Samo staging adapter i testovi; nije povezan s \`ActivationConsumer\`.
- Nije pozvan stvarni Bridge, Chrome/UIA ni desktop action.
- Nije mijenjan Task Scheduler, stabilna desetominutna aktivacija, instalacija, lokalna konfiguracija, SQLite ili Ollama.
- Nema izmjena na \`main\`, nema mergea ni lokalne instalacije.
- Nema novih ovisnosti, tajni, plaćenih servisa ili financijskih aktivnosti.

## 5. Exact-head verification

- Final exact head: `d7dab349cf00ddeb339e57e72785ffdc78f5e486`.
- GitHub Actions PR run `52598328980`: all jobs passed (Python 3.10–3.14 and Windows/PowerShell).
- Windows PowerShell job explicitly executed the new thread-continuation adapter suite: 7 tests passed.
- Windows PowerShell job explicitly executed the new staging relay integration suite: 11 tests passed.
- Existing Windows suites also passed: response-temp 20, staging relay 27, strict JSON 8, local Bridge 28, GPT inbox 90; PowerShell syntax passed under both supported PowerShell checks.
- The full Python 3.10 suite on the preceding code-equivalent head passed 411 tests (42 expected skips); the final head adds only Windows test coverage and documentation.

An initial CI attempt caught two test-fixture errors (stale-state setup violated the state writer's monotonicity rule; the mismatch test queried a nonexistent queued task). Both fixtures were corrected based on the exact logs, and the final exact-head run passed. No production behavior was changed to silence the failures.

Uspjeh CI-ja potvrđuje samo izolirani protokolni adapter, ne i stvarno Lenovo izvršenje ili nastavak razgovora.

**Sljedeći stvarni integracijski prag:** zasebno testirati consumer → staging relay → lokalni Bridge → potvrđeni postojeći ChatGPT razgovor na Lenovo računalu, uz nadzor. Do tada stabilni consumer ostaje netaknut.
