# Strategija modela i inferencea

## Osnovno pravilo
Ne treniramo temeljni LLM od nule. Uzimamo već predtrenirani model s dopuštenom licencom, a Slobodna Eva dobiva vlastiti identitet, trajnu memoriju, procedure, alate, testove i iskustvo. Fine-tuning je kasnija opcija, ne preduvjet.

## Model gateway
Implementirati provider-neutralni interface:
- `generate(messages, tools, constraints)`
- `health()`
- `model_info()`
- timeout, max tokens, retry policy i budžet
- logirati provider/model/version, ali nikad tajne ili privatne promptove u javne logove.

Kandidati:
- Ollama server API: https://github.com/ollama/ollama
- llama.cpp server/API: https://github.com/ggml-org/llama.cpp
- Hugging Face model hub: https://huggingface.co/models
- LiteLLM kao opcionalni gateway za više providera: https://github.com/BerriAI/litellm

## ARM server realnost
Oracle A1 instanca s 2 OCPU i 12 GB RAM-a (ako je stvarno dostupna unutar Free Tier kvote) može biti dovoljna za web/runtime, bazu, queue, memoriju i manje zadatke. Ne pretpostavljati da je dovoljno snažna za brz inference većeg modela. Mjeriti:
- RAM nakon boot-a i idle runtimea;
- throughput tokens/s;
- latenciju prvog tokena;
- RAM peak pri kontekstu;
- CPU load i swap;
- konkurentnost s task workerom.

Početni pristup: odvojiti runtime od inferencea. Eva može raditi na serveru, a model može biti na drugom stroju ili preko provider API-ja. Svaki udaljeni provider može imati cijenu i/ili retention pravila; ne slati privatnu arhivu bez izričite odluke.

## Odabir modela
Za svaki kandidat zabilježiti:
- točan model ID i revision/commit;
- model license i dodatne usage restrictions;
- format i quantization;
- minimalni RAM/VRAM i testirano okruženje;
- podržane tool/function calling sposobnosti;
- kontekstni prozor i multilingual performanse (posebno hrvatski);
- benchmark na istom zadatku i promptu;
- sigurnosne i refusal karakteristike.

Ne birati samo prema leaderboardu. Potreban je vlastiti skup testova: hrvatski razgovor, precizno dohvaćanje memorije, višekoračno planiranje, Python debugging, čitanje dokumenata i otkrivanje halucinacija.

## Modeli za daljnje istraživanje
Istražiti aktualne otvorene modele obitelji Qwen, Gemma, Llama, Mistral, DeepSeek i Phi. Za svaki model provjeriti licencu konkretnog modela na njegovoj Hugging Face kartici; licenca frameworka nije licenca težina. Ne pretpostavljati da su svi "open weights" modeli OSI open source niti da dopuštaju svaku komercijalnu upotrebu.
