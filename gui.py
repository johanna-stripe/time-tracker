import tkinter as tk
from tkinter import ttk
from tkcalendar import DateEntry      # bibliothèque externe : pip install tkcalendar
from datetime import date, timedelta
from tracker import (load_entries, save_entries, compute_totals, filter_by_dates, remove_project,
                     load_settings, save_settings, load_projects, save_projects, parse_duration,
                     format_duration, LONG_DURATION, load_tasks, save_tasks, compute_task_totals, remove_task,
                     rename_project, rename_task, load_task_dates, save_task_dates, format_days,
                     list_users, valid_user_name, set_user, last_user, rename_user, delete_user)
import ctypes
import time
import getpass

# ======================= THEMES =======================
# Deux palettes de couleurs (≈ deux jeux de variables CSS : :root et [data-theme="dark"])
THEMES = {
    "light": {
        "bg": "#f4f2fb",            # fond de la fenêtre (légèrement lavande)
        "card": "#ffffff",          # fond des cartes
        "card2": "#f1eff8",         # fond des champs et boutons secondaires
        "border": "#e4e0f0",
        "text": "#1e1b2e",
        "muted": "#6e6a85",         # texte secondaire
        "accent": "#7c3aed",
        "accent_hover": "#6d28d9",
        "on_accent": "#ffffff",     # texte sur fond accent
        "danger": "#e11d48",
        "danger_hover": "#be123c",
        "success": "#059669",
        "disabled_bg": "#ebe8f2",
        "disabled_fg": "#aaa6bb",
        # Couleurs vives : une par section, et une par projet
        "violet": "#7c3aed", "pink": "#db2777", "teal": "#0d9488", "amber": "#d97706",
        "blue": "#2563eb", "orange": "#ea580c", "emerald": "#059669",
        "red": "#dc2626", "cyan": "#0891b2", "lime": "#65a30d", "fuchsia": "#c026d3", "indigo": "#4f46e5",
        "yellow": "#b8962e", "sky": "#0284c7", "brown": "#a16207", "rose": "#e11d48",
    },
    "dark": {
        "bg": "#0d0e18",
        "card": "#161827",
        "card2": "#212438",
        "border": "#2c3050",
        "text": "#e8e6f3",
        "muted": "#8f8ba8",
        "accent": "#8b5cf6",
        "accent_hover": "#7c3aed",
        "on_accent": "#ffffff",
        "danger": "#f43f5e",
        "danger_hover": "#e11d48",
        "success": "#34d399",
        "disabled_bg": "#23263a",
        "disabled_fg": "#5b5f78",
        # Version plus claire des couleurs vives : elles ressortent mieux sur fond sombre
        "violet": "#a78bfa", "pink": "#f472b6", "teal": "#2dd4bf", "amber": "#fbbf24",
        "blue": "#60a5fa", "orange": "#fb923c", "emerald": "#34d399",
        "red": "#f87171", "cyan": "#22d3ee", "lime": "#a3e635", "fuchsia": "#e879f9", "indigo": "#818cf8",
        "yellow": "#e3c76b", "sky": "#38bdf8", "brown": "#d6a35c", "rose": "#fb7185",
    },
}
# Deux palettes séparées (aucune couleur en commun) : on ne confond jamais un projet et une tâche.
# Les teintes alternent sur le cercle des couleurs ; l'ordre = l'ordre dans lequel elles sont proposées.
PROJECT_COLORS = ["violet", "teal", "orange", "blue", "red", "lime", "indigo", "amber"]
TASK_COLORS = ["pink", "yellow", "emerald", "sky", "fuchsia", "cyan", "brown", "rose"]
ALL_COLORS = PROJECT_COLORS + TASK_COLORS
OLD_COLORS = ["violet", "pink", "teal", "amber", "blue", "orange", "emerald"]   # ancien calcul, d'après le nom
FONT = "Segoe UI"
RADIUS = 8                  # arrondi des boutons, en pixels (≈ border-radius: 8px)
# Soft… = fond teinté + texte coloré ; Solid… = fond plein de la couleur
BUTTON_KINDS = (["Primary", "Secondary", "Danger", "GhostDanger", "Toggle", "Chip", "ChipSelected"]
                + [f"Hover{name.title()}" for name in ALL_COLORS])   # gris, coloré seulement au survol
EDIT_ICON = "\ue70f"            # crayon fin (icône « Edit » de Windows, police Segoe MDL2 Assets) : modifier / renommer
ICON_FONT = "Segoe MDL2 Assets"  # police des icônes de Windows 10/11
DELETE_ICON = "✕"               # croix : supprimer une saisie de l'historique
NO_PROJECT = "— No project —"   # premier choix de la liste des projets : aucun projet en cours
NO_TASK = "— No task —"      # premier choix de la liste des tâches : temps compté sur le projet seul
ALL_TASKS = "All tasks"           # premier choix du filtre de l'historique : pas de filtre
NO_TASK_LABEL = "(no task)"       # dans le filtre de l'historique : le temps saisi sans tâche

# ======================= PROFIL =======================
def default_profile_name():
    """Nom du tout premier profil : le nom d'utilisateur Windows (ex. « JohannaSTRIPE »)."""
    name = "".join(ch for ch in getpass.getuser() if ch.isalnum() or ch in " -_.").strip(" .")
    return name or "me"

# Au lancement : le dernier profil utilisé (le tout premier est créé automatiquement, et récupère
# les anciennes données). Pour changer de profil : le bouton « ⇄ » en haut.
users_at_start = list_users()
current_user = last_user() or (users_at_start[0] if users_at_start else default_profile_name())
set_user(current_user)          # toutes les données sont lues / écrites dans data/<profil>/

def load_profile_data():
    """Charge les données du profil en cours (au lancement, et quand on change de profil)."""
    global entries, project_name, task_name, projects, tasks, task_dates, settings, theme_name
    entries = load_entries()     # les saisies du fichier
    if entries:
        project_name = entries[-1]["project"]        # le projet de la dernière saisie
        task_name = entries[-1].get("task", "")      # et sa tâche ("" = aucune)
    else:
        project_name = ""                        # fichier vide : aucun projet
        task_name = ""
    projects = load_projects()   # projets créés à la main (même sans heures)
    tasks = load_tasks()         # tâches de chaque projet : {"projet": ["tâche", ...]}
    task_dates = load_task_dates()   # date de création de chaque tâche : {"projet": {"tâche": "YYYY-MM-DD"}}
    settings = load_settings()
    theme_name = settings.get("theme", "light")   # .get(clé, défaut) : "light" si aucun thème enregistré
    # On rouvre le projet et la tâche sur lesquels on était (s'ils existent encore)
    known_projects = {e["project"] for e in entries} | set(projects)
    if settings.get("last_project") in known_projects:
        project_name = settings["last_project"]
        known_tasks = set(tasks.get(project_name, [])) | {e.get("task", "") for e in entries
                                                          if e["project"] == project_name}
        task_name = settings.get("last_task", "") if settings.get("last_task", "") in known_tasks else ""

load_profile_data()
task_sort = {"column": "last", "reverse": True}      # tri du tableau des tâches : dernière mise à jour d'abord
history_sort = {"column": "day", "reverse": True}    # tri de l'historique : saisie la plus récente d'abord
project_sort = {"column": "last", "reverse": True}   # tri de « All projects » : dernière activité d'abord
recap_expanded = set()           # projets dépliés dans le récap (par défaut : tâches repliées)
recap_toggles = {}               # tag cliquable → nom du projet (rempli par show_recap)

start_time = None

# ======================= CALENDRIER =======================
class FixedDateEntry(DateEntry):
    """DateEntry dont le calendrier ne se ferme plus quand on change de mois ou d'année.
    Sous Windows, un clic sur les flèches ‹ › fait parfois perdre le « focus » au calendrier, et tkcalendar
    croit alors qu'on a cliqué ailleurs : il le ferme. Ici, on regarde simplement où est la souris."""
    def _on_focus_out_cal(self, event):
        x, y = self._top_cal.winfo_pointerxy()             # position de la souris à l'écran
        left, top = self._top_cal.winfo_rootx(), self._top_cal.winfo_rooty()
        inside = (left <= x <= left + self._top_cal.winfo_width()
                  and top <= y <= top + self._top_cal.winfo_height())
        if inside:                         # clic DANS le calendrier (flèches…) : il reste ouvert
            self._calendar.focus_force()
            return
        super()._on_focus_out_cal(event)   # clic ailleurs : comportement normal (il se ferme)

# ======================= FUNCTIONS =======================
def project_names():
    names = []
    for e in entries:
        if e["project"] not in names:
            names.append(e["project"])
    for name in projects:            # + les projets créés à la main, encore sans heures
        if name not in names:
            names.append(name)
    return names

def open_project(name):
    """Fait de `name` le projet en cours, et l'enregistre s'il est nouveau."""
    global project_name, task_name
    if name not in project_names():
        projects.append(name)
        save_projects(projects)
    if name != project_name:
        task_name = ""               # nouveau projet : on repart sans tâche
    project_name = name
    update_label()

def new_project():
    name = ask_text("New project", "Give your project a name.", ok_text="Create")   # ≈ prompt() en JS
    if name is None:                  # bouton Annuler
        return
    name = name.strip().lower()
    if not name:
        return
    open_project(name)

def project_total():
    total = 0
    for e in entries:
        if e["project"] == project_name:
            total += e["hours"]
    return total

def make_pencil(parent, command, get_color):
    """Petit crayon cliquable à côté d'un nom : gris, et au survol dans la couleur donnée par get_color()
    (celle du projet ou de la tâche en cours au moment du survol) (≈ :hover en CSS)."""
    pencil = ttk.Label(parent, text=EDIT_ICON, style="Pencil.TLabel", cursor="hand2")
    pencil.bind("<Button-1>", lambda event: command())
    pencil.bind("<Enter>", lambda event: pencil.config(style=f"Pencil{get_color().title()}.TLabel"))   # souris dessus
    pencil.bind("<Leave>", lambda event: pencil.config(style="Pencil.TLabel"))                  # souris partie
    return pencil

def refresh_pencils():
    """Un crayon n'apparaît que s'il y a un nom à modifier, et jamais pendant le timer."""
    for pencil, name_widget, name in ((project_pencil, name_label, project_name), (task_pencil, task_label, task_name)):
        if name and start_time is None:
            pencil.pack(side="left", padx=(8, 0), after=name_widget)   # after : juste à droite du nom
        else:
            pencil.pack_forget()

def remember_selection():
    """Retient le projet et la tâche en cours dans les réglages du profil (rouverts au prochain lancement)."""
    if settings.get("last_project") != project_name or settings.get("last_task") != task_name:
        settings["last_project"] = project_name
        settings["last_task"] = task_name
        save_settings(settings)

def update_label():
    remember_selection()
    total = round(project_total(), 2)
    name_label.config(text=project_name or "No project")
    style.configure("ProjectName.TLabel", foreground=THEMES[theme_name][project_color(project_name)])
    label.config(text=format_duration(total))     # "6h30", "45 min"…
    sub_label.config(text=format_days(total, unit=True))     # "1½ days"
    refresh_pencils()
    combo.config(values=[NO_PROJECT] + project_names())   # la liste déroulante suit les projets
    combo.set(project_name or NO_PROJECT)
    refresh_tasks()       # les tâches suivent le projet en cours
    show_recap()          # le récap suit chaque changement de saisies
    refresh_history()     # la liste des saisies suit toujours le projet en cours
    refresh_projects()    # et la liste de tous les projets aussi

# ----- Tâches (plusieurs par projet) -----
def task_names(project=None):
    """Tâches d'un projet (par défaut : le projet en cours) : celles créées à la main + celles des saisies."""
    project = project or project_name
    names = list(tasks.get(project, []))
    for e in entries:
        task = e.get("task", "")
        if e["project"] == project and task and task not in names:
            names.append(task)
    return names

def open_task(name):
    """Fait de `name` la tâche en cours ("" = aucune tâche), et l'enregistre si elle est nouvelle."""
    global task_name
    if name and name not in task_names():
        tasks.setdefault(project_name, []).append(name)   # setdefault : crée la liste si le projet n'en a pas
        save_tasks(tasks)
        task_dates.setdefault(project_name, {})[name] = date.today().isoformat()   # date de création
        save_task_dates(task_dates)
    task_name = name
    update_label()

