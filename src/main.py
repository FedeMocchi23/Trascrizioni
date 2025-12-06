import time
import os
import sys
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from agent import app
from threading import Thread

# Aggiungi la directory src al path per importare correttamente i moduli se necessario
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Definizione delle cartelle da monitorare
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Path relativo per Gregghy Input
GREGGHY_INPUT_DIR = os.path.abspath(os.path.join(BASE_DIR, "../Gregghy/input"))

class NewFileHandler(FileSystemEventHandler):
    def __init__(self, mode, integration_path=None):
        self.mode = mode
        self.integration_path = integration_path

    def on_created(self, event):
        # Ignora se è una cartella
        if event.is_directory:
            return

        filename = event.src_path
        
        # Controlla l'estensione
        if filename.lower().endswith(('.mp3', '.mp4', '.m4a', '.mov')):
            print(f"\n[RILEVATO] Nuovo file: {filename}")
            
            # Attesa per assicurarsi che il file sia completamente copiato
            time.sleep(2) 
            
            # Avvia l'elaborazione in un thread separato
            thread = Thread(target=self.process_file, args=(filename,))
            thread.start()
            
    def process_file(self, filepath):
        print(f"[START] Avvio elaborazione per: {filepath}")
        print(f"--> Modalità: {self.mode}")
        if self.integration_path:
            print(f"--> Integrazione Gregghy: ATTIVA")

        try:
            # Invoke con i nuovi parametri di stato
            app.invoke({
                "local_file_path": filepath,
                "transcription_mode": self.mode,
                "integration_target": self.integration_path
            }, config={"configurable": {"timeout": 1200}})
            
            print(f"[DONE] Elaborazione completata per: {filepath}")
        except Exception as e:
            print(f"[ERROR] Errore elaborazione {filepath}: {e}")

def get_user_preferences():
    print("\n--- CONFIGURAZIONE TRASCRIZIONE ---")
    print("Seleziona il tipo di output desiderato:")
    print("1. Meeting Report (Default)")
    print("2. Trascrizione Integrale")
    print("3. Solo Sintesi")
    print("4. Gregghy Source (Bozza Capitolo)")
    
    choice = input("Scelta (1-4): ").strip()
    
    modes = {
        "1": "meeting_report",
        "2": "full_transcript",
        "3": "summary_only",
        "4": "gregghy_source"
    }
    selected_mode = modes.get(choice, "meeting_report")
    print(f"Modo selezionato: {selected_mode}")

    integration_path = None
    print("\nVuoi integrare l'output con Gregghy?")
    print(f"(Copierà automaticamente i file DOCX in: {GREGGHY_INPUT_DIR})")
    integ_choice = input("Integrare? (y/n): ").strip().lower()
    
    if integ_choice == 'y':
        if os.path.exists(GREGGHY_INPUT_DIR):
            integration_path = GREGGHY_INPUT_DIR
            print("Integrazione ATTIVATA.")
        else:
            print(f"ATTENZIONE: Cartella Gregghy non trovata in {GREGGHY_INPUT_DIR}. Integrazione disabilitata.")
    
    return selected_mode, integration_path

if __name__ == "__main__":
    # Configurazione Interattiva all'avvio
    mode, integration_target = get_user_preferences()

    # Assicurati che le cartelle esistano
    os.makedirs(INPUT_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    event_handler = NewFileHandler(mode, integration_target)
    observer = Observer()
    observer.schedule(event_handler, INPUT_DIR, recursive=False)
    
    print(f"\n--- MONITORAGGIO ATTIVO ---")
    print(f"Cartella monitorata: {INPUT_DIR}")
    print(f"Trascina qui i file .mp3, .mp4, .m4a per trascriverli.")
    print("Premi Ctrl+C per fermare.")
    
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
