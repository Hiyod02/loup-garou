import json, os, shutil, tempfile
from datetime import datetime
from kivy.utils import platform

def _get_app_dir():
    if platform == 'android':
        try:
            from jnius import autoclass, cast
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            context = cast('android.content.Context', PythonActivity.mActivity)
            return context.getFilesDir().getAbsolutePath()
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), ".loup_garou")

APP_DIR = _get_app_dir()
GROUPS_FILE = os.path.join(APP_DIR, "groups.json")
STATS_FILE = os.path.join(APP_DIR, "stats.json")
GAME_FILE = os.path.join(APP_DIR, "current_game.json")

def _read(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError, TypeError): return default

def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix="tmp_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)

def load_groups():
    data = _read(GROUPS_FILE, [])
    if isinstance(data, dict): data = data.get("groups", [])
    return data if isinstance(data, list) else []

def save_group(name, players):
    name = name.strip()
    if not name: raise ValueError("Le nom du groupe est obligatoire.")
    groups = load_groups()
    entry = {"name": name, "players": list(players), "count": len(players),
             "saved_at": datetime.now().isoformat(timespec="seconds")}
    groups = [g for g in groups if g.get("name", "").casefold() != name.casefold()]
    groups.append(entry); _write(GROUPS_FILE, groups)
    return entry

def delete_group(name):
    _write(GROUPS_FILE, [g for g in load_groups() if g.get("name") != name])

def save_current_game(game, reveal_index=None, stage=None, lover_index=None, night_state=None):
    previous = _read(GAME_FILE, {}) or {}
    data = game.to_dict()
    if night_state is None and isinstance(previous, dict) and "_night_state" in previous:
        data["_night_state"] = previous["_night_state"]
    elif night_state is not None:
        data["_night_state"] = night_state
    data["_stage"] = stage or ("day" if game.phase == "day" else "night")
    if reveal_index is not None: data["_reveal_index"] = int(reveal_index)
    if lover_index is not None: data["_lover_index"] = int(lover_index)
    _write(GAME_FILE, data)

def load_current_game():
    data = _read(GAME_FILE, None)
    return data if isinstance(data, dict) and data.get("players") else None

def clear_current_game():
    try: os.remove(GAME_FILE)
    except OSError: pass

def load_stats():
    data = _read(STATS_FILE, {"players": {}, "history": []})
    data.setdefault("players", {}); data.setdefault("history", [])
    data.pop("scoring", None)
    return data

def save_stats(data): _write(STATS_FILE, data)

def export_stats(destination):
    if not os.path.exists(STATS_FILE): save_stats(load_stats())
    shutil.copy2(STATS_FILE, destination)

def import_stats(source):
    with open(source, "r", encoding="utf-8") as f: data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("players"), dict):
        raise ValueError("Fichier de statistiques invalide.")
    data.setdefault("history", [])
    data.pop("scoring", None)
    save_stats(data)