def ask_new_name(title, kind, old, taken):
    """Demande un nouveau nom pour `old`. Renvoie le nom (en minuscules), ou None si annulé / inchangé.
    `taken` = les noms déjà utilisés : on redemande tant que le nom est pris."""
    message = f"New name for the {kind} {old}:"
    while True:                         # on redemande tant que le nom n'est pas valide
        name = ask_text(title, message, initial=old, ok_text="Rename")
        if name is None:                # bouton Annuler
            return None
        name = name.strip().lower()
        if not name or name == old:     # vide ou identique : rien à faire
            return None
        if name not in taken:
            return name
        message = f"A {kind} named {name} already exists.\nNew name for the {kind} {old}:"

def rename_current_project(name=None):
    """Renomme le projet `name` (par défaut : le projet en cours)."""
    global project_name
    old = name or project_name
    if not old or start_time is not None:              # pas de renommage pendant le timer
        return
    new = ask_new_name("Rename project", "project", old, project_names())
    if new is None:
        return
    rename_project(entries, old, new)                   # toutes les saisies suivent le nouveau nom
    save_entries(entries)
    if old in projects:
        projects[projects.index(old)] = new              # même place dans la liste
        save_projects(projects)
    if old in tasks:
        tasks[new] = tasks.pop(old)                      # pop : retire l'ancienne clé et renvoie sa valeur
        save_tasks(tasks)
    forget_project_color(old, new)                       # le projet renommé garde sa couleur
    if old in task_dates:                                # … et les dates de création de ses tâches
        task_dates[new] = task_dates.pop(old)
        save_task_dates(task_dates)
    if project_name == old:
        project_name = new
    update_label()

def rename_current_task():
    global task_name
    if not project_name or not task_name or start_time is not None:
        return
    new = ask_new_name("Rename task", "task", task_name, task_names())
    if new is None:
        return
    rename_task(entries, project_name, task_name, new)
    save_entries(entries)
    forget_task_color(task_name, new)          # la tâche renommée garde sa couleur
    move_task_date(task_name, new)             # … et sa date de création
    project_tasks = tasks.setdefault(project_name, [])
    if task_name in project_tasks:
        project_tasks[project_tasks.index(task_name)] = new
    else:
        project_tasks.append(new)
    save_tasks(tasks)
    task_name = new
    update_label()

def new_task():
    if not project_name:
        show_message("No project", "Choose or create a project first.")
        return
    name = ask_text("New task", f"Give a name to the new task of {project_name}.", ok_text="Create")
    if name is None:
        return
    name = name.strip().lower()
    if name:
        open_task(name)

def change_task():
    name = task_combo.get()
    if not project_name:
        return
    if name == NO_TASK:
        name = ""                     # « aucune tâche »
    open_task(name)

def task_total():
    return compute_task_totals(entries, project_name).get(task_name, 0)

def refresh_tasks():
    """Met à jour la tâche en cours, la liste déroulante et le tableau des tâches."""
    total = round(task_total(), 2)
    task_label.config(text=task_name or "No task")
    # le titre de la tâche prend sa couleur (gris pour « No task »), comme le titre du projet
    style.configure("TaskName.TLabel", foreground=THEMES[theme_name][task_color(task_name) or "muted"])
    refresh_card_colors()              # les cartes Project et Task suivent (bande, titre, bouton)
    refresh_pencils()
    task_hours_label.config(text=format_duration(total))              # sans tâche : le temps compté sur le projet seul
    task_days_label.config(text=format_days(total, unit=True))
    task_combo.config(values=[NO_TASK] + task_names())
    task_combo.set(task_name or NO_TASK)

    refresh_tasks_table()

def move_task_date(old, new=None):
    """Tâche renommée (new) : elle garde sa date de création. Tâche supprimée : on l'oublie."""
    dates = task_dates.get(project_name, {})
    if old in dates:
        value = dates.pop(old)
        if new:
            dates[new] = value
        save_task_dates(task_dates)

def task_day_range(task):
    """(premier jour, dernier jour) des saisies de cette tâche du projet en cours, ou ("", "") sans saisie."""
    days = [e["day"] for e in entries if e["project"] == project_name and e.get("task", "") == task]
    return (min(days), max(days)) if days else ("", "")

def refresh_tasks_table(event=None):
    """Remplit le tableau des tâches : filtré par le champ de recherche, trié selon la colonne choisie."""
    tasks_tree.delete(*tasks_tree.get_children())
    totals = compute_task_totals(entries, project_name)
    names = task_names()
    if "" in totals:                  # temps saisi sans tâche : une ligne à part
        names.append("")

    rows = []
    for name in names:
        first_day, last_day = task_day_range(name)
        # créée le : date enregistrée à la création, sinon (anciennes tâches) le jour de la 1re saisie
        created = task_dates.get(project_name, {}).get(name, first_day) if name else ""
        rows.append({"name": name, "hours": totals.get(name, 0), "created": created, "last": last_day})

    # Filtre : on garde les tâches dont le nom contient le texte tapé (sans tenir compte des majuscules)
    text = entry_text(task_filter).strip().lower()
    if text:
        rows = [r for r in rows if text in (r["name"] or "(no task)").lower()]

    # Tri : clic sur un titre de colonne (voir sort_tasks_by)
    keys = {"name": lambda r: (r["name"] or "~").lower(),      # "~" : « (no task) » en dernier de A à Z
            "hours": lambda r: r["hours"], "days": lambda r: r["hours"],
            "created": lambda r: r["created"], "last": lambda r: r["last"]}
    rows.sort(key=keys[task_sort["column"]], reverse=task_sort["reverse"])

    for r in rows:
        name, hours = r["name"], r["hours"]
        tags = task_tags(name, current=(name == task_name))   # même couleur que dans l'historique
        # iid ne peut pas être vide : « (no task) » sert d'identifiant pour la ligne sans tâche
        tasks_tree.insert("", "end", iid=name or NO_TASK, tags=tags,
                          values=(name or "(no task)", format_duration(hours), format_days(hours),
                                  r["created"] or "—", r["last"] or "—",
                                  DELETE_ICON if name else ""))          # pas de ✕ sur « (no task) »

TASK_HEADINGS = {"name": "Task", "hours": "Hours", "days": "Days", "created": "Created", "last": "Last update"}
HISTORY_HEADINGS = {"day": "Date", "task": "Task", "hours": "Hours"}
PROJECT_HEADINGS = {"name": "Project", "hours": "Hours", "days": "Days", "last": "Last activity"}   # (Time : triée avec Date)

def toggle_sort(state, column, text_columns):
    """Clic sur un titre de colonne : trie par cette colonne ; un 2e clic inverse l'ordre.
    Premier clic : A → Z pour les colonnes de texte, du plus grand / plus récent au plus petit pour le reste."""
    if state["column"] == column:
        state["reverse"] = not state["reverse"]
    else:
        state["column"] = column
        state["reverse"] = column not in text_columns

def show_sort_arrows(tree, headings, state):
    """Flèches toujours visibles dans les titres : ▲ / ▼ sur la colonne triée, ⇅ sur les autres (triables)."""
    for col, text in headings.items():
        if col == state["column"]:
            arrow = " ▼" if state["reverse"] else " ▲"
        else:
            arrow = " ⇅"         # (pas « ↕ » : Windows l'affiche comme un emoji en couleur)
        tree.heading(col, text=text + arrow)

def sort_tasks_by(column):
    toggle_sort(task_sort, column, ("name",))
    show_sort_arrows(tasks_tree, TASK_HEADINGS, task_sort)
    refresh_tasks_table()

def sort_projects_by(column):
    toggle_sort(project_sort, column, ("name",))
    show_sort_arrows(projects_tree, PROJECT_HEADINGS, project_sort)
    refresh_projects()

def sort_history_by(column):
    toggle_sort(history_sort, column, ("task",))
    show_sort_arrows(history, HISTORY_HEADINGS, history_sort)
    refresh_history()

def on_tasks_click(event):
    """Clic sur la ✕ d'une ligne du tableau des tâches → supprimer cette tâche."""
    action, row = icon_at(tasks_tree, event)
    if action != "delete" or row == NO_TASK:
        return
    tasks_tree.selection_set(row)
    delete_task(row)                           # row = l'iid de la ligne = le nom de la tâche
    return "break"                             # « break » : Tkinter ne traite pas ce clic plus loin

def on_tasks_double_click(event):
    if icon_at(tasks_tree, event)[0] is None:  # double-clic sur une ✕ : déjà traité au premier clic
        open_selected_task()

def set_placeholder(entry, text):
    """Texte d'exemple en gris dans un champ vide (≈ placeholder en HTML) : il s'efface quand on clique
    dans le champ, et revient si on le quitte vide. Lire le champ avec entry_text(entry)."""
    def show(event=None):
        if not entry.get():
            entry.insert(0, text)
            entry.config(style="Placeholder.TEntry")
            entry.showing_placeholder = True
    def hide(event=None):
        if entry.showing_placeholder:
            entry.delete(0, "end")
            entry.config(style="TEntry")
            entry.showing_placeholder = False
    entry.showing_placeholder = False
    entry.bind("<FocusIn>", hide, add="+")     # add="+" : s'ajoute aux autres actions du champ
    entry.bind("<FocusOut>", show, add="+")
    show()

def entry_text(entry):
    """Le texte tapé dans un champ, sans le placeholder."""
    return "" if getattr(entry, "showing_placeholder", False) else entry.get()

def open_selected_task():
    """Double-clic dans le tableau des tâches : cette tâche devient la tâche en cours."""
    if start_time is not None:          # pas de changement de tâche pendant le timer
        return
    selection = tasks_tree.selection()
    if not selection:
        return
    open_task("" if selection[0] == NO_TASK else selection[0])

def delete_task(name=None):
    """Supprime la tâche `name` (par défaut : la tâche en cours) et ses saisies, après confirmation."""
    name = name or task_name
    if not project_name or not name or start_time is not None:    # pas de suppression pendant le timer
        return
    count = sum(1 for e in entries if e["project"] == project_name and e.get("task", "") == name)
    total = compute_task_totals(entries, project_name).get(name, 0)
    detail = f"\nIts {count} entries ({format_duration(total)}) will be deleted too." if count else ""
    if not ask_confirm("Delete task", f"Delete the task {name} of {project_name}?{detail}\n"
                                      "This cannot be undone."):
        return
    forget_task(name)
    if name == task_name:
        open_task("")                          # la tâche en cours a disparu : « No task »
    else:
        update_label()

def forget_task(name):
    """Retire une tâche du projet en cours : ses saisies, sa place dans tasks.json, sa couleur, sa date."""
    global entries
    entries = remove_task(entries, project_name, name)
    save_entries(entries)
    forget_task_color(name)                    # sa couleur redevient libre
    move_task_date(name)
    if name in tasks.get(project_name, []):
        tasks[project_name].remove(name)
        save_tasks(tasks)

def delete_all_tasks():
    """« Delete all » sous le tableau des tâches : toutes les tâches du projet et leurs saisies.
    Le temps saisi sans tâche est gardé."""
    names = task_names()
    if not project_name or not names or start_time is not None:
        return
    task_entries = [e for e in entries if e["project"] == project_name and e.get("task")]
    total = sum(e["hours"] for e in task_entries)
    if not ask_confirm("Delete all tasks",
                       f"Delete all {len(names)} tasks of {project_name} and their {len(task_entries)} entries "
                       f"({format_duration(total)})?\nTime entered without a task is kept.\nThis cannot be undone.",
                       ok_text="Delete all"):
        return
    for name in names:
        forget_task(name)
    open_task("")

def add_count(number, day=None, at=None):
    """Ajoute `number` heures au projet (et à la tâche) en cours, le jour `day` (aujourd'hui par défaut).
    `at` = l'heure de la saisie "HH:MM" (par défaut : maintenant)."""
    if not project_name:
        return
    if day is None:
        day = date.today().isoformat()
    if at is None:
        at = time.strftime("%H:%M")      # heure actuelle, ex. "14:32"
    entry = {"project": project_name, "day": day, "time": at, "hours": number}
    if task_name:
        entry["task"] = task_name        # pas de clé "task" pour le temps compté sur le projet seul
    entries.append(entry)
    save_entries(entries)
    update_label()

def selected_day():
    """La date choisie en haut de « Add time » (texte "YYYY-MM-DD"), ou None si elle est invalide."""
    try:
        return date.fromisoformat(add_date.get().strip()).isoformat()
    except ValueError:
        show_message("Invalid date", "Expected format: YYYY-MM-DD")
        return None

def add_quick(hours):
    """Boutons +30m … +6h : ajoutent le temps à la date choisie en haut de la section."""
    day = selected_day()
    if day:
        add_count(hours, day)

