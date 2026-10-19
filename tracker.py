import json
import os
import shutil
import time

# ======================= UTILISATEURS =======================
# Chaque utilisateur a son propre dossier : data/<nom>/entries.json, projects.json, tasks.json…
# Les chemins partent du dossier du code (et pas du dossier d'où on lance l'application).
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.path.join(BASE_DIR, "data")
DATA_FILES = ["entries.json", "projects.json", "tasks.json", "task_dates.json", "settings.json"]
data_dir = DATA_ROOT                  # dossier de l'utilisateur en cours (voir set_user)


def write_safely(path, text):
    """Écriture sûre : on écrit d'abord dans un fichier à côté (.tmp), puis on remplace l'ancien d'un
    seul coup (os.replace). Le vrai fichier est donc toujours complet (l'ancienne ou la nouvelle version),
    même si le PC s'éteint pendant l'écriture."""
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())          # force l'écriture sur le disque avant de remplacer
    for attempt in range(5):          # Windows : le fichier peut être bloqué un instant (antivirus, OneDrive…)
        try:
            os.replace(temp, path)    # remplacement en une seule opération
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.1)


def save_json(filename, data):
    """Enregistre `data` dans un fichier JSON du profil en cours, avec l'écriture sûre."""
    write_safely(data_path(filename), json.dumps(data))


def data_path(filename):
    """Chemin complet d'un fichier de données de l'utilisateur en cours."""
    return os.path.join(data_dir, filename)


def list_users():
    """Noms des utilisateurs existants (un dossier par utilisateur dans data/), par ordre alphabétique."""
    if not os.path.isdir(DATA_ROOT):
        return []
    return sorted((name for name in os.listdir(DATA_ROOT) if os.path.isdir(os.path.join(DATA_ROOT, name))),
                  key=str.lower)


def valid_user_name(name):
    """Un nom d'utilisateur sert de nom de dossier : lettres, chiffres, espace, - _ . seulement."""
    name = name.strip()
    return bool(name) and all(ch.isalnum() or ch in " -_." for ch in name) and not name.startswith(".")


def set_user(name):
    """Choisit l'utilisateur en cours : toutes les lectures / écritures se font ensuite dans son dossier.
    Le tout premier utilisateur créé récupère les anciennes données (fichiers à côté du code), s'il y en a."""
    global data_dir
    first_user = not list_users()
    data_dir = os.path.join(DATA_ROOT, name)
    if not os.path.isdir(data_dir):
        os.makedirs(data_dir)
        if first_user:
            for filename in DATA_FILES:          # copie (les originaux restent en place, par sécurité)
                old = os.path.join(BASE_DIR, filename)
                if os.path.exists(old):
                    shutil.copy(old, data_path(filename))
    save_last_user(name)                         # rouvert au prochain lancement


def rename_user(old, new):
    """Renomme un profil : son dossier data/<old> devient data/<new>. Si c'est le profil en cours,
    les lectures / écritures suivent."""
    global data_dir
    os.rename(os.path.join(DATA_ROOT, old), os.path.join(DATA_ROOT, new))
    if data_dir == os.path.join(DATA_ROOT, old):
        data_dir = os.path.join(DATA_ROOT, new)
    if last_user_file() == old:
        save_last_user(new)


def delete_user(name):
    """Supprime un profil et toutes ses données (son dossier data/<name>). Irréversible."""
    shutil.rmtree(os.path.join(DATA_ROOT, name))      # ≈ rm -r


