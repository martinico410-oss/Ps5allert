# PS5 Alert

Monitor dimostrativo per le pagine di ricerca dei negozi italiani. Cerca possibili riferimenti a PS5 Digital e prezzi entro 450 € e invia avvisi Telegram.

## Prima di avviarlo

Nel repository GitHub, vai in **Settings → Secrets and variables → Actions** e crea due repository secrets:

- `BOT_TOKEN`: token di BotFather
- `TELEGRAM_CHAT_ID`: ID numerico ottenuto da @userinfobot

Non inserire mai questi valori nei file del progetto o in messaggi pubblici.

## Installazione

Carica nella cartella principale del repository:
- `main.py`
- `requirements.txt`
- la cartella `.github/workflows/` con `monitor.yml`

Poi apri **Actions** nel repository, abilita i workflow se GitHub lo richiede e seleziona **Monitor PS5 → Run workflow** per il primo test.

## Limiti importanti

- Il controllo programmato è ogni 30 minuti circa; GitHub può ritardare gli avvii.
- I negozi possono cambiare le pagine, richiedere JavaScript o bloccare richieste automatiche. Alcuni controlli potrebbero quindi non funzionare.
- La ricerca è basata sul testo delle pagine e può generare falsi positivi: il prezzo trovato potrebbe riferirsi a un accessorio, a un'altra versione o a un venditore terzo.
- Il limite di 450 € è un filtro indicativo sulla pagina. Spedizione, condizione nuova, venditore, modello esatto e disponibilità vanno verificati sul sito prima dell'acquisto.
- Non effettua acquisti, non inserisce dati di pagamento e non aggira CAPTCHA o protezioni dei negozi.

Se ricevi troppi avvisi o risultati non pertinenti, interrompi il workflow e affina i controlli prima di usarlo come sistema di acquisto.