def refresh_add_date(event=None):
    """À côté de la date : « Today », ou le jour de la semaine en couleur (pour ne pas oublier
    qu'on ajoute du temps à un autre jour), avec un bouton pour revenir à aujourd'hui."""
    try:
        day = date.fromisoformat(add_date.get().strip())
    except ValueError:
        day_hint.config(text="Invalid date", style="PreviewError.TLabel")
        today_button.pack(side="right")
        return
    if day == date.today():
        day_hint.config(text="Today", style="Muted.TLabel")
        today_button.pack_forget()
    else:
        day_hint.config(text=day.strftime("%A") + " · not today", style="DateWarning.TLabel")   # %A = "Monday"…
        today_button.pack(side="right")

def back_to_today():
    add_date.set_date(date.today())
    refresh_add_date()

def add_custom_time():
    day = selected_day()
    if day is None:
        return
    hours = parse_custom_duration(custom_entry.get())
    if hours is None:
        show_message("Invalid duration", "Examples of valid durations: 1.5 · 1h30 · 1:30 · 45m")
        return
    if not project_name:
        show_message("No project", "Choose or create a project first.")
        return
    if not confirm_long_duration(hours, "Did you mean minutes? (choose min, or type 15m)"):
        return
    add_count(hours, day)
    custom_entry.delete(0, "end")          # on vide le champ (≈ input.value = "")
    update_duration_preview()

def confirm_long_duration(hours, message="Did you mean minutes? (type 15m for 15 min)", cancel_text="Cancel"):
    """Plus de LONG_DURATION heures : on demande confirmation. Renvoie True si on peut continuer."""
    if hours <= LONG_DURATION:
        return True
    return themed_dialog("Long duration",
                         f"{format_duration(hours)} is more than {LONG_DURATION}h.\n{message}",
                         ok_text=f"Yes, {format_duration(hours)}", cancel_text=cancel_text) is True

def set_custom_unit(unit):
    """Boutons h / min à côté de « Custom » : l'unité d'un nombre tapé seul (15 → 15h ou 15 min)."""
    global custom_unit
    custom_unit = unit
    refresh_card_colors()                  # l'unité choisie est mise en couleur
    update_duration_preview()
    custom_entry.focus_set()               # on peut taper la durée tout de suite

def parse_custom_duration(text):
    """Comme parse_duration, mais un nombre seul est lu dans l'unité choisie (h ou min).
    Les formats explicites (1h30, 45m, 1:30) gardent leur sens."""
    try:
        float(text.strip().replace(",", "."))     # nombre seul ? (float("1h30") plante → non)
    except ValueError:
        return parse_duration(text)
    if custom_unit == "min":
        return parse_duration(text.strip() + "m")
    return parse_duration(text)

def update_duration_preview(event=None):
    """Sous le champ « Custom » : montre comment la durée tapée est comprise (heures ou minutes ?)."""
    text = custom_entry.get().strip()
    if not text:
        if custom_unit == "min":
            hint = "Accepted formats:  45  ·  1h30  ·  1:30  ·  2h"     # exemples valables en minutes
        else:
            hint = "Accepted formats:  1.5  ·  1h30  ·  1:30  ·  45m"
        duration_preview.config(text=hint, style="Muted.TLabel")
        return
    hours = parse_custom_duration(text)
    if hours is None:
        duration_preview.config(text="Invalid duration", style="PreviewError.TLabel")
    else:
        duration_preview.config(text=f"→ {format_duration(hours)}", style="Preview.TLabel")

def change_project():
    global project_name, task_name
    name = combo.get()                      # .get() lit le choix, comme select.value en JS
    if name == NO_PROJECT:                  # « aucun projet » : plus de projet en cours
        project_name = ""
        task_name = ""
        update_label()
        return
    open_project(name)

def tick():
    if start_time is None:          # timer arrêté → on ne se reprogramme pas
        return
    elapsed = int(time.time() - start_time)    # secondes écoulées
    h = elapsed // 3600
    m = (elapsed % 3600) // 60
    s = elapsed % 60
    timer_label.config(text=f"{h:02d}:{m:02d}:{s:02d}")
    window.after(1000, tick)        # on se relance dans 1 seconde

def toggle_timer():
    global start_time
    if start_time is None:                       # arrêté → on démarre
        combo.config(state="disabled")
        delete_button.config(state="disabled")
        new_button.config(state="disabled")
        for widget in task_controls:
            widget.config(state="disabled")
        start_time = time.time()
        refresh_pencils()                         # pas de renommage pendant le timer
        timer_button.config(text="Stop", style="Danger.TButton")
        timer_label.config(style="TimerRunning.TLabel")          # le chrono passe en couleur
        tick()
    else:                                         # en marche → on arrête
        combo.config(state="readonly")       # readonly : on choisit dans la liste, sans pouvoir écrire
        delete_button.config(state="normal")
        new_button.config(state="normal")
        for widget in task_controls:
            widget.config(state="normal")
        task_combo.config(state="readonly")
        hours =round((time.time() - start_time) / 3600, 2)
        started_at = time.strftime("%H:%M", time.localtime(start_time))   # heure de démarrage du timer
        start_time = None
        refresh_pencils()
        timer_button.config(text="Start")
        refresh_card_colors()                     # « Start » reprend la couleur de la tâche
        timer_label.config(text="00:00:00", style="Timer.TLabel")
        # timer oublié ? « Discard » (ou Échap) n'enregistre rien
        if confirm_long_duration(hours, "Did you forget to stop the timer?", cancel_text="Discard"):
            add_count(hours, at=started_at)

def show_profiles():
    """Fenêtre « Who's tracking? », par-dessus l'application : choisir un profil ou en créer un.
    Renvoie le nom choisi, ou None si on ferme / annule (on garde alors le profil en cours)."""
    c = THEMES[theme_name]
    users = []                            # rempli par fill() ci-dessous
    dialog = tk.Toplevel(window)
    dialog.withdraw()                     # cachée pendant la construction
    dialog.title("Profiles")
    dialog.configure(bg=c["card"])
    dialog.resizable(False, False)
    dialog.transient(window)              # reste au-dessus de la fenêtre principale
    result = {"value": None}

    frame = ttk.Frame(dialog, style="Card.TFrame", padding=(24, 20))
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Who's tracking?", style="DialogTitle.TLabel").pack(anchor="w")
    ttk.Label(frame, text="Choose your profile, or create a new one.", style="Muted.TLabel").pack(anchor="w", pady=(4, 12))

    # Liste des profils (≈ <select size="…">) ; le profil en cours est présélectionné
    profiles = tk.Listbox(frame, height=min(max(len(list_users()), 3), 8), activestyle="none", exportselection=False,
                          bg=c["card2"], fg=c["text"], selectbackground=c["accent"], selectforeground=c["on_accent"],
                          relief="flat", highlightthickness=0, font=(FONT, 11), width=30)
    def fill(select):
        """(Re)remplit la liste des profils et sélectionne `select`."""
        users[:] = list_users()                    # [:] : on remplace le contenu de la même liste
        profiles.delete(0, "end")
        for user in users:
            profiles.insert("end", "  " + user + ("   (current)" if user == current_user else ""))
        if select in users:
            profiles.selection_set(users.index(select))
            profiles.see(users.index(select))
    fill(current_user)
    profiles.pack(fill="x")

    def selected_profile():
        chosen = profiles.curselection()
        return users[chosen[0]] if chosen else None

    def rename_selected():
        old = selected_profile()
        if old is None:
            return
        message = f"New name for the profile {old}:"
        while True:                                # on redemande tant que le nom n'est pas valide
            new = ask_text("Rename profile", message, initial=old, ok_text="Rename")
            dialog.grab_set()                      # la fenêtre des profils redevient modale
            if new is None or new.strip() == old:  # Annuler, ou nom inchangé
                return
            new = new.strip()                      # (les majuscules sont gardées, contrairement aux projets)
            if not valid_user_name(new):
                message = f"Use letters, numbers, spaces, - _ . only.\nNew name for the profile {old}:"
            elif new.lower() in (u.lower() for u in users if u != old):
                message = f"A profile named {new} already exists.\nNew name for the profile {old}:"
            else:
                break
        rename_profile(old, new)
        error.config(text="")
        fill(new)

    def delete_selected():
        name = selected_profile()
        if name is None:
            return
        if name == current_user:
            error.config(text="This profile is open: switch to another one first.")
            return
        answer = ask_confirm("Delete profile", f"Delete the profile {name} and ALL its data "
                                               "(projects, tasks, entries)?\nThis cannot be undone.")
        dialog.grab_set()
        if not answer:
            return
        delete_user(name)
        error.config(text="")
        fill(current_user)

    manage = ttk.Frame(frame, style="Card.TFrame")       # sous la liste : renommer / supprimer
    manage.pack(fill="x", pady=(6, 0))
    ttk.Button(manage, text="Delete", width=0, style="Small.GhostDanger.TButton",
               command=delete_selected).pack(side="right")
    ttk.Button(manage, text="Rename", width=0, style="Small.Secondary.TButton",
               command=rename_selected).pack(side="right", padx=(0, 6))

    # Nouveau profil
    ttk.Label(frame, text="New profile", style="Muted.TLabel").pack(anchor="w", pady=(14, 2))
    row = ttk.Frame(frame, style="Card.TFrame")
    row.pack(fill="x")
    new_name = ttk.Entry(row)
    new_name.pack(side="left", fill="x", expand=True)
    error = ttk.Label(frame, text="", style="PreviewError.TLabel")
    error.pack(anchor="w", pady=(4, 0))

    def open_selected(event=None):
        chosen = profiles.curselection()           # ≈ select.selectedIndex en JS
        if chosen:
            result["value"] = users[chosen[0]]
            dialog.destroy()

    def create(event=None):
        name = new_name.get().strip()
        if not valid_user_name(name):
            error.config(text="Use letters, numbers, spaces, - _ . only.")
        elif name.lower() in (u.lower() for u in users):
            error.config(text=f"A profile named {name} already exists.")
        else:
            result["value"] = name
            dialog.destroy()

    def cancel(event=None):
        dialog.destroy()

    ttk.Button(row, text="+  Create", style="Secondary.TButton", command=create).pack(side="left", padx=(8, 0))
    buttons = ttk.Frame(frame, style="Card.TFrame")
    buttons.pack(fill="x", pady=(16, 0))
    ttk.Button(buttons, text="Open", style="Primary.TButton", command=open_selected).pack(side="right")
    ttk.Button(buttons, text="Cancel", style="Secondary.TButton", command=cancel).pack(side="right", padx=(0, 8))
    profiles.bind("<Double-1>", open_selected)     # double-clic sur un profil = l'ouvrir
    profiles.bind("<Return>", open_selected)
    new_name.bind("<Return>", create)
    dialog.bind("<Escape>", cancel)                 # Échap = garder le profil en cours
    dialog.protocol("WM_DELETE_WINDOW", cancel)     # la croix ne ferme que cette fenêtre

    # Centrée sur la fenêtre principale
    dialog.update_idletasks()
    x = window.winfo_rootx() + (window.winfo_width() - dialog.winfo_reqwidth()) // 2
    y = window.winfo_rooty() + (window.winfo_height() - dialog.winfo_reqheight()) // 3
    dialog.geometry(f"+{x}+{y}")
    dialog.deiconify()
    set_dark_title_bar(theme_name == "dark", dialog)
    dialog.grab_set()                     # « modale » : on ne peut plus cliquer sur la fenêtre principale
    profiles.focus_set()
    window.wait_window(dialog)            # on attend la fermeture (≈ await en JS)
    return result["value"]

def rename_profile(old, new):
    """Renomme un profil (son dossier). Si c'est le profil ouvert : titre et bouton suivent."""
    global current_user
    rename_user(old, new)
    if old == current_user:
        current_user = new
        window.title(f"Time Tracker — {current_user}")
        user_button.config(text=f"⇄  {current_user}")

def open_profiles():
    """Bouton « ⇄ profil » (et lancement) : fenêtre des profils, puis changement si on en choisit un autre."""
    chosen = show_profiles()
    if chosen and chosen != current_user:
        switch_profile(chosen)

def switch_profile(name):
    """Change de profil sans relancer : on enregistre le timer, puis on recharge toutes les données."""
    global current_user
    if start_time is not None:
        toggle_timer()                      # le temps du timer est enregistré pour le profil actuel
    set_user(name)
    current_user = name
    load_profile_data()
    # On repart d'un affichage neutre : filtres vidés, récap replié, sections comme ce profil les a laissées
    recap_expanded.clear()
    history_filter.set(ALL_TASKS)
    for entry in (task_filter, project_filter):
        entry.delete(0, "end")
        entry.event_generate("<FocusOut>")   # le placeholder revient
    for title, show in section_shows:
        show(title not in settings.get("collapsed", []))
    window.title(f"Time Tracker — {current_user}")
    user_button.config(text=f"⇄  {current_user}")
    apply_theme()                            # le thème de ce profil
    update_label()