def last_user_file():
    path = os.path.join(DATA_ROOT, "last_user.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def save_last_user(name):
    write_safely(os.path.join(DATA_ROOT, "last_user.txt"), name)


def last_user():
    """Le dernier utilisateur choisi, ou "" ."""
    path = os.path.join(DATA_ROOT, "last_user.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            name = f.read().strip()
        if name in list_users():
            return name
    return ""


def user_theme(name):
    """Thème enregistré par un utilisateur (pour colorer la fenêtre de choix avant de charger ses données)."""
    path = os.path.join(DATA_ROOT, name, "settings.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f).get("theme", "light")
    return "light"

# ======================= DONNÉES =======================

def save_entries(entry_list):
    save_json("entries.json", entry_list)


def load_entries():
    if os.path.exists(data_path("entries.json")):
        with open(data_path("entries.json")) as f:
            return json.load(f)
    return []

def compute_totals(entry_list):
    totals = {}
    for e in entry_list:
        name = e["project"]
        if name not in totals:
            totals[name] = 0
        totals[name] += e["hours"]
    return totals


def filter_by_dates(entry_list, start, end):
    selected = []
    for e in entry_list:
        if start <= e["day"] <= end:
            selected.append(e)
    return selected


def load_settings():
    """Préférences de l'application (ex. le thème), dans un fichier séparé des saisies."""
    if os.path.exists(data_path("settings.json")):
        with open(data_path("settings.json")) as f:
            return json.load(f)
    return {}


def save_settings(settings):
    save_json("settings.json", settings)


def load_projects():
    """Projets créés avec « New project » (ils existent même sans aucune saisie d'heures)."""
    if os.path.exists(data_path("projects.json")):
        with open(data_path("projects.json")) as f:
            return json.load(f)
    return []


def save_projects(project_list):
    save_json("projects.json", project_list)


def parse_duration(text):
    """Transforme une durée tapée par l'utilisateur en heures.
    Accepte : "1.5", "1,5", "1h30", "2h", "1:30", "90m", "45min".
    Renvoie None si le texte n'est pas une durée valide."""
    text = text.strip().lower().replace(",", ".").replace(" ", "")
    try:
        if text.endswith("min"):                  # "45min"
            hours = float(text[:-3]) / 60
        elif ":" in text:                         # "1:30"
            h, m = text.split(":", 1)
            hours = float(h or 0) + float(m or 0) / 60
        elif "h" in text:                         # "1h30", "2h"
            h, m = text.split("h", 1)
            hours = float(h or 0) + (float(m) / 60 if m else 0)
        elif text.endswith("m"):                  # "90m"
            hours = float(text[:-1]) / 60
        else:                                     # "1.5"
            hours = float(text)
    except ValueError:                            # float("abc") plante → ce n'est pas une durée
        return None
    if hours <= 0:
        return None
    return round(hours, 2)


def remove_project(entry_list, name):
    kept = []
    for e in entry_list:
        if e["project"] != name:
            kept.append(e)
    return kept


def load_tasks():
    """Tâches de chaque projet : {"projet": ["tâche 1", "tâche 2"]} (elles existent même sans saisie)."""
    if os.path.exists(data_path("tasks.json")):
        with open(data_path("tasks.json")) as f:
            return json.load(f)
    return {}


def save_tasks(task_dict):
    save_json("tasks.json", task_dict)


def compute_task_totals(entry_list, project):
    """Total d'heures par tâche d'un projet. Les saisies sans tâche sont sous la clé ""."""
    totals = {}
    for e in entry_list:
        if e["project"] != project:
            continue
        task = e.get("task", "")          # .get : les anciennes saisies n'ont pas de tâche
        totals[task] = totals.get(task, 0) + e["hours"]
    return totals


def remove_task(entry_list, project, task):
    kept = []
    for e in entry_list:
        if not (e["project"] == project and e.get("task", "") == task):
            kept.append(e)
    return kept


LONG_DURATION = 8     # au-delà de 8h, on demande confirmation (faute de frappe : 15 au lieu de 15m ? timer oublié ?)


def format_duration(hours):
    """0.25 → "15 min", 1.5 → "1h30", 15 → "15h" : la durée écrite comme on la dit."""
    total_minutes = round(hours * 60)
    h, m = divmod(total_minutes, 60)          # divmod = (division entière, reste)
    if total_minutes == 0:
        return "0h"                           # projet ou tâche encore vide
    if h == 0:
        return f"{m} min"
    if m == 0:
        return f"{h}h"
    return f"{h}h{m:02d}"



def rename_project(entry_list, old, new):
    """Renomme le projet `old` en `new` dans toutes les saisies (la liste est modifiée sur place)."""
    for e in entry_list:
        if e["project"] == old:
            e["project"] = new


def rename_task(entry_list, project, old, new):
    """Renomme la tâche `old` du projet `project` en `new` dans toutes ses saisies."""
    for e in entry_list:
        if e["project"] == project and e.get("task") == old:
            e["task"] = new



def load_task_dates():
    """Date de création de chaque tâche : {"projet": {"tâche": "YYYY-MM-DD"}}."""
    if os.path.exists(data_path("task_dates.json")):
        with open(data_path("task_dates.json")) as f:
            return json.load(f)
    return {}


def save_task_dates(dates):
    save_json("task_dates.json", dates)



HOURS_PER_DAY = 6     # une journée de travail = 6 h


def format_days(hours, unit=False):
    """Heures → journées, arrondies à la demi-journée la plus proche : "½", "1", "1½", "2"…
    Un temps non nul ne s'affiche jamais "0" (au minimum "½").
    unit=True ajoute l'unité : "½ day", "1 day", "1½ days"."""
    halves = int(hours / HOURS_PER_DAY * 2 + 0.5)      # nombre de demi-journées, arrondi au plus proche
    if hours > 0 and halves == 0:
        halves = 1
    whole, half = divmod(halves, 2)                    # ex. 3 demi-journées → (1, 1) → "1½"
    text = (str(whole) if whole else "") + ("½" if half else "") or "0"
    if unit:
        text += " day" if 0 < halves <= 2 else " days"     # ½ day, 1 day ; 0 days, 1½ days…
    return text
