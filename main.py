# ======================= IMPORTS =======================
from datetime import date
import time
from tracker import (save_entries, load_entries, compute_totals, filter_by_dates,
                     load_tasks, save_tasks, compute_task_totals, format_duration, LONG_DURATION,
                     parse_duration, load_projects, save_projects, rename_project, rename_task,
                     load_task_dates, save_task_dates, format_days,
                     list_users, valid_user_name, set_user, last_user)

# ======================= FUNCTIONS =======================
def ask_date(question):
    while True:
        value = input(question)
        try:
            date.fromisoformat(value)
            return value
        except ValueError:
            print('Expected format: YYYY-MM-DD')

def ask_project():
    while True:
        name = input("project name ? ").strip().lower()
        if name:
            return name
        print("Project name cannot be empty")


def ask_task():
    """Demande la tâche du projet en cours ("" = aucune tâche). Une nouvelle tâche est enregistrée."""
    known = tasks.get(project_name, [])
    if known:
        print("Tasks: " + ", ".join(known))
    name = input("task name ? (empty = no task) ").strip().lower()
    if name and name not in known:
        tasks.setdefault(project_name, []).append(name)   # setdefault : crée la liste si besoin
        save_tasks(tasks)
        dates = load_task_dates()                         # date de création (affichée dans l'interface)
        dates.setdefault(project_name, {})[name] = today
        save_task_dates(dates)
        print(f"Task {name} created")
    return name


def add_entry(hours, day=None, at=None):
    """Ajoute `hours` heures au projet (et à la tâche) en cours, le jour `day` (aujourd'hui par défaut).
    `at` = l'heure de la saisie "HH:MM" (par défaut : maintenant)."""
    entry = {"project": project_name, "day": day or today, "time": at or time.strftime("%H:%M"), "hours": hours}
    if task_name:
        entry["task"] = task_name       # pas de clé "task" pour le temps compté sur le projet seul
    entries.append(entry)


def ask_custom_time():
    """Demande une durée libre et sa date, montre comment elle est comprise, puis l'ajoute.
    Renvoie True si du temps a été ajouté."""
    while True:
        text = input("duration ? (a number alone = hours · 15m = 15 min · 1h30 · 1:30, empty = cancel) ")
        if not text.strip():
            return False
        hours = parse_duration(text)
        if hours is not None:
            break
        print("Invalid duration")

    while True:
        day = input("day ? (YYYY-MM-DD, empty = today) ").strip() or today
        try:
            date.fromisoformat(day)
            break
        except ValueError:
            print("Expected format: YYYY-MM-DD")

    # Aperçu : comment la saisie est comprise (15 → 15h, 15m → 15 min) avant d'enregistrer
    duration = format_duration(hours)
    on = project_name + (f" > {task_name}" if task_name else "")
    print(f"→ {duration} on {on}, {day}")
    if hours > LONG_DURATION:           # au-delà de 8h : réponse « y » obligatoire
        print(f"{duration} is more than {LONG_DURATION}h. Did you mean minutes? (type 15m for 15 min)")
        answer = input(f"Keep {duration}? (y/n) ")
        ok = answer == "y"
    else:                               # sinon Entrée suffit (Y majuscule = choix par défaut)
        ok = input("Add? (Y/n) ").strip().lower() in ("", "y")
    if not ok:
        print("Nothing added")
        return False
    add_entry(hours, day)
    return True


def ask_new_name(kind, old, taken):
    """Demande un nouveau nom pour `old`. Renvoie le nom, ou None si annulé (vide) ou inchangé.
    `taken` = les noms déjà utilisés : on redemande tant que le nom est pris."""
    while True:
        name = input(f"new name for the {kind} {old} ? (empty = cancel) ").strip().lower()
        if not name or name == old:
            return None
        if name not in taken:
            return name
        print(f"A {kind} named {name} already exists")


def rename_current_project():
    """Renomme le projet en cours, dans les saisies, projects.json et tasks.json. Renvoie le nom à jour."""
    projects = load_projects()          # projets créés dans l'interface graphique (même sans heures)
    taken = {e["project"] for e in entries} | set(projects)     # ensemble des noms (≈ new Set() en JS)
    new = ask_new_name("project", project_name, taken)
    if new is None:
        print("Nothing renamed")
        return project_name
    rename_project(entries, project_name, new)
    save_entries(entries)
    if project_name in projects:
        projects[projects.index(project_name)] = new
        save_projects(projects)
    if project_name in tasks:
        tasks[new] = tasks.pop(project_name)
        save_tasks(tasks)
    dates = load_task_dates()                 # les dates de création des tâches suivent le projet
    if project_name in dates:
        dates[new] = dates.pop(project_name)
        save_task_dates(dates)
    print(f"Project {project_name} renamed to {new}")
    return new


def rename_current_task():
    """Renomme la tâche en cours du projet en cours. Renvoie le nom à jour."""
    taken = set(tasks.get(project_name, []))
    taken |= {e["task"] for e in entries if e["project"] == project_name and e.get("task")}
    new = ask_new_name("task", task_name, taken)
    if new is None:
        print("Nothing renamed")
        return task_name
    rename_task(entries, project_name, task_name, new)
    save_entries(entries)
    project_tasks = tasks.setdefault(project_name, [])
    if task_name in project_tasks:
        project_tasks[project_tasks.index(task_name)] = new
    else:
        project_tasks.append(new)
    save_tasks(tasks)
    dates = load_task_dates()                 # la tâche renommée garde sa date de création
    if task_name in dates.get(project_name, {}):
        dates[project_name][new] = dates[project_name].pop(task_name)
        save_task_dates(dates)
    print(f"Task {task_name} renamed to {new}")
    return new