def on_close():
    if start_time is not None:     # le timer tourne ?
        toggle_timer()                     # → on l'arrête (et donc on enregistre le temps)
    settings["window_size"] = f"{window.winfo_width()}x{window.winfo_height()}"   # rouverte à la même taille
    save_settings(settings)
    window.destroy()                # on ferme vraiment la fenêtre

# ----- Récap -----
RECAP_WIDTH = 54            # largeur du récap, en caractères (police à chasse fixe : tout s'aligne)
BAR_WIDTH = 10              # longueur de la plus grande barre

def period_presets():
    """Les périodes rapides : nom → (premier jour, dernier jour)."""
    today = date.today()
    monday = today - timedelta(days=today.weekday())        # weekday() : lundi = 0 … dimanche = 6
    first = today.replace(day=1)
    next_month = (first + timedelta(days=32)).replace(day=1)  # +32 jours tombe toujours dans le mois suivant
    last_month_end = first - timedelta(days=1)
    return {
        "This week": (monday, monday + timedelta(days=6)),
        "Last week": (monday - timedelta(days=7), monday - timedelta(days=1)),
        "This month": (first, next_month - timedelta(days=1)),
        "Last month": (last_month_end.replace(day=1), last_month_end),
    }

def set_period(name):
    """Clic sur une période rapide : on remplit les deux dates, et le récap suit."""
    start, end = period_presets()[name]
    start_entry.set_date(start)
    end_entry.set_date(end)
    show_recap()

def refresh_period_chips(start, end):
    """La période rapide qui correspond aux dates choisies est mise en valeur (en gris foncé, sans couleur)."""
    presets = period_presets()
    for name, chip in period_chips.items():
        active = presets[name] == (start, end)
        chip.config(style="ChipSelected.TButton" if active else "Chip.TButton")

def show_recap(event=None):
    """Recalcule le récap. Appelée à chaque changement de dates ou de saisies (pas besoin de bouton)."""
    try:
        start = date.fromisoformat(start_entry.get().strip())
        end = date.fromisoformat(end_entry.get().strip())
    except ValueError:
        write_recap([[("Expected format: YYYY-MM-DD", "error")]])
        return
    refresh_period_chips(start, end)
    if start > end:
        write_recap([[("Start date must be before end date", "error")]])
        return

    selected = filter_by_dates(entries, start.isoformat(), end.isoformat())
    totals = compute_totals(selected)
    if not totals:
        write_recap([[("No entries in this period", "muted")]])
        return

    total = sum(totals.values())
    biggest = max(totals.values())

    def bar(hours, char="█"):
        return char * max(1, round(hours / biggest * BAR_WIDTH))   # même échelle pour projets et tâches

    # Chaque ligne = une liste de morceaux (texte, style) : chaque morceau a sa propre couleur
    # :<14 = aligné à gauche sur 14 caractères, :>7 = aligné à droite sur 7 (≈ padEnd / padStart)
    lines = [[(f"  {'Project':<14}{'Hours':>7}{'Days':>7}{'Share':>7}", "muted")]]
    recap_toggles.clear()                         # tag cliquable de chaque ligne de projet → nom du projet
    for name, hours in sorted(totals.items(), key=lambda item: item[1], reverse=True):   # le plus gros en haut
        color = project_color(name)
        task_totals = compute_task_totals(selected, name)
        has_tasks = list(task_totals) != [""]
        opened = name in recap_expanded
        # Projet avec des tâches : ▸ (replié) / ▾ (déplié) à la place du ●, et la ligne est cliquable
        marker = ("▾ " if opened else "▸ ") if has_tasks else "● "
        click = ()
        if has_tasks:
            click = (f"toggle{len(recap_toggles)}",)
            recap_toggles[click[0]] = name
        lines.append([(marker, (f"color_{color}",) + click), (f"{name[:13]:<14}", (f"color_{color}", "bold") + click),
                      (f"{format_duration(hours):>7}", ("bold",) + click), (f"{format_days(hours):>7}", ("muted",) + click),
                      (f"{hours / total:>7.0%}  ", ("muted",) + click), (bar(hours), (f"color_{color}",) + click)])
        if has_tasks and opened:                  # tâches affichées seulement si le projet est déplié
            for task, task_hours in sorted(task_totals.items(), key=lambda item: item[1], reverse=True):
                # chaque tâche dans sa couleur (la même que dans l'historique) ; « sans tâche » reste discret
                t_color = task_color(task, name)
                t_tag = f"color_{t_color}" if t_color else "muted"
                lines.append([("  · ", t_tag), (f"{(task or '(no task)')[:12]:<12}", t_tag),
                              (f"{format_duration(task_hours):>7}", "muted"), (" " * 16, None),
                              (bar(task_hours, "━"),                               # ━ : barre fine pour les tâches
                               f"color_{t_color}" if t_color else f"soft_{color}")])

    worked_days = len({e["day"] for e in selected})          # {…} = ensemble : chaque jour compté une fois
    lines.append([("─" * RECAP_WIDTH, "rule")])
    lines.append([(f"  {'Total':<14}", ("accent", "bold")), (f"{format_duration(total):>7}", ("accent", "bold")),
                  (f"{format_days(total):>7}", "accent")])
    lines.append([(f"  {worked_days} day{'s' if worked_days > 1 else ''} worked · "
                   f"{format_duration(total / worked_days)} per day on average", "muted")])
    write_recap(lines)

def toggle_recap_project(name):
    """Clic sur la ligne d'un projet dans le récap : déplie / replie ses tâches."""
    if name in recap_expanded:
        recap_expanded.remove(name)
    else:
        recap_expanded.add(name)
    show_recap()

def bind_recap_toggles():
    """Rend cliquables les lignes de projet du récap (main au survol, clic = déplier / replier)."""
    for tag, name in recap_toggles.items():
        recap_text.tag_bind(tag, "<Button-1>", lambda event, n=name: toggle_recap_project(n))
        recap_text.tag_bind(tag, "<Enter>", lambda event: recap_text.config(cursor="hand2"))
        recap_text.tag_bind(tag, "<Leave>", lambda event: recap_text.config(cursor="arrow"))

def write_recap(lines):
    """Affiche les lignes du récap dans la zone de texte, chaque morceau avec son style de couleur."""
    recap_text.config(state="normal")            # on déverrouille pour écrire
    recap_text.delete("1.0", "end")              # "1.0" = ligne 1, caractère 0 : le début du texte
    for i, line in enumerate(lines):
        if i:
            recap_text.insert("end", "\n")
        for text, tags in line:
            recap_text.insert("end", text, tags)
    recap_text.config(height=len(lines), state="disabled")   # hauteur = nombre de lignes, puis lecture seule
    recap_text.config(cursor="arrow")
    bind_recap_toggles()

def delete_project(name=None):
    """Supprime le projet `name` (par défaut : le projet en cours) et toutes ses saisies."""
    global entries, project_name, task_name   # on REMPLACE ces variables → global obligatoire
    old = name or project_name
    if not old or start_time is not None:     # pas de suppression pendant le timer
        return

    answer = ask_confirm("Delete project",                 # ≈ confirm() en JS
                         f"Delete the project {old} and all its entries?\nThis cannot be undone.")
    if not answer:
        return

    entries = remove_project(entries, old)
    save_entries(entries)
    if old in projects:                    # on l'enlève aussi des projets créés à la main
        projects.remove(old)
        save_projects(projects)
    if old in tasks:                       # et ses tâches
        del tasks[old]
        save_tasks(tasks)
    forget_project_color(old)              # sa couleur redevient libre
    if old in task_dates:
        del task_dates[old]
        save_task_dates(task_dates)

    if old == project_name:                # on a supprimé le projet en cours
        task_name = ""
        names = project_names()
        if names:
            project_name = names[0]      # on bascule sur le premier projet restant
        else:
            project_name = ""            # plus aucun projet
    update_label()

def refresh_history(event=None):
    """Remplit le tableau avec les saisies du projet en cours : filtrées par le champ de recherche,
    triées selon la colonne choisie (par défaut : la plus récente en haut)."""
    history.delete(*history.get_children())     # on vide le tableau (* = déplie la liste en paramètres)
    # enumerate donne (position, saisie) : on garde la position dans entries pour pouvoir la modifier ensuite
    rows = [(i, e) for i, e in enumerate(entries) if e["project"] == project_name]

    # Filtre par tâche (liste déroulante en haut) : ses choix suivent les tâches du projet
    choices = [ALL_TASKS] + task_names()
    if any(not e.get("task") for i, e in rows):
        choices.append(NO_TASK_LABEL)                # du temps saisi sans tâche
    history_filter.config(values=choices)
    if history_filter.get() not in choices:          # tâche supprimée, ou autre projet
        history_filter.set(ALL_TASKS)
    chosen = history_filter.get()
    if chosen != ALL_TASKS:
        wanted = "" if chosen == NO_TASK_LABEL else chosen
        rows = [(i, e) for i, e in rows if e.get("task", "") == wanted]

    # Tri (Date : le jour puis l'heure ; à égalité : l'ordre de saisie)
    keys = {"day": lambda row: (row[1]["day"], row[1].get("time", ""), row[0]),
            "task": lambda row: ((row[1].get("task") or "~").lower(), row[1]["day"], row[1].get("time", ""), row[0]),
            "hours": lambda row: (row[1]["hours"], row[1]["day"], row[1].get("time", ""), row[0])}
    rows.sort(key=keys[history_sort["column"]], reverse=history_sort["reverse"])
    for i, e in rows:
        history.insert("", "end", iid=str(i), tags=task_tags(e.get("task", "")),   # couleur de la tâche
                       values=(e["day"], e.get("task", "") or "—", format_duration(e["hours"]), EDIT_ICON, DELETE_ICON))

def refresh_projects():
    """Remplit le tableau de tous les projets : total, jours et dernière activité."""
    projects_tree.delete(*projects_tree.get_children())
    totals = compute_totals(entries)

    last_day = {}                       # dernière date de saisie de chaque projet
    for e in entries:
        name = e["project"]
        if name not in last_day or e["day"] > last_day[name]:
            last_day[name] = e["day"]

    names = project_names()
    text = entry_text(project_filter).strip().lower()      # recherche « Find a project »
    if text:
        names = [n for n in names if text in n.lower()]
    # Tri : clic sur un titre de colonne (par défaut : dernière activité, la plus récente en haut)
    # .get(n, "") : un projet sans saisie n'a pas de date
    keys = {"name": lambda n: n.lower(), "hours": lambda n: totals.get(n, 0), "days": lambda n: totals.get(n, 0),
            "last": lambda n: last_day.get(n, "")}
    names.sort(key=keys[project_sort["column"]], reverse=project_sort["reverse"])
    for name in names:
        hours = totals.get(name, 0)
        tags = (f"color_{project_color(name)}",)                     # chaque projet a sa couleur
        if name == project_name:
            tags += ("current",)                                      # le projet en cours est en gras
        projects_tree.insert("", "end", iid=name, tags=tags,
                             values=("●  " + name, format_duration(hours), format_days(hours),
                                     last_day.get(name, "—"), EDIT_ICON, DELETE_ICON))

def open_selected_project():
    """Double-clic dans « All projects » : ce projet devient le projet en cours."""
    if start_time is not None:          # pas de changement de projet pendant le timer
        return
    selection = projects_tree.selection()
    if not selection:
        return
    combo.set(selection[0])
    change_project()

def icon_at(tree, event):
    """Si la souris est sur le crayon ou la croix d'une ligne du tableau `tree` : ("edit" ou "delete", ligne).
    Sinon (None, None). Les deux tableaux (historique, projets) ont des colonnes nommées "edit" et "delete"."""
    row = tree.identify_row(event.y)                   # iid de la ligne sous la souris ("" si aucune)
    column = tree.identify_column(event.x)             # "#1", "#2"… : numéro de la colonne sous la souris
    if not row or not column[1:].isdigit():
        return None, None
    name = tree["columns"][int(column[1:]) - 1]        # "#4" → 4e colonne → son nom
    if name not in ("edit", "delete"):
        return None, None
    return name, row

def on_icon_motion(event):
    """La main apparaît au-dessus des icônes, pour montrer qu'on peut cliquer (≈ cursor: pointer)."""
    event.widget.config(cursor="hand2" if icon_at(event.widget, event)[0] else "")

