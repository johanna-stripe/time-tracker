import json
import os

def save_entries(entry_list):
    with open("entries.json", "w") as f:
        json.dump(entry_list, f)


def load_entries():
    if os.path.exists("entries.json"):
        with open("entries.json") as f:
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
    if os.path.exists("settings.json"):
        with open("settings.json") as f:
            return json.load(f)
    return {}


def save_settings(settings):
    with open("settings.json", "w") as f:
        json.dump(settings, f)


def load_projects():
    """Projets créés avec « New project » (ils existent même sans aucune saisie d'heures)."""
    if os.path.exists("projects.json"):
        with open("projects.json") as f:
            return json.load(f)
    return []


def save_projects(project_list):
    with open("projects.json", "w") as f:
        json.dump(project_list, f)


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
    if os.path.exists("tasks.json"):
        with open("tasks.json") as f:
            return json.load(f)
    return {}


def save_tasks(task_dict):
    with open("tasks.json", "w") as f:
        json.dump(task_dict, f)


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
    if os.path.exists("task_dates.json"):
        with open("task_dates.json") as f:
            return json.load(f)
    return {}


def save_task_dates(dates):
    with open("task_dates.json", "w") as f:
        json.dump(dates, f)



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
