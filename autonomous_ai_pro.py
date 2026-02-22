import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import threading, queue, time, requests, subprocess, os
from datetime import datetime, timedelta

# ---- Kolejka logów ----
bg_queue = queue.Queue()

# ---- Pamięć AI ----
memory = {"notes": [], "todo": [], "timers": []}

# ---- Logowanie ----
def log(text, tab="Terminal"):
    if tab == "Terminal":
        terminal.configure(state='normal')
        terminal.insert(tk.END, f"{text}\n")
        terminal.configure(state='disabled')
        terminal.see(tk.END)
    elif tab == "Logs":
        logs.configure(state='normal')
        logs.insert(tk.END, f"{text}\n")
        logs.configure(state='disabled')
        logs.see(tk.END)
    elif tab == "Schedule":
        schedule_tab.configure(state='normal')
        schedule_tab.insert(tk.END, f"{text}\n")
        schedule_tab.configure(state='disabled')
        schedule_tab.see(tk.END)

# ---- Aktualizacja zakładki Notatki ----
def update_notes_tab():
    notes_tab.configure(state='normal')
    notes_tab.delete(1.0, tk.END)
    if memory["notes"]:
        for i, n in enumerate(memory["notes"],1):
            notes_tab.insert(tk.END, f"{i}. {n}\n")
    else:
        notes_tab.insert(tk.END, "Brak notatek.\n")
    notes_tab.configure(state='disabled')

# ---- Aktualizacja zakładki Todo ----
def update_todo_tab():
    todo_tab.configure(state='normal')
    todo_tab.delete(1.0, tk.END)
    if memory["todo"]:
        for i, n in enumerate(memory["todo"],1):
            todo_tab.insert(tk.END, f"{i}. {n}\n")
    else:
        todo_tab.insert(tk.END, "Brak zadań.\n")
    todo_tab.configure(state='disabled')

# ---- Wykonywanie skryptu w tle ----
def run_script_bg(script_name):
    try:
        result = subprocess.run(["python", script_name], capture_output=True, text=True)
        output = result.stdout if result.stdout else result.stderr
        bg_queue.put(f"[{script_name} output]:\n{output}")
    except Exception as e:
        bg_queue.put(f"[Błąd uruchamiania {script_name}]: {e}")

# ---- Obsługa timerów ----
def check_timers():
    now = datetime.now()
    for t in memory["timers"]:
        if now >= t["time"]:
            log(f"PRZYPOMNIENIE: {t['text']}", tab="Schedule")
    memory["timers"] = [t for t in memory["timers"] if now < t["time"]]
    root.after(1000, check_timers)