def on_history_click(event):
    """Clic sur le crayon → modifier la saisie ; clic sur ✕ → la supprimer."""
    action, row = icon_at(history, event)
    if action is None:
        return
    history.selection_set(row)                         # la ligne cliquée devient la ligne sélectionnée
    if action == "edit":
        edit_entry()
    else:
        delete_entry()
    return "break"                                     # « break » : Tkinter ne traite pas ce clic plus loin

def on_history_double_click(event):
    if icon_at(history, event)[0] is None:             # double-clic sur une icône : déjà traité au premier clic
        edit_entry()

def on_projects_click(event):
    """Dans « All projects » : crayon → renommer ce projet ; ✕ → le supprimer (même s'il n'est pas en cours)."""
    action, row = icon_at(projects_tree, event)
    if action is None:
        return
    projects_tree.selection_set(row)
    if action == "edit":
        rename_current_project(row)                    # row = l'iid de la ligne = le nom du projet
    else:
        delete_project(row)
    return "break"

def on_projects_double_click(event):
    if icon_at(projects_tree, event)[0] is None:
        open_selected_project()

def selected_index():
    """Position dans entries de la ligne sélectionnée, ou None si rien n'est sélectionné."""
    selection = history.selection()
    if not selection:
        return None
    return int(selection[0])

def edit_entry():
    i = selected_index()
    if i is None:
        return
    e = entries[i]
    text = format_duration(e["hours"])         # "1h20", "25 min" : relu tel quel par parse_duration
    day = e["day"]
    where = e["project"] + (f" › {e['task']}" if e.get("task") else "")
    hint = "Duration and date. Examples: 1.5 · 1h30 · 1:30 · 45m"
    message = f"{where}\n{hint}"
    while True:                  # on redemande tant que la durée ou la date n'est pas valide
        answer = themed_dialog("Edit entry", message, with_input=True, initial=text, initial_date=day,
                               ok_text="Save")
        if answer is None:       # bouton Annuler
            return
        text, day = answer
        new_hours = parse_duration(text)
        try:
            date.fromisoformat(day)
        except ValueError:       # date tapée à la main et invalide
            message = f"“{day}” is not a valid date (YYYY-MM-DD).\n{hint}"
            day = e["day"]
            continue
        if new_hours is None:
            message = f"“{text}” is not a valid duration.\n{hint}"
            continue
        if confirm_long_duration(new_hours):
            break
        message = f"{where}\n{hint}"                 # durée longue refusée : on redemande
    e["hours"] = new_hours
    e["day"] = day               # l'historique est trié par date : la ligne change de place si besoin
    save_entries(entries)
    update_label()

def delete_entry():
    i = selected_index()
    if i is None:
        return
    e = entries[i]
    at = f" at {e['time']}" if e.get("time") else ""
    if not ask_confirm("Delete entry", f"Delete {format_duration(e['hours'])} on {e['day']}{at}?"):
        return
    entries.pop(i)               # retire l'élément à cette position (≈ splice(i, 1) en JS)
    save_entries(entries)
    update_label()

def delete_all_entries():
    """Supprime toutes les saisies du projet en cours, mais garde le projet (à 0h)."""
    global entries                     # on REMPLACE la liste → global obligatoire
    count = len(history.get_children())
    if not project_name or count == 0:
        return
    total = round(project_total(), 2)
    if not ask_confirm("Delete all entries",
                       f"Delete all {count} entries of {project_name} ({format_duration(total)})?\n"
                       "The project itself is kept.", ok_text="Delete all"):
        return
    entries = remove_project(entries, project_name)
    save_entries(entries)
    if project_name not in projects:   # le projet n'a plus de saisie : on le garde dans projects.json
        projects.append(project_name)
        save_projects(projects)
    update_label()

# ----- Fenêtres de dialogue au design de l'application -----
# Les fenêtres toutes faites de Tkinter (messagebox, simpledialog) gardent le style Windows.
# On construit donc les nôtres avec un Toplevel (= une fenêtre secondaire), et nos styles.
def themed_dialog(title, message, with_input=False, initial="", ok_text="OK",
                  ok_style="Primary.TButton", show_cancel=True, cancel_text="Cancel", initial_date=None):
    """Ouvre une petite fenêtre et attend qu'elle soit fermée.
    Renvoie : le texte tapé (avec champ), (texte, date) si initial_date est donnée,
    True (sans champ), ou None si on annule."""
    c = THEMES[theme_name]
    dialog = tk.Toplevel(window)
    dialog.withdraw()                     # cachée pendant la construction
    dialog.title(title)
    dialog.configure(bg=c["card"])
    dialog.resizable(False, False)
    dialog.transient(window)              # reste au-dessus de la fenêtre principale, sans icône dans la barre des tâches

    result = {"value": None}              # un dictionnaire, pour pouvoir le modifier dans ok() ci-dessous

    frame = ttk.Frame(dialog, style="Card.TFrame", padding=(24, 20))
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=title, style="DialogTitle.TLabel").pack(anchor="w")
    ttk.Label(frame, text=message, style="Muted.TLabel", wraplength=340, justify="left").pack(anchor="w", pady=(6, 0))

    entry = None
    date_entry = None
    if with_input and initial_date:       # champ + calendrier sur la même ligne : « [1h30] on [2026-10-19] »
        row = ttk.Frame(frame, style="Card.TFrame")
        row.pack(fill="x", pady=(14, 0))
        entry = ttk.Entry(row, width=14)
        entry.pack(side="left")
        ttk.Label(row, text="on", style="Muted.TLabel").pack(side="left", padx=8)
        date_entry = FixedDateEntry(row, **calendar_options)
        date_entry.configure(**calendar_colors(c))
        date_entry.set_date(date.fromisoformat(initial_date))
        date_entry.pack(side="left")
    elif with_input:
        entry = ttk.Entry(frame, width=36)
        entry.pack(fill="x", pady=(14, 0))
    if entry:
        entry.insert(0, initial)
        entry.select_range(0, "end")      # texte présélectionné : on peut le remplacer directement

    buttons = ttk.Frame(frame, style="Card.TFrame")
    buttons.pack(fill="x", pady=(20, 0))

    def ok(event=None):
        if date_entry:
            result["value"] = (entry.get(), date_entry.get())
        else:
            result["value"] = entry.get() if entry else True
        dialog.destroy()

    def cancel(event=None):
        dialog.destroy()

    ttk.Button(buttons, text=ok_text, style=ok_style, command=ok).pack(side="right")
    if show_cancel:
        ttk.Button(buttons, text=cancel_text, style="Secondary.TButton", command=cancel).pack(side="right", padx=(0, 8))
    dialog.bind("<Return>", ok)           # Entrée = valider
    dialog.bind("<Escape>", cancel)       # Échap = annuler
    dialog.protocol("WM_DELETE_WINDOW", cancel)

    # Centrer sur la fenêtre principale
    dialog.update_idletasks()
    x = window.winfo_rootx() + (window.winfo_width() - dialog.winfo_reqwidth()) // 2
    y = window.winfo_rooty() + (window.winfo_height() - dialog.winfo_reqheight()) // 3
    dialog.geometry(f"+{x}+{y}")
    dialog.deiconify()
    set_dark_title_bar(theme_name == "dark", dialog)

    dialog.grab_set()                     # « modale » : on ne peut plus cliquer sur la fenêtre principale
    (entry or dialog).focus_set()
    window.wait_window(dialog)            # on attend la fermeture (≈ await en JS)
    return result["value"]

def ask_text(title, message, initial="", ok_text="OK"):
    """≈ prompt() en JS : renvoie le texte tapé, ou None si on annule."""
    return themed_dialog(title, message, with_input=True, initial=initial, ok_text=ok_text)

def ask_confirm(title, message, ok_text="Delete"):
    """≈ confirm() en JS, pour une action destructrice : renvoie True ou None."""
    return themed_dialog(title, message, ok_text=ok_text, ok_style="Danger.TButton")

def show_message(title, message):
    """≈ alert() en JS."""
    themed_dialog(title, message, show_cancel=False)

def toggle_theme():
    global theme_name
    if theme_name == "light":
        theme_name = "dark"
    else:
        theme_name = "light"
    settings["theme"] = theme_name
    save_settings(settings)          # on retient le choix pour le prochain lancement
    apply_theme()
    update_label()                   # la couleur du nom de projet dépend aussi du thème

def project_color(name):
    """Couleur (nom dans PROJECT_COLORS) d'un projet. Elle est choisie la première fois qu'on la demande,
    puis enregistrée dans settings.json : elle ne change plus.
    On prend la couleur la moins utilisée par les autres projets → chaque projet a la sienne (jusqu'à 12)."""
    if not name:
        return "muted"
    colors = settings.setdefault("project_colors", {})     # {"projet": "couleur"}
    if colors.get(name) not in PROJECT_COLORS:
        used = [colors[n] for n in project_names() if n != name and n in colors]
        # Couleur qu'avait le projet avant (calculée à partir de son nom) : on la garde si elle est libre
        previous = OLD_COLORS[sum(ord(ch) for ch in name) % len(OLD_COLORS)]
        if previous in used or previous not in PROJECT_COLORS:
            # min(..., key=used.count) : la couleur qui apparaît le moins (la première en cas d'égalité)
            previous = min(PROJECT_COLORS, key=used.count)
        colors[name] = previous
        save_settings(settings)
    return colors[name]

def forget_project_color(old, new=None):
    """Projet renommé (new) : il garde sa couleur (et ses tâches aussi). Projet supprimé : couleurs libérées."""
    for key in ("project_colors", "task_colors"):          # task_colors : {"projet": {"tâche": "couleur"}}
        colors = settings.get(key, {})
        if old in colors:
            value = colors.pop(old)
            if new:
                colors[new] = value
            save_settings(settings)

def task_color(task, project=None):
    """Couleur d'une tâche (None pour « sans tâche ») d'un projet (par défaut : le projet en cours).
    Comme pour les projets : choisie une fois, enregistrée dans settings.json,
    et différente des autres tâches du même projet."""
    if not task:
        return None
    project = project or project_name
    colors = settings.setdefault("task_colors", {}).setdefault(project, {})
    if colors.get(task) not in TASK_COLORS:      # (une ancienne couleur de la palette des projets est remplacée)
        used = [colors[t] for t in task_names(project) if t != task and t in colors]
        colors[task] = min(TASK_COLORS, key=used.count)   # la couleur la moins utilisée par les autres tâches
        save_settings(settings)
    return colors[task]

def forget_task_color(old, new=None):
    """Tâche renommée (new) : elle garde sa couleur. Tâche supprimée : sa couleur est libérée."""
    colors = settings.get("task_colors", {}).get(project_name, {})
    if old in colors:
        value = colors.pop(old)
        if new:
            colors[new] = value
        save_settings(settings)

def task_tags(task, current=False):
    """Tags d'une ligne de tableau pour cette tâche : sa couleur, + gras si c'est la tâche en cours."""
    color = task_color(task)
    tags = (f"color_{color}",) if color else ()
    return tags + (("current",) if current else ())

# ----- Boutons arrondis -----
# Tkinter ne sait pas faire de border-radius. Astuce : on DESSINE une petite image aux coins arrondis,
# et ttk l'étire pour remplir le bouton en gardant les coins intacts (≈ border-image en CSS).
def hex_to_rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))     # "#4f46e5" → (79, 70, 229)

def mix(color, other, amount):
    """Mélange deux couleurs : amount=1 → `color`, amount=0 → `other` (≈ color-mix() en CSS)."""
    a, b = hex_to_rgb(color), hex_to_rgb(other)
    r, g, bl = (round(a[k] * amount + b[k] * (1 - amount)) for k in range(3))
    return f"#{r:02x}{g:02x}{bl:02x}"

def corner_coverage(px, py, size):
    """Part (0 à 1) du pixel (px, py) qui est à l'intérieur du rectangle arrondi.
    On teste 4×4 points dans le pixel : c'est ce qui rend les coins lisses (anticrénelage)."""
    inside = 0
    for i in range(4):
        for j in range(4):
            x = px + (i + 0.5) / 4
            y = py + (j + 0.5) / 4
            # centre du cercle de coin le plus proche
            cx = min(max(x, RADIUS), size - RADIUS)
            cy = min(max(y, RADIUS), size - RADIUS)
            if (x - cx) ** 2 + (y - cy) ** 2 <= RADIUS ** 2:
                inside += 1
    return inside / 16

def draw_rounded(image, fill, background):
    """Dessine un rectangle arrondi de couleur `fill` sur `background` dans l'image."""
    size = image.width()
    f = hex_to_rgb(fill)
    b = hex_to_rgb(background)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            cover = corner_coverage(x, y, size)
            r, g, bl = (round(b[k] + (f[k] - b[k]) * cover) for k in range(3))   # mélange des 2 couleurs
            row.append(f"#{r:02x}{g:02x}{bl:02x}")
        rows.append("{" + " ".join(row) + "}")
    image.put(" ".join(rows))

