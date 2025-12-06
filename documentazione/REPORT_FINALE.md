# Report Finale di Progetto: Assistente Intelligente per Trascrizioni

**Data di Rilascio:** 28 Novembre 2025  
**Versione:** 1.0  
**Autore:** Gemini Agent per Federico Mocchi

---

## 1. Executive Summary
Il progetto ha realizzato un sistema di automazione "Always-On" per la gestione di file audio. L'obiettivo è trasformare registrazioni grezze (meeting, appunti vocali, lezioni) in documenti Word strutturati e azionabili, senza intervento manuale oltre al trascinamento del file in una cartella.

Il sistema non si limita a trascrivere, ma agisce come un **Assistente Esecutivo Virtuale**: ascolta, riassume, estrae i punti chiave, identifica i task (To-Do) e formatta tutto in un documento professionale.

## 2. Architettura del Sistema

### Struttura delle Directory
La root del progetto è organizzata per separare chiaramente i dati (input/output) dalla logica (src) e dalla documentazione.

```text
Trascrizioni/
├── input/              <-- PUNTO DI INGRESSO: Qui trascini i file audio (.mp3, .m4a, .mp4)
├── output/             <-- PUNTO DI USCITA: Qui compaiono i report Word (.docx)
├── documentazione/     <-- Manuali e report di progetto
├── src/                <-- Codice sorgente (Il "motore" del sistema)
│   ├── agent.py        <-- Logica dell'AI (LangGraph, Prompting, Salvataggio)
│   └── main.py         <-- Il "Watcher" che osserva la cartella
├── venv/               <-- Ambiente virtuale Python (Librerie)
├── .env                <-- File di configurazione (API Key - NON CONDIVIDERE)
└── requirements.txt    <-- Lista dipendenze tecniche
```

### Stack Tecnologico
1.  **Linguaggio:** Python 3.11+
2.  **Motore AI:** **Google Gemini 2.5 Flash** (scelto per velocità, finestra di contesto ampia e capacità multimodale nativa).
3.  **Orchestrazione:** **LangGraph** (gestisce il flusso: Upload -> Analisi -> Salvataggio).
4.  **Monitoraggio:** `watchdog` (rileva in tempo reale i nuovi file nella cartella input).
5.  **Conversione Documentale:** `pypandoc` (converte il Markdown generato dall'AI in file `.docx` nativi).
6.  **Client API:** `google-generativeai` (SDK ufficiale Google).

## 3. Flusso di Lavoro Automatizzato

Il sistema opera secondo un flusso sequenziale innescato da un evento:

1.  **Trigger (Rilevamento):** L'utente inserisce un file in `input/`. Lo script `main.py` lo intercetta.
2.  **Fase 1: Upload Sicuro:** Il file viene caricato sulla cache temporanea dei server Google (File API).
3.  **Fase 2: Analisi Cognitiva (Gemini 2.5):**
    *   Il modello "ascolta" l'audio.
    *   Applica un Prompt Ingegnerizzato per estrarre: Titolo, Sintesi, Punti Chiave, To-Do List.
    *   Esegue la trascrizione integrale con diarizzazione (Speaker A/B).
4.  **Fase 3: Generazione Documento:**
    *   Il testo generato viene convertito in formato Word (`.docx`).
    *   Il file di testo grezzo (`.txt`) viene scartato per pulizia.
5.  **Fase 4: Pulizia:** Il file temporaneo viene rimosso dai server Google per garantire la privacy e risparmiare spazio.

## 4. Struttura del Report Generato

Ogni file `.docx` prodotto segue rigorosamente questo schema:

*   **Intestazione:** Titolo Creativo Generato + Nome File Originale + Data Elaborazione.
*   **Sintesi Dettagliata:** Un riassunto discorsivo e professionale del contenuto.
*   **Punti Chiave:** Elenco puntato dei concetti fondamentali (con parole chiave in grassetto).
*   **To-Do / Azioni Richieste:** Lista chiara delle attività da svolgere estratte dalla conversazione.
*   **Trascrizione Integrale:** Il testo completo, diviso per parlanti.

## 5. Guida all'Uso

### Avvio del Sistema
Per attivare l'assistente, aprire il terminale e lanciare il seguente comando:

```bash
cd "/Users/federicomocchi/Desktop/Trascrizioni" && ./venv/bin/python3 src/main.py
```

Lasciare il terminale aperto (si può minimizzare). Finché il terminale mostra `--- MONITORAGGIO ATTIVO ---`, il sistema lavora.

### Trascrizione
1.  Prendere un file audio (MP3, M4A, MP4).
2.  Trascinarlo nella cartella `Trascrizioni/input`.
3.  Attendere (il tempo varia in base alla lunghezza del file).
4.  Aprire la cartella `Trascrizioni/output` per trovare il documento Word pronto.

### Risoluzione Problemi Comuni
*   **Il sistema non parte:** Verificare di aver attivato l'ambiente virtuale o usare il percorso completo `./venv/bin/python3`.
*   **Errore API:** Controllare che la chiave nel file `.env` sia valida.
*   **File non rilevato:** Assicurarsi che il file sia stato *spostato* o *creato* mentre il monitoraggio era attivo. I file già presenti all'avvio non vengono processati automaticamente (basta toglierli e rimetterli).

## 6. Manutenzione
*   **Aggiornamento Prompt:** Modificare il file `src/agent.py` nella funzione `transcribe_node` per cambiare il modo in cui l'AI analizza il testo.
*   **Modifica Modello:** Sempre in `src/agent.py`, si può cambiare `"gemini-2.5-flash"` con modelli futuri (es. `"gemini-3.0"`).

---
*Progetto completato e collaudato.*
