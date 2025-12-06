# Documento di Inizio Progetto: Sistema di Trascrizione Intelligente

**Data:** 28 Novembre 2025  
**Autore:** Gemini Agent  
**Progetto:** Automazione Trascrizione AI (Google Ecosystem + LangGraph)

## 1. Obiettivo del Progetto
Creare un sistema automatizzato locale che monitora una cartella specifica, rileva nuovi file audio/video (MP3, MP4), li elabora utilizzando l'intelligenza artificiale di Google (Gemini/Vertex AI) orchestrata tramite LangGraph, e salva la trascrizione risultante in una cartella di output.

## 2. Architettura Tecnica

### Stack Tecnologico
*   **Linguaggio:** Python 3.11+
*   **Orchestrazione Agenti:** **LangGraph** (per gestire il flusso di lavoro, la gestione degli errori e potenziali passaggi di raffinamento).
*   **AI Engine (Strategia di Trascrizione):** **Google Gemini 1.5 Flash**.
    *   *Motivazione:* Utilizzo delle capacità multimodali native. Non si usa un motore Speech-to-Text intermedio (come Whisper), ma si passa l'audio direttamente al modello LLM.
    *   *Vantaggi:* Gestione nativa di file lunghi (fino a 1M token), identificazione dei parlanti (speaker diarization) tramite prompt, velocità di esecuzione elevata.
*   **Libreria Client:** `google-generativeai` (Google AI Python SDK).
*   **Monitoraggio File System:** `watchdog` (libreria Python per rilevare i nuovi file nella cartella input).
*   **Manipolazione Audio:** `ffmpeg` (per eventuale conversione o compressione pre-invio).

### Struttura File System
```text
/Users/federicomocchi/Desktop/Trascrizioni/
├── input/       <-- Qui trascini i file .mp3 o .mp4
├── output/      <-- Qui compaiono i file .txt o .md trascritti
├── src/         <-- Codice sorgente Python
├── logs/        <-- Log degli errori e delle attività
└── .env         <-- Chiavi API (Google API Key)
```

## 3. Flusso di Attività (Workflow)

Il sistema funzionerà come un "demone" in background. Ecco il flusso logico che implementeremo in LangGraph:

1.  **Trigger (Watchdog):** L'utente sposta un file in `input/`. Lo script rileva l'evento `on_created`.
2.  **Nodo 1: Ingestione & Upload (Google File API):**
    *   Verifica formato (MP3/MP4).
    *   Caricamento del file audio sui server temporanei di Google tramite `genai.upload_file()`.
    *   Attesa che lo stato del file sia `ACTIVE` (pronto per l'inferenza).
3.  **Nodo 2: Trascrizione Intelligente (Gemini 1.5 Flash):**
    *   Costruzione del prompt: *"Ascolta questo file audio. Genera una trascrizione fedele, identificando i diversi parlanti (Speaker A, Speaker B, ecc.) e andando a capo ogni volta che cambia il parlante."*
    *   Invocazione `model.generate_content([prompt, audio_file])`.
4.  **Nodo 3: Post-Processing & Pulizia:**
    *   Estrazione del testo dalla risposta.
    *   Eliminazione del file temporaneo dai server Google (`file.delete()`) per privacy e pulizia.
5.  **Nodo 4: Salvataggio:**
    *   Scrittura del file di testo in `output/` con lo stesso nome del file originale (es. `meeting.mp3` -> `meeting.txt`).
    *   Spostamento del file originale locale in una cartella `processed/` (opzionale).

## 4. Pianificazione delle Fasi (Roadmap)

### Fase 1: Setup Ambiente (Immediato)
*   Creazione struttura cartelle (Fatto).
*   Inizializzazione ambiente virtuale Python (`venv`).
*   Installazione dipendenze (`langgraph`, `langchain-google-genai`, `watchdog`).
*   Acquisizione Google API Key.

### Fase 2: Sviluppo Agente LangGraph
*   Definizione dello `State` (stato del grafo: path file locale, URI file remoto, testo trascritto).
*   Creazione dei Nodi: `upload_audio`, `transcribe_audio`, `save_transcript`.
*   Test isolato con un file manuale.

### Fase 3: Automazione (Watcher)
*   Sviluppo dello script "Observer" che gira in loop e inietta i file nel grafo di LangGraph appena vengono rilevati.

### Fase 4: Test e Deploy
*   Test con file MP3 e MP4 di diverse dimensioni.
*   Affinamento del prompt per la qualità della trascrizione.

## 5. Requisiti Prerequisiti
*   Account Google Cloud o Google AI Studio per ottenere la API KEY.
*   `ffmpeg` installato sul sistema (macOS: `brew install ffmpeg`).

---
*Documento generato automaticamente per l'avvio del progetto.*