def create_rounded_buttons():
    """Crée une fois pour toutes les images et les styles de boutons arrondis (les couleurs viennent après)."""
    size = RADIUS * 2 + 1
    for kind in BUTTON_KINDS:
        images = {state: tk.PhotoImage(width=size, height=size) for state in ("normal", "hover", "disabled")}
        rounded_images[kind] = images
        style.element_create(f"{kind}.rounded", "image", images["normal"],
                             ("disabled", images["disabled"]), ("pressed", images["hover"]),
                             ("active", images["hover"]),       # ≈ :disabled, :active, :hover en CSS
                             border=RADIUS, sticky="nsew")
        # Le bouton = l'image arrondie, avec dedans une marge, avec dedans le texte
        style.layout(f"{kind}.TButton", [(f"{kind}.rounded", {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])

def color_buttons(c):
    """Redessine les boutons arrondis avec les couleurs du thème."""
    # kind: (couleur normale, au survol, désactivé, couleur autour du bouton, couleur du texte)
    specs = {
        "Primary": (c["accent"], c["accent_hover"], c["disabled_bg"], c["card"], c["on_accent"]),
        "Secondary": (c["card2"], c["border"], c["disabled_bg"], c["card"], c["text"]),
        "Danger": (c["danger"], c["danger_hover"], c["disabled_bg"], c["card"], c["on_accent"]),
        "GhostDanger": (c["card"], c["card2"], c["card"], c["card"], c["danger"]),
        "Toggle": (c["bg"], c["card2"], c["bg"], c["bg"], c["muted"]),
        "Chip": (c["card2"], c["border"], c["disabled_bg"], c["card"], c["muted"]),           # période rapide
        "ChipSelected": (c["border"], mix(c["border"], c["text"], 0.85),                     # choix gris (sans tâche)
                         c["disabled_bg"], c["card"], c["text"]),
    }
    for name in ALL_COLORS:
        color = c[name]
        specs[f"Hover{name.title()}"] = (c["card2"], mix(color, c["card"], 0.22),        # gris au repos,
                                         c["disabled_bg"], c["card"], c["text"])         # teinté au survol
    for kind, (normal, hover, disabled, around, text_color) in specs.items():
        images = rounded_images[kind]
        draw_rounded(images["normal"], normal, around)
        draw_rounded(images["hover"], hover, around)
        draw_rounded(images["disabled"], disabled, around)
        style.configure(f"{kind}.TButton", foreground=text_color, padding=(14, 7), font=(FONT, 10), anchor="center")
        style.map(f"{kind}.TButton", foreground=[("disabled", c["disabled_fg"])])
    for name in ALL_COLORS:                  # Hover… : le texte prend aussi la couleur au survol
        style.map(f"Hover{name.title()}.TButton",
                  foreground=[("disabled", c["disabled_fg"]), ("pressed", c[name]), ("active", c[name])])
    style.configure("Chip.TButton", padding=(10, 4), font=(FONT, 9))   # petites options : plus petites que les boutons
    # « Small.GhostDanger » hérite de « GhostDanger » (couleurs, coins arrondis), en plus compact
    style.configure("Small.GhostDanger.TButton", padding=(8, 2), font=(FONT, 9))
    style.configure("Small.Secondary.TButton", padding=(8, 2), font=(FONT, 9))
    style.configure("ChipSelected.TButton", padding=(10, 4), font=(FONT, 9))
    for name in ALL_COLORS:                  # « Small.HoverPink » … : un Hover de la taille d'une chip (h / min)
        style.configure(f"Small.Hover{name.title()}.TButton", padding=(10, 4), font=(FONT, 9))

def set_dark_title_bar(dark, win=None):
    """Barre de titre Windows sombre ou claire (spécifique à Windows 10/11)."""
    win = win or window              # la fenêtre principale par défaut
    try:
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass       # autre système, ou Windows trop ancien : on garde la barre par défaut

def apply_theme():
    """Applique la palette du thème en cours à tous les styles (≈ changer les variables CSS)."""
    c = THEMES[theme_name]
    window.configure(bg=c["bg"])
    set_dark_title_bar(theme_name == "dark")

    # Base : "." = tous les éléments (≈ * en CSS)
    style.configure(".", background=c["bg"], foreground=c["text"], font=(FONT, 10),
                    bordercolor=c["border"], troughcolor=c["card"], insertcolor=c["text"],
                    selectbackground=c["accent"], selectforeground=c["on_accent"])
    style.configure("TFrame", background=c["bg"])
    style.configure("Card.TFrame", background=c["card"])

    # Textes
    style.configure("TLabel", background=c["bg"], foreground=c["text"])
    style.configure("Title.TLabel", background=c["bg"], foreground=c["text"], font=(FONT + " Semibold", 16))
    style.configure("Section.TLabel", background=c["bg"], foreground=c["muted"], font=(FONT, 8, "bold"))
    for name in ALL_COLORS:
        # titre de section coloré, et pastilles du logo
        style.configure(f"Section{name.title()}.TLabel", background=c["bg"], foreground=c[name],
                        font=(FONT, 8, "bold"))
        style.configure(f"Dot{name.title()}.TLabel", background=c["bg"], foreground=c[name], font=(FONT, 13))
    refresh_card_colors()                    # bandes, titres de section, boutons « + New … »
    style.configure("Card.TLabel", background=c["card"], foreground=c["text"])
    style.configure("Muted.TLabel", background=c["card"], foreground=c["muted"])
    style.configure("Placeholder.TEntry", foreground=c["muted"])        # texte d'exemple d'un champ vide
    style.configure("Pencil.TLabel", background=c["card"], foreground=c["muted"], font=(ICON_FONT, 12))
    for name in ALL_COLORS:
        style.configure(f"Pencil{name.title()}.TLabel", background=c["card"], foreground=c[name], font=(ICON_FONT, 12))
    style.configure("Preview.TLabel", background=c["card"], font=(FONT + " Semibold", 10))   # couleur : refresh_card_colors()
    style.configure("PreviewError.TLabel", background=c["card"], foreground=c["danger"])
    style.configure("DateWarning.TLabel", background=c["card"], foreground=c["amber"], font=(FONT + " Semibold", 10))
    style.configure("DialogTitle.TLabel", background=c["card"], foreground=c["text"], font=(FONT + " Semibold", 13))
    style.configure("ProjectName.TLabel", background=c["card"], foreground=c["accent"], font=(FONT + " Semibold", 26))
    style.configure("TaskName.TLabel", background=c["card"], foreground=c["pink"], font=(FONT + " Semibold", 16))
    style.configure("Total.TLabel",background=c["card"], foreground=c["text"], font=(FONT + " Semibold", 16))
    style.configure("TaskTotal.TLabel", background=c["card"], foreground=c["text"], font=(FONT + " Semibold", 12))
    # chrono : couleur de la tâche en cours, voir refresh_card_colors()
    style.configure("Timer.TLabel", background=c["card"], font=(FONT + " Light", 28))
    style.configure("TimerRunning.TLabel", background=c["card"], font=(FONT + " Light", 28))

    # Champs de saisie : liste déroulante, calendriers
    for name in ("TEntry", "TCombobox", "DateEntry"):
        style.configure(name, fieldbackground=c["card2"], background=c["card2"], foreground=c["text"],
                        bordercolor=c["card2"], lightcolor=c["card2"], darkcolor=c["card2"],
                        arrowcolor=c["muted"], insertcolor=c["text"], padding=6,
                        selectbackground=c["accent"], selectforeground=c["on_accent"])
        style.map(name,
                  fieldbackground=[("disabled", c["disabled_bg"]), ("readonly", c["card2"])],
                  background=[("disabled", c["disabled_bg"]), ("active", c["card2"]), ("pressed", c["card2"])],
                  foreground=[("disabled", c["disabled_fg"])],
                  arrowcolor=[("disabled", c["disabled_fg"]), ("active", c["text"])],
                  bordercolor=[("focus", c["accent"])], lightcolor=[("focus", c["accent"])])

    # Liste qui s'ouvre sous chaque combobox (ce n'est pas un élément ttk : on la configure directement)
    for box in (combo, task_combo, history_filter):
        popdown = box.tk.eval(f"ttk::combobox::PopdownWindow {box}")
        box.tk.call(f"{popdown}.f.l", "configure", "-background", c["card"], "-foreground", c["text"],
                    "-selectbackground", c["accent"], "-selectforeground", c["on_accent"],
                    "-borderwidth", 0, "-font", f"{{{FONT}}} 10")

    # Boutons arrondis
    color_buttons(c)

    # Tableaux (historique et projets)
    style.configure("Treeview", background=c["card"], fieldbackground=c["card"], foreground=c["text"],
                    bordercolor=c["card"], lightcolor=c["card"], darkcolor=c["card"],
                    rowheight=28, borderwidth=0, font=(FONT, 10))
    style.map("Treeview", background=[("selected", c["accent"])], foreground=[("selected", c["on_accent"])])
    # Tableau des tâches : ligne sélectionnée surlignée légèrement, en neutre (pas le violet vif)
    style.map("Tasks.Treeview", background=[("selected", c["border"])], foreground=[("selected", c["text"])])
    style.configure("Treeview.Heading", background=c["card"], foreground=c["muted"], font=(FONT, 9),
                    relief="flat", bordercolor=c["card"], lightcolor=c["card"], darkcolor=c["card"])
    style.map("Treeview.Heading", background=[("active", c["card"])])
    style.configure("Vertical.TScrollbar", background=c["card2"], troughcolor=c["card"],
                    bordercolor=c["card"], lightcolor=c["card2"], darkcolor=c["card2"],
                    arrowcolor=c["muted"], gripcount=0)
    style.map("Vertical.TScrollbar", background=[("active", c["border"])])
    for name in ALL_COLORS:
        projects_tree.tag_configure(f"color_{name}", foreground=c[name])
    projects_tree.tag_configure("current", font=(FONT + " Semibold", 10))
    for name in ALL_COLORS:
        tasks_tree.tag_configure(f"color_{name}", foreground=c[name])
        history.tag_configure(f"color_{name}", foreground=c[name])
    tasks_tree.tag_configure("current", font=(FONT + " Semibold", 10), background=c["card2"])   # tâche en cours

    # Récap : zone de texte (tk.Text, pas ttk) → couleurs données directement, et un style par couleur
    recap_text.config(bg=c["card"], fg=c["text"], selectbackground=c["accent"], selectforeground=c["on_accent"])
    for name in ALL_COLORS:
        recap_text.tag_configure(f"color_{name}", foreground=c[name])
    for name in ALL_COLORS:
        recap_text.tag_configure(f"soft_{name}", foreground=mix(c[name], c["card"], 0.45))   # barres des tâches
    recap_text.tag_configure("muted", foreground=c["muted"])
    recap_text.tag_configure("accent", foreground=c["text"])         # ligne « Total » : sans couleur
    recap_text.tag_configure("rule", foreground=c["border"])
    recap_text.tag_configure("error", foreground=c["danger"])
    recap_text.tag_configure("bold", font=("Consolas", 10, "bold"))

    # Calendriers
    for entry in (start_entry, end_entry, add_date):
        entry.configure(**calendar_colors(c))   # ** = "déplie" le dictionnaire en paramètres (≈ ...spread en JS)

    # Texte du bouton de thème : on propose toujours l'autre thème
    if theme_name == "light":
        theme_button.config(text="☾  Dark")
    else:
        theme_button.config(text="☀  Light")

def card_color(title):
    """Couleur d'une section : celle du projet en cours (Project) ou de la tâche en cours (Task).
    None pour les autres sections, ou s'il n'y a pas de projet / pas de tâche."""
    if title == "Project" and project_name:
        return project_color(project_name)
    if title == "Task" and task_name:
        return task_color(task_name)
    return None

def refresh_card_colors():
    """Applique la règle « couleur du projet ou de la tâche, sinon aucune couleur » :
    bande à gauche des cartes, titres de section, et couleur au survol des boutons."""
    c = THEMES[theme_name]
    for stripe, title in section_stripes:
        # Add time et Timer : la bande de gauche suit aussi la tâche en cours (pas leur titre)
        color = card_color("Task" if title in ("Add time", "Timer") else title)
        # sans couleur : bande de la couleur de la carte (invisible, mais elle garde sa place : rien ne bouge)
        stripe.config(bg=c[color] if color else c["card"])
    for labels, title in section_titles:
        color = card_color(title)
        for label in labels:
            label.config(style=f"Section{color.title()}.TLabel" if color else "Section.TLabel")
    # Add time et Timer : boutons gris, qui prennent la couleur de la tâche seulement au survol
    # (la couleur de la carte, c'est la bande de gauche). « Stop » reste rouge pendant que le timer tourne.
    color = card_color("Task")
    hover = f"Hover{color.title()}.TButton" if color else "Secondary.TButton"
    for button in quick_buttons + [add_button]:
        button.config(style=hover)
    for unit, button in unit_buttons.items():              # l'unité choisie : gris foncé
        if unit == custom_unit:
            button.config(style="ChipSelected.TButton")
        else:
            button.config(style=f"Small.Hover{color.title()}.TButton" if color else "Chip.TButton")
    if start_time is None:
        timer_button.config(style=hover)
    style.configure("Timer.TLabel", foreground=c["muted"])            # chrono : gris à l'arrêt,
    style.configure("TimerRunning.TLabel", foreground=c["text"])      # texte normal quand il tourne
    style.configure("Preview.TLabel", foreground=c["text"])           # aperçu « → 1h30 »


def calendar_colors(c):
    """Couleurs d'un calendrier (DateEntry) pour la palette `c`."""
    return {
        "background": c["card"], "foreground": c["text"], "bordercolor": c["card"],
        "headersbackground": c["card"], "headersforeground": c["muted"],
        "normalbackground": c["card"], "normalforeground": c["text"],
        "weekendbackground": c["card"], "weekendforeground": c["text"],
        "othermonthbackground": c["card"], "othermonthwebackground": c["card"],
        "othermonthforeground": c["disabled_fg"], "othermonthweforeground": c["disabled_fg"],
        "selectbackground": c["accent"], "selectforeground": c["on_accent"],
    }

def section(parent, title, grow=False):
    """Crée un titre de section cliquable (pour replier / déplier) + une carte, et renvoie la carte.
    grow=True : la carte prend la hauteur libre quand on agrandit la fenêtre."""
    header = ttk.Frame(parent, cursor="hand2")            # cursor="hand2" : la main, comme sur un lien
    header.pack(fill="x", pady=(12, 4))
    arrow = ttk.Label(header, style="Section.TLabel", width=2, cursor="hand2")
    arrow.pack(side="left")
    title_label = ttk.Label(header, text=title.upper(), style="Section.TLabel", cursor="hand2")
    title_label.pack(side="left")
    section_titles.append(((arrow, title_label), title))  # refresh_card_colors() les colorie

    # La carte = une bande de couleur à gauche (≈ border-left en CSS) + le contenu
    outer = ttk.Frame(parent, style="Card.TFrame")
    stripe = tk.Frame(outer, width=4)                     # tk.Frame (pas ttk) : on peut lui donner un bg direct
    stripe.pack(side="left", fill="y")
    section_stripes.append((stripe, title))               # refresh_card_colors() la colorie
    card = ttk.Frame(outer, style="Card.TFrame", padding=14)
    card.pack(side="left", fill="both", expand=True)

    # Fonctions définies DANS section : chacune « se souvient » de sa propre carte et de sa flèche
    # (≈ une closure en JS)
    def show(visible):
        if visible:
            outer.pack(fill="both" if grow else "x", expand=grow, after=header)   # after=header : juste sous son titre
            arrow.config(text="▾")
        else:
            outer.pack_forget()                    # retire la carte de l'affichage, sans la détruire
            arrow.config(text="▸")
        update_min_size()

    def toggle(event):
        collapsed = settings.setdefault("collapsed", [])   # liste des sections repliées (créée si absente)
        if title in collapsed:
            collapsed.remove(title)
            show(True)
        else:
            collapsed.append(title)
            show(False)
        save_settings(settings)                    # on retient quelles sections sont repliées

    for widget in [header] + header.winfo_children():
        widget.bind("<Button-1>", toggle)          # clic sur le titre ou la flèche
    show(title not in settings.get("collapsed", []))
    section_shows.append((title, show))
    return card

def update_min_size():
    """Taille minimale de la fenêtre = celle de son contenu (on peut agrandir, pas rogner)."""
    window.update_idletasks()
    window.minsize(window.winfo_reqwidth(), window.winfo_reqheight())
# ======================= END FUNCTIONS =======================


window = tk.Tk() #on se place dans window
window.withdraw()                # on cache la fenêtre pendant sa construction (évite un flash sans couleurs)
window.title(f"Time Tracker — {current_user}")   # le profil en cours dans la barre de titre
window.resizable(True, True)     # redimensionnable ; taille minimale = le contenu (voir update_min_size)

# ttk.Style ≈ une feuille CSS : on définit des "classes" de style (ex. "Card.TFrame"),
# puis on les applique aux éléments avec style="...". Les couleurs sont remplies par apply_theme().
style = ttk.Style()
style.theme_use("clam")          # le thème "clam" accepte les couleurs personnalisées (pas le thème Windows par défaut)
style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])   # tableaux sans cadre
rounded_images = {}              # on garde les images ici, sinon Python les supprimerait de la mémoire
create_rounded_buttons()
section_stripes = []             # (bande, titre) de chaque section : voir refresh_card_colors()
section_titles = []              # ((flèche, titre), titre) de chaque section : idem
section_shows = []               # (titre, fonction show) de chaque section : pour changer de profil

