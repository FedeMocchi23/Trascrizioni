import os
import time
import subprocess
import shutil
import google.generativeai as genai
from dotenv import load_dotenv
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
import pypandoc
from datetime import datetime
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
import socket

# Carica le variabili d'ambiente (API Key)
load_dotenv()

# Configura la chiave API di Google
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY non trovata nel file .env")

genai.configure(api_key=GOOGLE_API_KEY)

# --- Definizione dei Prompt Templates ---
PROMPT_TEMPLATES = {
    "meeting_report": """
        Sei un assistente esecutivo esperto. Il tuo compito è ascoltare la registrazione e creare un report professionale, chiaro e azionabile.
        
        Genera un documento Markdown strutturato ESATTAMENTE in questo modo:

        # [Crea qui un Titolo Creativo e Riassuntivo del Contenuto]
        **File Originale:** {filename}
        **Data Elaborazione:** {today_str}

        ## Sintesi Dettagliata
        Scrivi un riassunto discorsivo e approfondito di ciò che è stato detto. Non essere sintetico, ma spiega bene i concetti, rielaborando il testo per renderlo scorrevole e professionale.

        ## Punti Chiave
        * Estrai i concetti fondamentali in un elenco puntato.
        * Usa il grassetto per le parole chiave.

        ## To-Do / Azioni Richieste
        * Elenca chiaramente tutte le attività, i compiti o i prossimi passi menzionati nella registrazione.
        * Se ci sono scadenze o responsabili citati, includili.
        * Se non ci sono azioni, scrivi "Nessuna azione specifica rilevata".

        ---
        ## Trascrizione Integrale
        Qui riporta la trascrizione fedele di tutto il parlato.
        * Distingui i parlanti come **Speaker A**, **Speaker B**, ecc.
        * Vai a capo quando cambia il parlante.
        * Segnala parti incomprensibili con *[incomprensibile]*.
    """,
    
    "full_transcript": """
        Sei un trascrittore professionista. Il tuo unico compito è trascrivere fedelmente la registrazione fornita.
        
        Genera un documento Markdown contenente SOLO la trascrizione.

        # Trascrizione: {filename}
        **Data:** {today_str}

        ---
        
        Riporta qui la trascrizione integrale e verbatim del parlato.
        * Identifica i parlanti (Speaker 1, Speaker 2, etc.).
        * Mantieni un formato pulito e leggibile.
    """,
    
    "summary_only": """
        Sei un analista esperto. Ascolta la registrazione e produci una sintesi esecutiva di alto livello.
        
        Genera un documento Markdown strutturato così:

        # Executive Summary: {filename}
        **Data:** {today_str}

        ## Concetti Principali
        Descrivi in modo discorsivo e approfondito i temi trattati.

        ## Conclusioni
        Riassumi le conclusioni o le decisioni prese.
    """,
    
    "gregghy_source": """
        Sei un ghostwriter esperto. Il tuo obiettivo è trasformare questa registrazione in una bozza di capitolo per un libro o un articolo.
        
        Genera un documento Markdown pronto per essere elaborato ulteriormente.
        
        # {filename} (Bozza)
        
        Scrivi il contenuto in forma narrativa, trasformando il parlato in prosa ben strutturata. 
        Organizza il testo in paragrafi coerenti con sottotitoli se necessario.
        Evita lo stile "Botta e risposta", preferisci una narrazione fluida dei concetti esposti.
    """
}

# --- 1. Definizione dello Stato ---
class AgentState(TypedDict):
    local_file_path: str
    transcription_mode: str # 'meeting_report', 'full_transcript', 'summary_only', 'gregghy_source'
    integration_target: Optional[str] # Path della cartella di input di Gregghy (o altro tool)
    
    upload_file_path: Optional[str] 
    remote_file_uri: Optional[str] 
    remote_file_name: Optional[str] 
    transcription_text: Optional[str] 
    error: Optional[str]      

# --- 2. Definizione dei Nodi ---