def print_totals(entry_list):
    totals = compute_totals(entry_list)
    for name, hours in totals.items():
        print(f"Projet {name} total: {format_duration(hours)} ({format_days(hours, unit=True)})")
        task_totals = compute_task_totals(entry_list, name)
        if list(task_totals) != [""]:          # le projet a des tâches : détail en retrait
            for task, task_hours in task_totals.items():
                print(f"    - {task or '(no task)'}: {format_duration(task_hours)}")
    if not totals:
        print("No entries in this period")


def project_total():
    total = 0
    for e in entries:
        if e["project"] == project_name:
            total += e["hours"]
    return total

# ======================= PROFIL =======================
def ask_user():
    """Choix du profil au lancement : un nom existant, ou un nouveau nom pour créer un profil."""
    users = list_users()
    default = last_user()
    if users:
        print("Profiles: " + ", ".join(users))
    while True:
        prompt = f"profile ? (empty = {default}) " if default else "profile ? (new name to create one) "
        name = input(prompt).strip() or default
        for user in users:                         # même nom sans tenir compte des majuscules
            if user.lower() == name.lower():
                return user
        if valid_user_name(name):
            print(f"Profile {name} created")
            return name
        print("Use letters, numbers, spaces, - _ . only")

set_user(ask_user())             # toutes les données sont lues / écrites dans data/<profil>/

# ======================= LECTURE DU FICHIER =======================
entries = load_entries()
tasks = load_tasks()          # tâches de chaque projet : {"projet": ["tâche", ...]}

project_name = ask_project()
task_name = ""                # "" = aucune tâche

today = date.today().isoformat()   # "2026-10-14" (texte)
print(today)

while True:
    total = 0
    for e in entries:
        if e["project"] == project_name:
            total += e["hours"]
    print(f">> Current project: {project_name} ({format_duration(total)})")
    if task_name:
        task_total = compute_task_totals(entries, project_name).get(task_name, 0)
        print(f">> Current task: {task_name} ({format_duration(task_total)})")

    print("----- Menu -----")
    print("30: +30min; 1: +1h; 2: +2h; 3: +3h; 6: +6h; c: custom; d: dates, s: start timer, p: change project; t: change task; n: rename; r: recap, delete: delete project; e: exit")
    choice = (input("choice ? ")).lower()

    if choice == "30":
        add_entry(0.5)
    elif choice == "1":
        add_entry(1)
    elif choice == "2":
        add_entry(2)
    elif choice == "3":
        add_entry(3)
    elif choice == "6":
        add_entry(6)

    elif choice == "c":
        if not ask_custom_time():
            continue

    elif choice == "d":
        start = ask_date("start date (YYYY-MM-DD) ? ")
        end = ask_date("end date (YYYY-MM-DD) ? ")

        if start > end:
            print("Start date must be before end date")
            continue
        selected = filter_by_dates(entries, start, end)
        print_totals(selected)
        continue


    elif choice == "s":
        t0 = time.time()
        on = project_name + (f" > {task_name}" if task_name else "")
        print(f"Timer started on {on} - Press enter to stop")
        input() #on attend "Entrer" pour stopper le timer
        t1 = time.time()
        elapsed = (t1 - t0)/3600
        rounded_elapsed = round(elapsed,2)
        if rounded_elapsed > LONG_DURATION:      # timer oublié ? on demande avant d'enregistrer
            duration = format_duration(rounded_elapsed)
            print(f"{duration} is more than {LONG_DURATION}h. Did you forget to stop the timer?")
            answer = input(f"Keep {duration}? (y/n) ")
            if answer != "y":
                print("Timer discarded")
                continue
        add_entry(rounded_elapsed, at=time.strftime("%H:%M", time.localtime(t0)))   # heure de démarrage


    elif choice == "p":
        project_name = ask_project()
        task_name = ""            # nouveau projet : on repart sans tâche
        continue

    elif choice == "t":
        task_name = ask_task()
        continue

    elif choice == "n":
        what = input("rename the project or the task ? (p/t) ").strip().lower()
        if what == "p":
            project_name = rename_current_project()
        elif what == "t" and task_name:
            task_name = rename_current_task()
        elif what == "t":
            print("No current task: choose one first with t")
        else:
            print("Invalid choice")
        continue

    elif choice == "r":
        print("----- Recap -----")
        print_totals(entries)
        continue

    elif choice == "delete":
        to_delete = ask_project()

        # 1. Préparation de la liste sans le projet
        kept = []
        for e in entries:
            if e["project"].lower() != to_delete:
                kept.append(e)

        # 2. le projet existe-t-il ?
        if len(kept) == len(entries):
            print(f"Project {to_delete} does not exist")
            continue

        # Confirmation
        answer = input(f"Are you sure you want to delete {to_delete}? (y/n) ")
        if answer != "y":
            print(f"Project {to_delete} was not deleted")
            continue

        # Suppression
        entries = kept
        save_entries(entries)
        if to_delete in tasks:            # ses tâches disparaissent aussi
            del tasks[to_delete]
            save_tasks(tasks)
        dates = load_task_dates()         # … avec leurs dates de création
        if to_delete in dates:
            del dates[to_delete]
            save_task_dates(dates)
        print(f"Project {to_delete} deleted")
        if to_delete == project_name:
            project_name = (input("project name ? ")).lower()
            task_name = ""
        continue


    elif choice == "e":
        break
    else:
        print("Invalid choice")
        continue

    last = entries[-1]
    # print(f"+{last['hours']}h on {last['project']} {last['day']}")
    save_entries(entries)


print("Bye!")
print_totals(entries)
save_entries(entries)