# ======================= INTERFACE =======================
# Un Frame est une boîte qui regroupe des éléments (≈ <div>). padding = marge intérieure.
main = ttk.Frame(window, padding=(24, 18, 24, 24))
main.pack(fill="both", expand=True)

# ----- En-tête -----
header = ttk.Frame(main)
header.pack(fill="x")
for name in ("violet", "pink", "teal"):                  # petit logo : trois pastilles de couleur
    ttk.Label(header, text="●", style=f"Dot{name.title()}.TLabel").pack(side="left")
ttk.Label(header, text="Time Tracker", style="Title.TLabel").pack(side="left", padx=(8, 0))
theme_button = ttk.Button(header, command=toggle_theme, style="Toggle.TButton")
theme_button.pack(side="right")
user_button = ttk.Button(header, text=f"⇄  {current_user}", command=lambda: open_profiles(), style="Toggle.TButton")
user_button.pack(side="right", padx=(0, 4))    # le profil en cours ; clic = changer de profil

# ----- Deux colonnes (≈ display: flex avec 2 enfants) -----
columns = ttk.Frame(main)
columns.pack(fill="both", expand=True)
left = ttk.Frame(columns)
left.pack(side="left", fill="both", expand=True, anchor="n")
right = ttk.Frame(columns)
right.pack(side="left", fill="both", expand=True, anchor="n", padx=(20, 0))

# ===== Colonne de gauche =====

# ----- Section Project -----
project_box = section(left, "Project")

name_row = ttk.Frame(project_box, style="Card.TFrame")
name_row.pack(fill="x")
name_label = ttk.Label(name_row, style="ProjectName.TLabel", cursor="hand2")   # le nom du projet en cours, en grand
name_label.bind("<Double-1>", lambda event: rename_current_project())   # double-clic sur le nom → renommer
name_label.pack(side="left")
project_pencil = make_pencil(name_row, rename_current_project, lambda: project_color(project_name))   # crayon = renommer
new_button = ttk.Button(name_row, text="+  New project", command=new_project, style="Secondary.TButton")   # couleur : refresh_card_colors()
new_button.pack(side="right", anchor="n", pady=(6, 0))

total_row = ttk.Frame(project_box, style="Card.TFrame")
total_row.pack(anchor="w")
label = ttk.Label(total_row, style="Total.TLabel")                 # le total d'heures
label.pack(side="left")
sub_label = ttk.Label(total_row, style="Muted.TLabel")             # l'équivalent en jours, discret
sub_label.pack(side="left", padx=(10, 0), pady=(4, 0))

project_row = ttk.Frame(project_box, style="Card.TFrame")   # une ligne, dans laquelle on place les éléments côte à côte
project_row.pack(fill="x", pady=(14, 0))

# state="readonly" : on choisit dans la liste sans pouvoir écrire (≈ <select>) ; « + New project » sert à créer
combo = ttk.Combobox(project_row, width=22, state="readonly")   # valeurs remplies par update_label()
combo.pack(side="left")       # side="left" : côte à côte, de gauche à droite (≈ display: flex)
combo.bind("<<ComboboxSelected>>", lambda event: change_project())   # choix dans la liste

delete_button = ttk.Button(project_row, text="Delete project", command=delete_project, style="GhostDanger.TButton")
delete_button.pack(side="right")      # collé à droite

# ----- Section Task (plusieurs tâches par projet) -----
task_box = section(left, "Task", grow=True)

task_name_row = ttk.Frame(task_box, style="Card.TFrame")
task_name_row.pack(fill="x")
task_label = ttk.Label(task_name_row, style="TaskName.TLabel", cursor="hand2")   # la tâche en cours
task_label.bind("<Double-1>", lambda event: rename_current_task())     # double-clic sur le nom → renommer
task_label.pack(side="left")
task_pencil = make_pencil(task_name_row, rename_current_task, lambda: task_color(task_name) or "muted")
new_task_button = ttk.Button(task_name_row, text="+  New task", command=new_task, style="Secondary.TButton")
new_task_button.pack(side="right")

# Sous le nom, comme pour le projet : les heures, puis l'équivalent en jours (un peu plus petit que le projet)
task_total_row = ttk.Frame(task_box, style="Card.TFrame")
task_total_row.pack(fill="x")
task_hours_label = ttk.Label(task_total_row, style="TaskTotal.TLabel")
task_hours_label.pack(side="left")
task_days_label = ttk.Label(task_total_row, style="Muted.TLabel")
task_days_label.pack(side="left", padx=(10, 0), pady=(2, 0))

task_row = ttk.Frame(task_box, style="Card.TFrame")
task_row.pack(fill="x", pady=(10, 0))
task_combo = ttk.Combobox(task_row, width=20, state="readonly")   # choix seulement ; « + New task » sert à créer
task_combo.pack(side="left")
task_combo.bind("<<ComboboxSelected>>", lambda event: change_task())
# Recherche dans le tableau des tâches, juste à côté (loupe = icône « Search » de Windows)
ttk.Label(task_row, text="\ue721", style="Pencil.TLabel").pack(side="left", padx=(10, 4))
task_filter = ttk.Entry(task_row, width=12)
task_filter.pack(side="left", fill="x", expand=True, padx=(0, 10))   # prend toute la place libre
task_filter.bind("<KeyRelease>", refresh_tasks_table)     # à chaque touche, le tableau se filtre
task_filter.bind("<Escape>", lambda event: (task_filter.delete(0, "end"), refresh_tasks_table()))
set_placeholder(task_filter, "Find a task")
# « Delete all » : toutes les tâches du projet (une seule tâche : la ✕ au bout de sa ligne)
delete_all_tasks_button = ttk.Button(task_row, text="Delete all", width=0, command=delete_all_tasks,
                                     style="Small.GhostDanger.TButton")      # compact : plus de place au filtre
delete_all_tasks_button.pack(side="right", before=task_filter)   # before : placé avant le champ (qui s'étire)

tasks_list = ttk.Frame(task_box, style="Card.TFrame")
tasks_list.pack(fill="both", expand=True, pady=(8, 0))
tasks_tree = ttk.Treeview(tasks_list, columns=("name", "hours", "days", "created", "last", "delete"),
                          show="headings", height=4, selectmode="browse", style="Tasks.Treeview")   # 4 lignes
# Clic sur un titre de colonne → tri (voir sort_tasks_by)
for col, anchor in (("name", "w"), ("hours", "e"), ("days", "e"), ("created", "e"), ("last", "e")):
    tasks_tree.heading(col, text=TASK_HEADINGS[col], anchor=anchor, command=lambda c=col: sort_tasks_by(c))
tasks_tree.column("name", width=80, anchor="w")
tasks_tree.column("hours", width=54, anchor="e", stretch=False)   # stretch=False : seul le nom s'élargit
tasks_tree.column("days", width=46, anchor="e", stretch=False)
tasks_tree.column("created", width=76, anchor="e", stretch=False)
tasks_tree.column("last", width=90, anchor="e", stretch=False)
tasks_tree.column("delete", width=26, anchor="center", stretch=False)   # ✕ : supprimer cette tâche
show_sort_arrows(tasks_tree, TASK_HEADINGS, task_sort)        # flèches visibles dès le départ
tasks_tree.pack(side="left", fill="both", expand=True)
tasks_tree.bind("<Button-1>", on_tasks_click)                       # clic sur ✕ → supprimer la tâche
tasks_tree.bind("<Motion>", on_icon_motion)                          # main au-dessus des ✕
tasks_tree.bind("<Double-1>", on_tasks_double_click)                 # double-clic → choisir cette tâche
tasks_tree.bind("<Return>", lambda event: open_selected_task())
tasks_scroll = ttk.Scrollbar(tasks_list, orient="vertical", command=tasks_tree.yview)
tasks_scroll.pack(side="left", fill="y", padx=(4, 0))
tasks_tree.config(yscrollcommand=tasks_scroll.set)