def upload_file_node(state: AgentState):
    """Carica il file audio locale sui server temporanei di Google. Converte video in audio se necessario."""
    print(f"--- Uploading file: {state['local_file_path']} ---")
    try:
        local_path = state['local_file_path']
        if not os.path.exists(local_path):
            return {"error": f"File non trovato: {local_path}"}

        upload_path = local_path
        
        # Controllo se è un video da convertire
        filename_lower = local_path.lower()
        if filename_lower.endswith(('.mov', '.mp4', '.mkv')):
            print("Rilevato file video. Estrazione audio in corso...")
            audio_path = local_path + ".mp3"
            try:
                # Comando ffmpeg per estrarre audio
                command = [
                    "ffmpeg", "-y", 
                    "-i", local_path,
                    "-vn", 
                    "-acodec", "libmp3lame", 
                    "-q:a", "2", 
                    audio_path
                ]
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"Audio estratto con successo: {audio_path}")
                upload_path = audio_path
            except subprocess.CalledProcessError as e:
                print(f"Errore conversione ffmpeg, si tenterà upload del video originale: {e}")
                upload_path = local_path

        @retry(wait=wait_exponential(multiplier=1, min=4, max=10), stop=stop_after_attempt(5),
               retry=retry_if_exception_type((OSError, TimeoutError, socket.timeout)),
               reraise=True)
        def _upload_file_with_retries(path):
            print(f"Tentativo di upload di {path}...")
            myfile = genai.upload_file(path)
            print(f"Upload di {path} completato.")
            return myfile

        try:
            myfile = _upload_file_with_retries(upload_path)
        except Exception as e:
            return {"error": f"Errore in upload dopo {5} tentativi: {str(e)}"}
        
        print("Attendendo elaborazione file lato Google...")
        while myfile.state.name == "PROCESSING":
            time.sleep(2)
            myfile = genai.get_file(myfile.name)
            
        if myfile.state.name != "ACTIVE":
            return {"error": f"Upload fallito. Stato file: {myfile.state.name}"}

        print(f"File caricato con successo: {myfile.uri}")
        
        return {
            "remote_file_uri": myfile.uri, 
            "remote_file_name": myfile.name,
            "upload_file_path": upload_path, 
            "error": None
        }
    except Exception as e:
        return {"error": f"Errore in upload: {str(e)}"}

def transcribe_node(state: AgentState):
    """Invia il file caricato a Gemini 2.5 Flash per l'analisi completa."""
    print("--- Starting Analysis & Transcription ---")
    if state.get("error"):
        return {} 

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        today_str = datetime.now().strftime("%d/%m/%Y")
        filename = os.path.basename(state['local_file_path'])
        
        # Selezione Prompt
        mode = state.get("transcription_mode", "meeting_report")
        template = PROMPT_TEMPLATES.get(mode, PROMPT_TEMPLATES["meeting_report"])
        
        prompt = template.format(filename=filename, today_str=today_str)
        
        print(f"Modalità trascrizione: {mode}")
        
        file_ref = genai.get_file(state["remote_file_name"])
        response = model.generate_content([prompt, file_ref])
        
        return {"transcription_text": response.text}
        
    except Exception as e:
        return {"error": f"Errore in trascrizione: {str(e)}"}

def save_node(state: AgentState):
    """Salva il testo su disco (TXT e DOCX) e opzionalmente lo invia a un altro tool."""
    print("--- Saving Output ---")
    if state.get("error"):
        print(f"Errore rilevato: {state['error']}")
        return {}

    try:
        input_path = state['local_file_path']
        filename = os.path.basename(input_path)
        name_without_ext = os.path.splitext(filename)[0]
        
        output_dir = os.path.join(os.path.dirname(os.path.dirname(input_path)), "output")
        
        # Salvataggio DOCX
        output_docx_path = os.path.join(output_dir, f"{name_without_ext}.docx")
        try:
            pypandoc.convert_text(
                state['transcription_text'], 
                'docx', 
                format='md', 
                outputfile=output_docx_path
            )
            print(f"Report Word salvato in: {output_docx_path}")
        except Exception as e_pandoc:
            print(f"Errore creazione Word: {e_pandoc}")
            
        # --- INTEGRAZIONE GREGGHY ---
        integration_target = state.get("integration_target")
        if integration_target and os.path.exists(integration_target):
            print(f"--- Integrazione attiva: Copia verso {integration_target} ---")
            try:
                dest_path = os.path.join(integration_target, f"{name_without_ext}.docx")
                shutil.copy2(output_docx_path, dest_path)
                print(f"✅ File copiato in Gregghy Input: {dest_path}")
            except Exception as e_integ:
                print(f"❌ Errore durante l'integrazione: {e_integ}")
        
        # Pulizia file remoto Google
        if state.get("remote_file_name"):
            print("Eliminazione file temporaneo da Google...")
            genai.delete_file(state["remote_file_name"])

        # Pulizia file temporaneo locale
        upload_path = state.get("upload_file_path")
        if upload_path and upload_path != input_path and os.path.exists(upload_path):
            print(f"Eliminazione file audio temporaneo: {upload_path}")
            os.remove(upload_path)
            
        return {}
        
    except Exception as e:
        return {"error": f"Errore nel salvataggio: {str(e)}"}

# --- 3. Costruzione del Grafo ---
workflow = StateGraph(AgentState)
workflow.add_node("upload", upload_file_node)
workflow.add_node("transcribe", transcribe_node)
workflow.add_node("save", save_node)
workflow.set_entry_point("upload")
workflow.add_edge("upload", "transcribe")
workflow.add_edge("transcribe", "save")
workflow.add_edge("save", END)
app = workflow.compile()