# ---- Funkcja komend ----
def run_command(event=None):
    cmd = entry.get().strip()
    entry.delete(0, tk.END)
    if not cmd: return
    log(f">> {cmd}", tab="Terminal")

    # ---- Podstawowe ----
    if cmd == "exit":
        log("AI shutting down...", tab="Logs")
        root.quit()
    elif cmd == "help":
        log("Komendy: help, exit, echo TEXT, note TEXT, notes, todo ADD/SHOW, timer SET/SHOW, code LANGUAGE CODE, run SCRIPT, internet URL, update, greet, add/subtract/multiply/divide, search QUERY", tab="Terminal")
    
    elif cmd.startswith("echo "):
        log(cmd[5:], tab="Terminal")
    
    elif cmd.startswith("note "):
        memory["notes"].append(cmd[5:])
        log(f"Notatka dodana: {cmd[5:]}", tab="Logs")
        update_notes_tab()
    
    elif cmd == "notes":
        update_notes_tab()
    
    # ---- Todo ----
    elif cmd.startswith("todo "):
        parts = cmd.split(" ",1)
        if len(parts) < 2:
            log("Użycie: todo ADD/SHOW", tab="Terminal")
        else:
            if parts[1].upper() == "SHOW":
                update_todo_tab()
            else:
                memory["todo"].append(parts[1])
                log(f"Dodano zadanie: {parts[1]}", tab="Logs")
                update_todo_tab()
    
    # ---- Timery ----
    elif cmd.startswith("timer "):
        parts = cmd.split(" ",2)
        if len(parts) < 3:
            log("Użycie: timer SET/SHOW", tab="Terminal")
        else:
            if parts[1].upper() == "SHOW":
                for t in memory["timers"]:
                    log(f"{t['text']} o {t['time'].strftime('%H:%M:%S')}", tab="Schedule")
            elif parts[1].upper() == "SET":
                try:
                    text, seconds = parts[2].rsplit(" ",1)
                    t_time = datetime.now() + timedelta(seconds=int(seconds))
                    memory["timers"].append({"text": text,"time":t_time})
                    log(f"Timer ustawiony: {text} za {seconds} s", tab="Schedule")
                except:
                    log("Błąd użycia: timer SET TEXT SECONDS", tab="Terminal")
    
    # ---- Komendy matematyczne ----
    elif cmd.startswith("add "):
        try:
            x,y = map(float, cmd[4:].split())
            log(f"Wynik: {x+y}", tab="Terminal")
        except:
            log("Błąd: add X Y", tab="Terminal")
    elif cmd.startswith("subtract "):
        try:
            x,y = map(float, cmd[9:].split())
            log(f"Wynik: {x-y}", tab="Terminal")
        except:
            log("Błąd: subtract X Y", tab="Terminal")
    elif cmd.startswith("multiply "):
        try:
            x,y = map(float, cmd[9:].split())
            log(f"Wynik: {x*y}", tab="Terminal")
        except:
            log("Błąd: multiply X Y", tab="Terminal")
    elif cmd.startswith("divide "):
        try:
            x,y = map(float, cmd[7:].split())
            if y==0: log("Błąd: dzielenie przez 0", tab="Terminal")
            else: log(f"Wynik: {x/y}", tab="Terminal")
        except:
            log("Błąd: divide X Y", tab="Terminal")

    # ---- Pozostałe ----
    elif cmd == "greet":
        log("Cześć! Jestem Twoim AI.", tab="Terminal")
    
    elif cmd.startswith("code "):
        parts = cmd.split(" ",2)
        if len(parts)<3: log("Użycie: code LANGUAGE KOD", tab="Terminal")
        else:
            lang, code = parts[1], parts[2]
            if lang.lower()=="python":
                filename = "ai_generated.py"
                with open(filename,"w",encoding="utf-8") as f: f.write(code)
                log(f"Python code zapisany do {filename}", tab="Terminal")
            else: log("Tylko Python obsługiwany", tab="Terminal")
    
    elif cmd.startswith("run "):
        script_name = cmd[4:]
        if os.path.exists(script_name):
            threading.Thread(target=run_script_bg, args=(script_name,), daemon=True).start()
        else: log(f"Plik {script_name} nie istnieje!", tab="Terminal")
    
    elif cmd.startswith("internet "):
        url = cmd[9:]
        try:
            resp = requests.get(url,timeout=5)
            internet_tab.configure(state='normal')
            internet_tab.delete(1.0,tk.END)
            internet_tab.insert(tk.END, resp.text[:1000]+"...\n")
            internet_tab.configure(state='disabled')
            log(f"Pobrano dane z {url}", tab="Logs")
        except Exception as e:
            log(f"Błąd pobierania: {e}", tab="Logs")
    
    elif cmd.startswith("search "):
        query = cmd[7:]
        log(f"Symulowane wyszukiwanie: {query}", tab="Logs")
    
    elif cmd == "update":
        log("Sprawdzanie aktualizacji...", tab="Logs")
        try:
            url = "https://raw.githubusercontent.com/aitoolsdev/autonomous_ai/main/autonomous_ai_full.py"
            resp = requests.get(url,timeout=5)
            if resp.status_code==200:
                with open("autonomous_ai_pro.py","w",encoding="utf-8") as f: f.write(resp.text)
                log("Aktualizacja zakończona! Zamknij i uruchom ponownie.", tab="Logs")
            else:
                log(f"Nie udało się pobrać aktualizacji: {resp.status_code}", tab="Logs")
        except Exception as e:
            log(f"Błąd aktualizacji: {e}", tab="Logs")
    else:
        log("Nieznana komenda. Wpisz 'help'", tab="Terminal")
    entry.focus_set()

# ---- Wątek tła ----
def background_task():
    while True:
        time.sleep(5)
        bg_queue.put("AI w tle: działa poprawnie")

def process_bg_queue():
    while not bg_queue.empty():
        msg = bg_queue.get()
        log(msg, tab="Logs")
    root.after(100, process_bg_queue)

# ---- GUI ----
root = tk.Tk()
root.title("Autonomous AI PRO")
root.geometry("1000x650")

notebook = ttk.Notebook(root)
notebook.pack(fill='both',expand=True)

terminal = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(terminal,text="Terminal")

logs = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(logs,text="Logs")

internet_tab = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(internet_tab,text="Internet")

notes_tab = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(notes_tab,text="Notatki")

schedule_tab = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(schedule_tab,text="Harmonogram")

todo_tab = ScrolledText(notebook,state='disabled',wrap='word',font=("Consolas",11))
notebook.add(todo_tab,text="Todo")

entry = tk.Entry(root,font=("Consolas",12))
entry.pack(fill='x',side='bottom',padx=2,pady=2)
entry.bind("<Return>",run_command)
entry.focus_set()

log("AUTONOMOUS AI PRO STARTED",tab="Terminal")
log("Wpisz 'help' żeby zobaczyć komendy, 'exit' żeby wyjść",tab="Terminal")

threading.Thread(target=background_task,daemon=True).start()
process_bg_queue()
check_timers()
root.mainloop()