task_controls = [task_combo, new_task_button, delete_all_tasks_button]   # bloqués pendant le timer

# ----- Section Add time -----
add_box = section(left, "Add time")

# La date en haut : elle s'applique aux boutons rapides ET à la durée libre
date_row = ttk.Frame(add_box, style="Card.TFrame")
date_row.pack(fill="x", pady=(0, 12))
ttk.Label(date_row, text="Date", style="Muted.TLabel").pack(side="left")
add_date = FixedDateEntry(date_row, width=11, date_pattern="yyyy-mm-dd", locale="en_GB",
                          showweeknumbers=False, borderwidth=0, font=(FONT, 9))
add_date.set_date(date.today())
add_date.pack(side="left", padx=(8, 10))
for sequence in ("<<DateEntrySelected>>", "<KeyRelease>", "<FocusOut>"):
    add_date.bind(sequence, refresh_add_date)     # le petit texte à côté suit la date choisie
day_hint = ttk.Label(date_row, style="Muted.TLabel")
day_hint.pack(side="left")
today_button = ttk.Button(date_row, text="Today", width=0, command=back_to_today, style="Chip.TButton")
# today_button n'est affiché (pack) que si la date n'est pas aujourd'hui : voir refresh_add_date()

quick_row = ttk.Frame(add_box, style="Card.TFrame")
quick_row.pack(fill="x")

# Une boucle pour créer les 5 boutons : (texte, heures) — dans la couleur de la tâche en cours
# (gris sans tâche) : voir refresh_card_colors()
add_buttons = [("+30m", 0.5), ("+1h", 1), ("+2h", 2), ("+3h", 3), ("+6h", 6)]
quick_buttons = []
for i, (text, hours) in enumerate(add_buttons):
    is_last = i == len(add_buttons) - 1
    button = ttk.Button(quick_row, text=text, width=5, style="Secondary.TButton",
                        command=lambda h=hours: add_quick(h))
    button.pack(side="left", expand=True, fill="x", padx=(0, 0 if is_last else 8))
    quick_buttons.append(button)

# Durée libre (à la date choisie en haut)
custom_row = ttk.Frame(add_box, style="Card.TFrame")
custom_row.pack(fill="x", pady=(12, 0))

ttk.Label(custom_row, text="Custom", style="Muted.TLabel").pack(side="left")
custom_entry = ttk.Entry(custom_row, width=9)
custom_entry.pack(side="left", padx=(8, 6))

# Unité d'un nombre tapé seul : heures (par défaut) ou minutes
custom_unit = "h"
unit_buttons = {}
for unit in ("h", "min"):
    button = ttk.Button(custom_row, text=unit, width=0, style="Chip.TButton",
                        command=lambda u=unit: set_custom_unit(u))
    button.pack(side="left", padx=(0, 4))
    unit_buttons[unit] = button
custom_entry.bind("<Return>", lambda event: add_custom_time())   # Entrée = ajouter
custom_entry.bind("<KeyRelease>", update_duration_preview)         # à chaque touche : aperçu de la durée

add_button = ttk.Button(custom_row, text="Add", width=6, command=add_custom_time, style="Secondary.TButton")
add_button.pack(side="right")          # couleur de la tâche en cours : voir refresh_card_colors()

# Aperçu : « → 15h » ou « → 15 min », pour savoir comment la saisie est comprise avant d'ajouter
duration_preview = ttk.Label(add_box, style="Muted.TLabel")
duration_preview.pack(anchor="w", pady=(8, 0))
update_duration_preview()
refresh_add_date()

# ----- Section Timer -----
timer_box = section(left, "Timer")

timer_label = ttk.Label(timer_box, text="00:00:00", style="Timer.TLabel")
timer_label.pack(side="left")

timer_button = ttk.Button(timer_box, text="Start", width=8, command=toggle_timer, style="Secondary.TButton")
timer_button.pack(side="right")

# ===== Colonne de droite =====

# ----- Section All projects -----
projects_box = section(right, "All projects")

# En haut : recherche « Find a project » sur toute la largeur
projects_top = ttk.Frame(projects_box, style="Card.TFrame")
projects_top.pack(fill="x", pady=(0, 6))
ttk.Label(projects_top, text="\ue721", style="Pencil.TLabel").pack(side="left", padx=(0, 4))
project_filter = ttk.Entry(projects_top)
project_filter.pack(side="left", fill="x", expand=True)
project_filter.bind("<KeyRelease>", lambda event: refresh_projects())   # à chaque touche, le tableau se filtre
project_filter.bind("<Escape>", lambda event: (project_filter.delete(0, "end"), refresh_projects()))
set_placeholder(project_filter, "Find a project")

projects_list = ttk.Frame(projects_box, style="Card.TFrame")   # le tableau et sa barre de défilement
projects_list.pack(fill="both", expand=True)

# Treeview = un tableau (≈ <table>) ; show="headings" : seulement les colonnes, sans arborescence
# Deux dernières colonnes : crayon (renommer) et ✕ (supprimer) sur chaque ligne, comme dans l'historique
projects_tree = ttk.Treeview(projects_list, columns=("name", "hours", "days", "last", "edit", "delete"),
                             show="headings", height=4, selectmode="browse")
# Clic sur un titre de colonne → tri (voir sort_projects_by)
for col, anchor in (("name", "w"), ("hours", "e"), ("days", "e"), ("last", "e")):
    projects_tree.heading(col, anchor=anchor, command=lambda c=col: sort_projects_by(c))
show_sort_arrows(projects_tree, PROJECT_HEADINGS, project_sort)
projects_tree.column("name", width=130, anchor="w")
projects_tree.column("hours", width=60, anchor="e", stretch=False)   # e = east : aligné à droite, comme des chiffres
projects_tree.column("days", width=50, anchor="e", stretch=False)
projects_tree.column("last", width=96, anchor="e", stretch=False)
projects_tree.column("edit", width=27, anchor="center", stretch=False)
projects_tree.column("delete", width=27, anchor="center", stretch=False)
projects_tree.pack(side="left", fill="both", expand=True)
projects_tree.bind("<Button-1>", on_projects_click)                       # clic sur le crayon ou ✕
projects_tree.bind("<Motion>", on_icon_motion)                            # main au-dessus des icônes
projects_tree.bind("<Double-1>", on_projects_double_click)                # double-clic → ouvrir ce projet
projects_tree.bind("<Return>", lambda event: open_selected_project())

projects_scroll = ttk.Scrollbar(projects_list, orient="vertical", command=projects_tree.yview)
projects_scroll.pack(side="left", fill="y", padx=(4, 0))
projects_tree.config(yscrollcommand=projects_scroll.set)

# ----- Section History -----
history_box = section(right, "History", grow=True)

# En haut : filtre par tâche à gauche, « Delete all » à droite (aligné sur la colonne des ✕)
history_top = ttk.Frame(history_box, style="Card.TFrame")
history_top.pack(fill="x", pady=(0, 6))
delete_all_button = ttk.Button(history_top, text="Delete all", width=0, command=delete_all_entries,
                               style="Small.GhostDanger.TButton")
delete_all_button.pack(side="right")
history_filter = ttk.Combobox(history_top, width=18, state="readonly")   # valeurs : voir refresh_history
history_filter.set(ALL_TASKS)
history_filter.pack(side="left", fill="x", expand=True, padx=(0, 12))   # toute la largeur libre
history_filter.bind("<<ComboboxSelected>>", refresh_history)   # choix d'une tâche → l'historique se filtre

history_list = ttk.Frame(history_box, style="Card.TFrame")    # le tableau et sa barre de défilement
history_list.pack(fill="both", expand=True)

# Deux dernières colonnes : crayon (modifier) et ✕ (supprimer) sur chaque ligne
history = ttk.Treeview(history_list, columns=("day", "task", "hours", "edit", "delete"), show="headings",
                       height=6, selectmode="browse")             # 6 lignes visibles (au lieu de 4)
# Clic sur un titre de colonne → tri (voir sort_history_by)
for col, anchor in (("day", "w"), ("task", "w"), ("hours", "e")):
    history.heading(col, anchor=anchor, command=lambda c=col: sort_history_by(c))
show_sort_arrows(history, HISTORY_HEADINGS, history_sort)
history.column("day", width=100, anchor="w")
history.column("task", width=145, anchor="w")
history.column("hours", width=75, anchor="e", stretch=False)
history.column("edit", width=36, anchor="center", stretch=False)
history.column("delete", width=36, anchor="center", stretch=False)
history.pack(side="left", fill="both", expand=True)
history.bind("<Button-1>", on_history_click)              # clic sur le crayon ou ✕
history.bind("<Double-1>", on_history_double_click)       # double-clic sur une ligne → modifier
history.bind("<Motion>", on_icon_motion)                  # main au-dessus des icônes
history.bind("<Delete>", lambda event: delete_entry())    # touche Suppr → supprimer

scrollbar = ttk.Scrollbar(history_list, orient="vertical", command=history.yview)
scrollbar.pack(side="left", fill="y", padx=(4, 0))
history.config(yscrollcommand=scrollbar.set)
delete_all_button.pack_configure(padx=(0, scrollbar.winfo_reqwidth() + 4))   # + la barre : au-dessus des ✕

# ----- Section Recap -----
recap_box = section(right, "Recap")

# Périodes rapides (≈ des « chips ») : un clic remplit les deux dates
chips_row = ttk.Frame(recap_box, style="Card.TFrame")
chips_row.pack(fill="x", pady=(0, 10))
period_chips = {}
for name in period_presets():
    chip = ttk.Button(chips_row, text=name, width=0, style="Chip.TButton",    # width=0 : largeur du texte
                      command=lambda n=name: set_period(n))
    chip.pack(side="left", padx=(0, 6))
    period_chips[name] = chip

dates_row = ttk.Frame(recap_box, style="Card.TFrame")
dates_row.pack(fill="x")

calendar_options = {
    "width": 11,
    "date_pattern": "yyyy-mm-dd",      # même format que nos dates → show_recap n'a pas besoin de changer
    "locale": "en_GB",                 # anglais, semaine commençant le lundi
    "showweeknumbers": False,          # pas de numéros de semaine
    "borderwidth": 0,
    "font": (FONT, 9),
}

ttk.Label(dates_row, text="From", style="Muted.TLabel").pack(side="left")
start_entry = FixedDateEntry(dates_row, **calendar_options)
start_entry.set_date(period_presets()["This month"][0])    # par défaut : le mois en cours
start_entry.pack(side="left", padx=(6, 12))

ttk.Label(dates_row, text="To", style="Muted.TLabel").pack(side="left")
end_entry = FixedDateEntry(dates_row, **calendar_options)
end_entry.set_date(period_presets()["This month"][1])
end_entry.pack(side="left", padx=6)

for entry in (start_entry, end_entry):
    entry.bind("<<DateEntrySelected>>", show_recap)   # date choisie dans le calendrier → récap à jour
    entry.bind("<Return>", show_recap)                # date tapée au clavier + Entrée
    entry.bind("<FocusOut>", show_recap)              # … ou en quittant le champ

ttk.Button(dates_row, text="Update", width=9, command=show_recap, style="Secondary.TButton").pack(side="right")

# tk.Text (≈ un petit éditeur) plutôt qu'un Label : il permet une couleur différente pour chaque morceau de texte
recap_text = tk.Text(recap_box, width=RECAP_WIDTH, height=1, font=("Consolas", 10), borderwidth=0, highlightthickness=0,
                     wrap="none", cursor="arrow", state="disabled",
                     spacing1=2, spacing3=2)            # un peu d'espace entre les lignes (≈ line-height)
recap_text.pack(anchor="w", fill="x", pady=(14, 0))

apply_theme()    # tous les éléments existent : on applique les couleurs du thème
update_label()   # puis on remplit le total, l'historique et la liste des projets
update_min_size()
if "window_size" in settings:
    window.geometry(settings["window_size"])   # la taille de la dernière fois (jamais sous le minimum)
window.deiconify()                   # tout est prêt : on affiche la fenêtre
set_dark_title_bar(theme_name == "dark")   # (re)appliqué une fois la fenêtre visible

window.protocol("WM_DELETE_WINDOW", on_close)
window.mainloop()
