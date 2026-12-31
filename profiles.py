"""Persistent player/group registry and match archive (SQLite).
The database lives in the app's private data directory and survives APK updates
when package id and signing key are unchanged.
"""
import os, sqlite3, uuid, json
from datetime import datetime

DB_PATH = None

def configure(path=None):
    global DB_PATH

    if path is not None:
        DB_PATH = os.path.abspath(path)
    elif DB_PATH is None:
        # Initialisation de secours uniquement : un appel ultérieur sans
        # argument ne doit jamais déplacer la base déjà ouverte.
        from kivy.app import App
        app = App.get_running_app()
        if app and getattr(app, "user_data_dir", None):
            data_dir = app.user_data_dir
        else:
            from kivy.utils import platform
            if platform == 'android':
                from jnius import autoclass, cast
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                context = cast('android.content.Context', PythonActivity.mActivity)
                data_dir = context.getFilesDir().getAbsolutePath()
            else:
                data_dir = os.path.join(os.path.expanduser("~"), ".loup_garou")
        DB_PATH = os.path.join(data_dir, 'profiles.sqlite3')

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _ensure_schema()
    _recalculate_points()


def _ensure_schema():
    """Crée les tables manquantes (y compris dans une sauvegarde restaurée)."""
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS players(id TEXT PRIMARY KEY, name TEXT NOT NULL, avatar TEXT DEFAULT 'initial', color TEXT DEFAULT '#355D82', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS groups(id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS memberships(group_id TEXT NOT NULL, player_id TEXT NOT NULL, PRIMARY KEY(group_id,player_id), FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE, FOREIGN KEY(player_id) REFERENCES players(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS matches(id TEXT PRIMARY KEY, group_id TEXT, date TEXT NOT NULL, winner TEXT, details TEXT NOT NULL, FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS match_players(match_id TEXT NOT NULL, player_id TEXT NOT NULL, role TEXT, won INTEGER NOT NULL, points INTEGER NOT NULL, details TEXT, PRIMARY KEY(match_id,player_id), FOREIGN KEY(match_id) REFERENCES matches(id) ON DELETE CASCADE, FOREIGN KEY(player_id) REFERENCES players(id));
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS group_compositions(group_id TEXT PRIMARY KEY, composition TEXT NOT NULL, FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS soirees(id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS soiree_matches(soiree_id TEXT NOT NULL, match_id TEXT NOT NULL, round INTEGER NOT NULL, PRIMARY KEY(soiree_id, match_id), FOREIGN KEY(soiree_id) REFERENCES soirees(id) ON DELETE CASCADE, FOREIGN KEY(match_id) REFERENCES matches(id) ON DELETE CASCADE);
        ''')

_POINTS_UPDATED = False


def connect():
    if DB_PATH is None:
        raise RuntimeError("Base de données des profils non initialisée.")
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def _camp(role, is_lover):
    if is_lover: return "Couple"
    if role in ("Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups"): return "Loups-Garous"
    if role in ("Joueur de flûte", "Loup-Garou Blanc", "Ange", "Abominable Sectaire"): return "Solitaire"
    return "Village"


def _recalculate_points():
    """Recalcule tous les points archivés avec le barème actuel.

    Les parties archivées, l'historique, les statistiques des joueurs et les
    classements lisent tous match_players : la mise à jour des lignes suffit
    donc à recalculer tous les totaux. Le rôle d'origine et les joueurs
    infectés sont lus dans matches.details (players et journal) pour
    appliquer les règles du Chien-Loup, de l'Enfant Sauvage, du Voleur et de
    l'Ange ; une archive sans rôle d'origine utilise le rôle final.
    """
    global _POINTS_UPDATED
    if _POINTS_UPDATED: return
    import statistics as bareme
    with connect() as c:
        rows = list(c.execute('''SELECT mp.match_id, mp.player_id, mp.role, m.winner, m.details
                                 FROM match_players mp JOIN matches m ON m.id=mp.match_id'''))
        cache = {}
        updates = []
        for r in rows:
            mid = r["match_id"]
            if mid not in cache:
                try: details = json.loads(r["details"]) if r["details"] else {}
                except Exception: details = {}
                if not isinstance(details, dict): details = {}
                origin = {}
                pseudo_id = {}
                for pdata in details.get("players") or []:
                    if isinstance(pdata, dict) and pdata.get("id"):
                        origin[pdata["id"]] = pdata.get("initial_role") or pdata.get("role")
                        if pdata.get("pseudo"):
                            pseudo_id[pdata["pseudo"]] = pdata["id"]
                infectes_pseudos = {e.get("target") for e in details.get("journal") or []
                                    if isinstance(e, dict)
                                    and e.get("action") == "Infect Père des Loups"
                                    and e.get("result") == "infecté, devient Loup-Garou"}
                infectes = {pseudo_id[p] for p in infectes_pseudos if p in pseudo_id}
                cache[mid] = (set(details.get("lovers") or []), origin, infectes)
            lovers, origin, infectes = cache[mid]
            is_lover = r["player_id"] in lovers
            initial_role = origin.get(r["player_id"]) or r["role"]
            won = bareme.camp_won(_camp(r["role"], is_lover), r["winner"], r["role"])
            points = bareme.points_for(r["role"], won, is_lover, r["winner"], initial_role,
                                       r["player_id"] in infectes)
            updates.append((int(won), int(points), mid, r["player_id"]))
        if updates:
            c.executemany('UPDATE match_players SET won=?, points=? WHERE match_id=? AND player_id=?', updates)
    _POINTS_UPDATED = True


def add_player(name, avatar='initial', color='#355D82'):
    name=name.strip()
    if not name: raise ValueError('Le pseudo est obligatoire.')
    pid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO players VALUES(?,?,?,?,?)',(pid,name,avatar,color,datetime.now().isoformat(timespec='seconds')))
    return pid

def players(search=''):
    with connect() as c: return [dict(r) for r in c.execute('SELECT * FROM players WHERE name LIKE ? ORDER BY name COLLATE NOCASE',('%'+search+'%',))]

def update_player(pid,name=None,avatar=None,color=None):
    with connect() as c:
        row=c.execute('SELECT * FROM players WHERE id=?',(pid,)).fetchone()
        if not row: raise ValueError('Joueur introuvable.')
        c.execute('UPDATE players SET name=?, avatar=?, color=? WHERE id=?',(name.strip() if name else row['name'],avatar or row['avatar'],color or row['color'],pid))

def create_group(name, player_ids=()):
    gid=str(uuid.uuid4()); name=name.strip()
    if not name: raise ValueError('Nom du groupe obligatoire.')
    with connect() as c:
        c.execute('INSERT INTO groups VALUES(?,?,?)',(gid,name,datetime.now().isoformat(timespec='seconds')))
        c.executemany('INSERT INTO memberships VALUES(?,?)',[(gid,p) for p in player_ids])
    return gid

def groups():
    with connect() as c:
        out=[]
        for r in c.execute('SELECT g.*,COUNT(m.player_id) AS count FROM groups g LEFT JOIN memberships m ON m.group_id=g.id GROUP BY g.id ORDER BY g.name'):
            d=dict(r); d['players']=[dict(x) for x in c.execute('SELECT p.* FROM players p JOIN memberships m ON m.player_id=p.id WHERE m.group_id=? ORDER BY p.name',(d['id'],))]
            comp=c.execute('SELECT composition FROM group_compositions WHERE group_id=?',(d['id'],)).fetchone()
            try:
                d['composition']=json.loads(comp['composition']) if comp else None
            except Exception:
                d['composition']=None
            if not isinstance(d.get('composition'),dict): d['composition']=None
            out.append(d)
        return out

def save_group_composition(gid, composition):
    """Enregistre la composition de rôles associée à un groupe."""
    if not gid: raise ValueError('Groupe introuvable.')
    clean={str(role):int(count) for role,count in (composition or {}).items()}
    with connect() as c:
        row=c.execute('SELECT id FROM groups WHERE id=?',(gid,)).fetchone()
        if not row: raise ValueError('Groupe introuvable.')
        c.execute('INSERT INTO group_compositions VALUES(?,?) ON CONFLICT(group_id) DO UPDATE SET composition=excluded.composition',
                  (gid,json.dumps(clean,ensure_ascii=False)))

def add_to_group(gid,pid):
    with connect() as c: c.execute('INSERT OR IGNORE INTO memberships VALUES(?,?)',(gid,pid))

def remove_from_group(gid,pid):
    with connect() as c: c.execute('DELETE FROM memberships WHERE group_id=? AND player_id=?',(gid,pid))

def delete_group(gid):
    # La suppression d'un groupe supprime aussi son historique propre,
    # mais ne touche jamais aux fiches globales des joueurs.
    with connect() as c:
        c.execute('DELETE FROM matches WHERE group_id=?',(gid,))
        c.execute('DELETE FROM groups WHERE id=?',(gid,))

def save_match(group_id, winner, players_data, details):
    mid=str(uuid.uuid4()); now=datetime.now().isoformat(timespec='seconds')
    with connect() as c:
        c.execute('INSERT INTO matches VALUES(?,?,?,?,?)',(mid,group_id,now,winner,json.dumps(details,ensure_ascii=False)))
        for p in players_data:
            pid=p.get('id')
            if not pid: continue
            c.execute('INSERT INTO match_players VALUES(?,?,?,?,?,?)',(mid,pid,p.get('role'),int(bool(p.get('won'))),int(p.get('points',0)),json.dumps(p.get('journal',[]),ensure_ascii=False)))
    return mid

def history(group_id=None, limit=200):
    with connect() as c:
        if group_id: rows=c.execute('SELECT * FROM matches WHERE group_id=? ORDER BY date DESC LIMIT ?',(group_id,limit))
        else: rows=c.execute('SELECT * FROM matches ORDER BY date DESC LIMIT ?',(limit,))
        result=[]
        for r in rows:
            d=dict(r); d['details']=json.loads(d['details']); d['players']=[dict(x) for x in c.execute('SELECT mp.*,p.name FROM match_players mp JOIN players p ON p.id=mp.player_id WHERE match_id=?',(d['id'],))]; result.append(d)
        return result

def set_setting(key,value):
    with connect() as c: c.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,json.dumps(value,ensure_ascii=False)))

def get_setting(key,default=None):
    with connect() as c:
        r=c.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone()
        return json.loads(r['value']) if r else default

def backup(destination):
    import shutil
    os.makedirs(os.path.dirname(destination) or '.',exist_ok=True)
    with connect() as c:
        target=sqlite3.connect(destination); c.backup(target); target.close()

def reset_group_stats(gid):
    with connect() as c: c.execute('DELETE FROM matches WHERE group_id=?',(gid,))

def reset_all_stats():
    with connect() as c:
        c.execute('DELETE FROM matches')
        c.execute("DELETE FROM settings WHERE key='active_soiree'")

def player_stats(pid):
    with connect() as c:
        rows=list(c.execute('SELECT mp.*,m.date,m.winner FROM match_players mp JOIN matches m ON m.id=mp.match_id WHERE mp.player_id=? ORDER BY m.date, m.rowid',(pid,)))
    games=len(rows); wins=sum(int(r['won']) for r in rows); points=sum(int(r['points']) for r in rows)
    streak=best=0
    loss_streak=best_loss=0
    for r in rows:
        if r['won']:
            streak+=1; best=max(best,streak); loss_streak=0
        else:
            loss_streak+=1; best_loss=max(best_loss,loss_streak); streak=0
    roles={}
    role_map={}
    for r in rows:
        role=r['role'] or 'Inconnu'
        roles[role]=roles.get(role,0)+1
        entry=role_map.setdefault(role, {'role':role,'games':0,'wins':0,'losses':0,'points':0})
        won=int(r['won'] or 0)
        entry['games']+=1
        entry['wins']+=won
        entry['losses']+=0 if won else 1
        entry['points']+=int(r['points'] or 0)
    role_stats=[]
    for entry in role_map.values():
        entry['win_rate']=round(100.0*entry['wins']/entry['games'],1)
        entry['points_avg']=round(entry['points']/float(entry['games']),1)
        role_stats.append(entry)
    # Rôles les plus joués d'abord ; « Inconnu » reste en dernier.
    role_stats.sort(key=lambda e: (e['role']=='Inconnu', -e['games'], -e['wins'], e['role'].casefold()))
    favorite=sorted(roles.items(), key=lambda item: (-item[1], item[0]))[0][0] if roles else ''
    current=(streak if streak else -loss_streak) if games else 0
    return {'games':games,'wins':wins,'losses':games-wins,'win_rate':round(100*wins/games,1) if games else 0,
            'points':points,'points_avg':round(points/float(games),1) if games else 0,
            'best_score':max((int(r['points'] or 0) for r in rows), default=None),
            'best_streak':best,'best_loss_streak':best_loss,'current_streak':current,
            'roles':roles,'role_stats':role_stats,'favorite_role':favorite,
            'points_history':[{'date':r['date'],'points':r['points']} for r in rows]}


def favorite_role(pid, group_id=None, since=None):
    """Rôle le plus joué par un joueur, pour tous les groupes ou un seul."""
    query="""SELECT mp.role AS role FROM match_players mp JOIN matches m ON m.id=mp.match_id
             WHERE mp.player_id=? AND mp.role IS NOT NULL AND mp.role<>''"""
    args=[pid]
    if group_id: query+=' AND m.group_id=?'; args.append(group_id)
    if since: query+=' AND m.date>=?'; args.append(since)
    query+=' GROUP BY mp.role ORDER BY COUNT(*) DESC, mp.role COLLATE NOCASE LIMIT 1'
    with connect() as c: row=c.execute(query,args).fetchone()
    return row['role'] if row else ''


def create_soiree(name=None):
    """Crée une soirée (suite de parties) et renvoie son identifiant."""
    sid=str(uuid.uuid4())
    clean=(name or '').strip() or 'Soirée du ' + datetime.now().strftime('%d/%m/%Y')
    with connect() as c: c.execute('INSERT INTO soirees VALUES(?,?,?)',(sid,clean,datetime.now().isoformat(timespec='seconds')))
    return {'id':sid,'name':clean,'round':1}


def link_soiree_match(soiree_id, match_id, round_number):
    """Rattache une partie terminée à une soirée avec son numéro de manche."""
    if not soiree_id or not match_id: return False
    with connect() as c:
        row=c.execute('SELECT id FROM soirees WHERE id=?',(soiree_id,)).fetchone()
        if not row: return False
        c.execute('INSERT OR REPLACE INTO soiree_matches VALUES(?,?,?)',(soiree_id,match_id,int(round_number)))
    return True


def soiree_leaderboard(soiree_id):
    """Classement cumulé d'une soirée, trié par points puis victoires."""
    with connect() as c:
        rows=list(c.execute('''SELECT p.id, p.name, COALESCE(SUM(mp.points),0) AS points,
            COUNT(mp.match_id) AS games, COALESCE(SUM(mp.won),0) AS wins
            FROM soiree_matches sm JOIN matches m ON m.id=sm.match_id
            JOIN match_players mp ON mp.match_id=m.id JOIN players p ON p.id=mp.player_id
            WHERE sm.soiree_id=? GROUP BY p.id
            ORDER BY points DESC, wins DESC, p.name COLLATE NOCASE''',(soiree_id,)))
    return [dict(r) for r in rows]


def soiree_info(soiree_id):
    with connect() as c:
        row=c.execute('''SELECT s.*, (SELECT COUNT(*) FROM soiree_matches sm WHERE sm.soiree_id=s.id) AS matches
                         FROM soirees s WHERE s.id=?''',(soiree_id,)).fetchone()
    return dict(row) if row else None

def soirees(limit=100):
    """Soirées qui ont au moins une partie archivée, de la plus récente à la plus ancienne."""
    with connect() as c:
        rows=list(c.execute('''SELECT s.id, s.name, s.created_at,
                                      COUNT(sm.match_id) AS matches,
                                      MAX(m.date) AS last_date
                               FROM soirees s JOIN soiree_matches sm ON sm.soiree_id=s.id
                               JOIN matches m ON m.id=sm.match_id
                               GROUP BY s.id ORDER BY last_date DESC, s.created_at DESC LIMIT ?''',(int(limit),)))
    return [dict(r) for r in rows]

def soiree_match_details(soiree_id):
    """Parties archivées d'une soirée, dans l'ordre, avec détails et joueurs."""
    if not soiree_id:
        return []
    with connect() as c:
        rows=list(c.execute('''SELECT sm.round AS round, m.id AS id, m.winner AS winner,
                                      m.date AS date, m.details AS details
                               FROM soiree_matches sm JOIN matches m ON m.id=sm.match_id
                               WHERE sm.soiree_id=? ORDER BY sm.round, m.date''',(soiree_id,)))
        result=[]
        for row in rows:
            item=dict(row)
            try:
                details=json.loads(item.get('details') or '{}')
            except Exception:
                details={}
            item['details']=details if isinstance(details,dict) else {}
            item['players']=[dict(x) for x in c.execute('''SELECT mp.player_id AS id, p.name AS name,
                                                                  mp.role AS role, mp.won AS won,
                                                                  mp.points AS points
                                                           FROM match_players mp LEFT JOIN players p ON p.id=mp.player_id
                                                           WHERE mp.match_id=?''',(item['id'],))]
            result.append(item)
        return result


def match_replay_data(item):
    """Prépare joueurs et composition pour rejouer une partie archivée."""
    details=item.get('details') if isinstance(item.get('details'),dict) else {}
    source=details.get('players') or []
    fallback=item.get('players') or []
    existing={p['name'].casefold():p['id'] for p in players()}
    valid_ids={p['id'] for p in players()}
    names,ids,seen=[],[],set()
    for p in list(source)+list(fallback):
        if not isinstance(p,dict): continue
        name=str(p.get('pseudo') or p.get('name') or '').strip()
        if not name or name.casefold() in seen: continue
        seen.add(name.casefold())
        pid=p.get('id')
        if pid not in valid_ids:
            pid=existing.get(name.casefold()) or add_player(name)
            existing[name.casefold()]=pid; valid_ids.add(pid)
        names.append(name); ids.append(pid)
    composition=details.get('role_counts')
    if isinstance(composition,dict) and composition:
        composition={str(k):int(v) for k,v in composition.items()}
    else:
        counts={}
        for p in source or fallback:
            if not isinstance(p,dict): continue
            role=p.get('initial_role') or p.get('role')
            if role: counts[role]=counts.get(role,0)+1
        if counts.get('Voleur'):
            # Ancienne archive : les deux cartes centrales n'étaient pas gardées.
            wolves=('Loup-Garou','Grand Méchant Loup','Infect Père des Loups','Loup-Garou Blanc')
            counts['Villageois']=counts.get('Villageois',0)+1
            extra='Villageois' if any(r in counts for r in wolves) else 'Loup-Garou'
            counts[extra]=counts.get(extra,0)+1
        composition=counts
    return {'names':names,'ids':ids,'composition':composition,'group_id':item.get('group_id')}

def group_records(gid):
    """Records d'un groupe : score, série, rôle le plus gagnant et parties."""
    empty={'games':0,'best_score':None,'longest_streak':None,'best_role':None}
    if not gid:
        return empty
    with connect() as c:
        games=int(c.execute('SELECT COUNT(*) FROM matches WHERE group_id=?',(gid,)).fetchone()[0] or 0)
        rows=list(c.execute('''SELECT m.id AS match_id, m.date AS date,
                                      mp.player_id AS player_id, p.name AS name,
                                      mp.role AS role, mp.won AS won, mp.points AS points
                               FROM matches m JOIN match_players mp ON mp.match_id=m.id
                               JOIN players p ON p.id=mp.player_id
                               WHERE m.group_id=? ORDER BY m.date, m.id''',(gid,)))
    if games <= 0 or not rows:
        return empty
    best=min(rows, key=lambda r: (-int(r['points'] or 0), -int(r['won'] or 0),
                                  str(r['name']).casefold(), r['date'] or ''))
    best_score={'player':best['name'],'points':int(best['points'] or 0),'date':best['date']}
    by_match={}
    for row in rows:
        by_match.setdefault(row['match_id'], []).append(row)
    streak_now={}; streak_best={}; names={}
    for mid in sorted(by_match, key=lambda k: (by_match[k][0]['date'] or '', k)):
        for row in by_match[mid]:
            pid=row['player_id']; names[pid]=row['name']
            if int(row['won'] or 0):
                streak_now[pid]=streak_now.get(pid,0)+1
                if streak_now[pid] > streak_best.get(pid,0):
                    streak_best[pid]=streak_now[pid]
            else:
                streak_now[pid]=0
    longest_streak=None
    if streak_best:
        pid=min(streak_best, key=lambda x: (-streak_best[x], str(names[x]).casefold()))
        if streak_best[pid] > 0:
            longest_streak={'player':names[pid],'streak':streak_best[pid]}
    roles={}
    for row in rows:
        role=row['role'] or 'Inconnu'
        entry=roles.setdefault(role, {'role':role,'games':0,'wins':0})
        entry['games']+=1
        entry['wins']+=int(row['won'] or 0)
    winner_roles=[entry for entry in roles.values() if entry['wins'] > 0]
    best_role=None
    if winner_roles:
        best_role=min(winner_roles, key=lambda e: (-e['wins'], -(e['wins']/float(e['games'])),
                                                   -e['games'], e['role'].casefold()))
    return {'games':games,'best_score':best_score,'longest_streak':longest_streak,
            'best_role':best_role}

def export_matches_csv(group_id=None, since=None):
    """Export CSV des parties : une ligne par joueur et par partie.

    Colonnes : date, groupe, gagnant, joueur, role, camp, resultat, points.
    « group_id » et « since » limitent l'export comme pour les statistiques.
    """
    import csv, io
    query='''SELECT m.id AS match_id, m.date, m.winner, m.details,
                     g.name AS group_name, mp.player_id,
                     p.name AS player_name, mp.role, mp.won, mp.points
             FROM matches m JOIN match_players mp ON mp.match_id=m.id
             JOIN players p ON p.id=mp.player_id
             LEFT JOIN groups g ON g.id=m.group_id'''
    clauses=[]; args=[]
    if group_id: clauses.append('m.group_id=?'); args.append(group_id)
    if since: clauses.append('m.date>=?'); args.append(since)
    if clauses: query+=' WHERE '+' AND '.join(clauses)
    query+=' ORDER BY m.date, m.rowid, p.name COLLATE NOCASE'
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    out=io.StringIO()
    writer=csv.writer(out, lineterminator='\n')
    writer.writerow(['date','groupe','gagnant','joueur','role','camp','resultat','points'])
    lovers_cache={}
    for r in rows:
        mid=r['match_id']
        if mid not in lovers_cache:
            try: details=json.loads(r['details']) if r['details'] else {}
            except Exception: details={}
            lovers_cache[mid]={str(x) for x in ((details.get('lovers') if isinstance(details,dict) else None) or [])}
        won=bool(r['won'])
        role=r['role'] or 'Inconnu'
        writer.writerow([r['date'] or '', r['group_name'] or '', r['winner'] or '',
                         r['player_name'] or '', role,
                         _camp(role, str(r['player_id']) in lovers_cache[mid]),
                         'Victoire' if won else 'D\u00e9faite', int(r['points'] or 0)])
    return out.getvalue()

def export_stats_csv(group_id=None, since=None):
    """Export CSV des statistiques des joueurs.

    Une ligne par joueur : parties, victoires, défaites, taux de victoire,
    points, points moyens, meilleure série et rôle préféré. « group_id »
    limite aux membres du groupe et « since » à la période.
    """
    import csv, io
    with connect() as c:
        if group_id:
            people=list(c.execute('''SELECT p.id, p.name FROM players p
                                     JOIN memberships mb ON mb.player_id=p.id
                                     WHERE mb.group_id=?
                                     ORDER BY p.name COLLATE NOCASE, p.id''',(group_id,)))
        else:
            people=list(c.execute('SELECT id, name FROM players ORDER BY name COLLATE NOCASE, id'))
        query='''SELECT mp.player_id, mp.role, mp.won, mp.points
                 FROM matches m JOIN match_players mp ON mp.match_id=m.id'''
        clauses=[]; args=[]
        if group_id: clauses.append('m.group_id=?'); args.append(group_id)
        if since: clauses.append('m.date>=?'); args.append(since)
        if clauses: query+=' WHERE '+' AND '.join(clauses)
        query+=' ORDER BY m.date, m.rowid'
        rows=list(c.execute(query,tuple(args)))
    totals={}; streaks_now={}; streaks_best={}
    for r in rows:
        pid=r['player_id']
        entry=totals.setdefault(pid, {'games':0, 'wins':0, 'points':0, 'roles':{}})
        entry['games']+=1
        won=int(bool(r['won']))
        entry['wins']+=won
        entry['points']+=int(r['points'] or 0)
        role=r['role'] or 'Inconnu'
        entry['roles'][role]=entry['roles'].get(role,0)+1
        if won:
            streaks_now[pid]=streaks_now.get(pid,0)+1
            streaks_best[pid]=max(streaks_best.get(pid,0), streaks_now[pid])
        else:
            streaks_now[pid]=0
    out=io.StringIO()
    writer=csv.writer(out, lineterminator='\n')
    writer.writerow(['joueur','parties','victoires','defaites','taux_victoire','points',
                     'points_moyens','meilleure_serie','role_prefere'])
    for person in people:
        entry=totals.get(person['id'], {'games':0, 'wins':0, 'points':0, 'roles':{}})
        games=entry['games']; wins=entry['wins']; points=entry['points']
        favorite=''
        if entry['roles']:
            favorite=sorted(entry['roles'].items(), key=lambda item: (-item[1], item[0]))[0][0]
        writer.writerow([person['name'], games, wins, games-wins,
                         round(100*wins/games,1) if games else 0.0, points,
                         round(points/float(games),1) if games else 0.0,
                         streaks_best.get(person['id'],0), favorite])
    return out.getvalue()

def stats_records(group_id=None, since=None):
    """Records des joueurs pour l'écran Statistiques.

    Les records portent sur les parties du groupe ou de tous les joueurs et
    sur la période « since ». Chaque record vaut None si aucune partie ne
    permet de le calculer. Le meilleur taux de victoire et le meilleur camp
    demandent au moins MIN_RELIABLE_GAMES parties.
    """
    empty={'games':0,'best_score':None,'longest_streak':None,'best_total':None,
           'most_wins':None,'most_games':None,'best_rate':None,'best_role':None,
           'best_camp':None}
    query='''SELECT m.id AS match_id, m.date AS date, m.winner AS winner,
                     mp.player_id AS player_id, p.name AS name, mp.role AS role,
                     mp.won AS won, mp.points AS points
             FROM matches m JOIN match_players mp ON mp.match_id=m.id
             JOIN players p ON p.id=mp.player_id'''
    clauses=[]; args=[]
    if group_id:
        clauses.append('m.group_id=?'); args.append(group_id)
    if since:
        clauses.append('m.date>=?'); args.append(since)
    if clauses:
        query+=' WHERE '+' AND '.join(clauses)
    query+=' ORDER BY m.date, m.rowid'
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    if not rows:
        return empty
    names={}; stats={}; by_match={}
    for r in rows:
        pid=r['player_id']; names[pid]=r['name']
        entry=stats.setdefault(pid, {'player_id':pid, 'player':r['name'],
                                     'games':0, 'wins':0, 'points':0})
        entry['games']+=1
        entry['wins']+=int(bool(r['won']))
        entry['points']+=int(r['points'] or 0)
        by_match.setdefault(r['match_id'], []).append(r)
    streak_now={}; streak_best={}
    for match_rows in by_match.values():
        for row in match_rows:
            pid=row['player_id']
            if int(bool(row['won'])):
                streak_now[pid]=streak_now.get(pid,0)+1
                streak_best[pid]=max(streak_best.get(pid,0), streak_now[pid])
            else:
                streak_now[pid]=0
    best=min(rows, key=lambda r: (-int(r['points'] or 0), -int(bool(r['won'])),
                                  str(r['name']).casefold(), r['date'] or ''))
    best_score={'player_id':best['player_id'], 'player':best['name'],
                'points':int(best['points'] or 0), 'role':best['role'] or 'Inconnu',
                'date':best['date'], 'winner':best['winner']}
    players=list(stats.values())
    best_total=min(players, key=lambda e: (-e['points'], -e['wins'],
                                           e['player'].casefold(), e['player_id']))
    most_wins=min(players, key=lambda e: (-e['wins'], -e['points'],
                                          e['player'].casefold(), e['player_id']))
    most_games=min(players, key=lambda e: (-e['games'], -e['wins'],
                                           e['player'].casefold(), e['player_id']))
    longest_streak=None
    if streak_best:
        pid=min(streak_best, key=lambda x: (-streak_best[x], str(names[x]).casefold(), x))
        if streak_best[pid] > 0:
            longest_streak={'player_id':pid, 'player':names[pid], 'streak':streak_best[pid]}
    reliable=[e for e in players if e['games'] >= MIN_RELIABLE_GAMES]
    best_rate=None
    if reliable:
        chosen=min(reliable, key=lambda e: (-e['wins']/float(e['games']), -e['wins'],
                                            -e['games'], e['player'].casefold(),
                                            e['player_id']))
        best_rate={'player_id':chosen['player_id'], 'player':chosen['player'],
                   'games':chosen['games'], 'wins':chosen['wins'],
                   'rate':round(100.0*chosen['wins']/chosen['games'], 1)}
    roles={}
    for r in rows:
        role=r['role'] or 'Inconnu'
        bucket=roles.setdefault(role, {'role':role, 'games':0, 'wins':0})
        bucket['games']+=1
        bucket['wins']+=int(bool(r['won']))
    winner_roles=[entry for entry in roles.values() if entry['wins'] > 0]
    best_role=None
    if winner_roles:
        best_role=min(winner_roles, key=lambda e: (-e['wins'], -(e['wins']/float(e['games'])),
                                                   -e['games'], e['role'].casefold()))
    camps,_=_role_camp_totals(group_id, since)
    camp_order=['Village','Loups-Garous','Solitaire','Couple']
    camp_entries=[{'label':label, 'games':entry['games'], 'wins':entry['wins'],
                   'rate':round(100.0*entry['wins']/entry['games'], 1)}
                  for label, entry in camps.items()
                  if entry['wins'] > 0 and entry['games'] >= MIN_RELIABLE_GAMES]
    best_camp=None
    if camp_entries:
        best_camp=min(camp_entries, key=lambda e: (-e['wins']/float(e['games']), -e['wins'],
                                                   -e['games'],
                                                   camp_order.index(e['label'])
                                                   if e['label'] in camp_order else len(camp_order)))
    return {'games':len(by_match), 'best_score':best_score, 'longest_streak':longest_streak,
            'best_total':best_total, 'most_wins':most_wins, 'most_games':most_games,
            'best_rate':best_rate, 'best_role':best_role, 'best_camp':best_camp}

def group_leaderboard(gid, since=None):
    """Classement d'un groupe ; « since » limite aux parties depuis cette date ISO."""
    with connect() as c:
        if since:
            rows=c.execute('''SELECT p.id,p.name,COALESCE(SUM(mp.points),0) points,COUNT(mp.match_id) games,COALESCE(SUM(mp.won),0) wins
            FROM players p JOIN memberships mb ON mb.player_id=p.id
            LEFT JOIN match_players mp ON mp.player_id=p.id AND mp.match_id IN
                 (SELECT id FROM matches WHERE group_id=? AND date>=?)
            WHERE mb.group_id=? GROUP BY p.id ORDER BY points DESC,wins DESC''',(gid,since,gid))
        else:
            rows=c.execute('''SELECT p.id,p.name,COALESCE(SUM(mp.points),0) points,COUNT(mp.match_id) games,COALESCE(SUM(mp.won),0) wins
            FROM players p JOIN memberships mb ON mb.player_id=p.id LEFT JOIN matches m ON m.group_id=? LEFT JOIN match_players mp ON mp.match_id=m.id AND mp.player_id=p.id WHERE mb.group_id=? GROUP BY p.id ORDER BY points DESC,wins DESC''',(gid,gid))
        return [dict(r) for r in rows]

def global_leaderboard(since=None):
    """Classement de tous les joueurs ; « since » limite aux parties depuis cette date ISO."""
    with connect() as c:
        if since:
            rows=c.execute('''SELECT p.id,p.name,COALESCE(SUM(mp.points),0) points,COUNT(mp.match_id) games,COALESCE(SUM(mp.won),0) wins
            FROM players p LEFT JOIN match_players mp ON mp.player_id=p.id AND mp.match_id IN
                 (SELECT id FROM matches WHERE date>=?)
            GROUP BY p.id ORDER BY points DESC,wins DESC''',(since,))
        else:
            rows=c.execute('''SELECT p.id,p.name,COALESCE(SUM(mp.points),0) points,COUNT(mp.match_id) games,COALESCE(SUM(mp.won),0) wins
            FROM players p LEFT JOIN match_players mp ON mp.player_id=p.id GROUP BY p.id ORDER BY points DESC,wins DESC''')
        return [dict(r) for r in rows]

MIN_RELIABLE_GAMES=3

def rate_label(wins,games,minimum=MIN_RELIABLE_GAMES):
    """Texte du taux de réussite ; « — » si moins de 3 parties (résultat trop incertain)."""
    games=int(games or 0)
    if games < int(minimum):
        return '—'
    return f"{round(100.0*int(wins or 0)/games)} %"

def period_since(days):
    """Date ISO de début pour « N derniers jours » ; None pour tout l'historique."""
    if not days:
        return None
    from datetime import timedelta
    return (datetime.now()-timedelta(days=int(days))).isoformat(timespec='seconds')

def _role_camp_totals(group_id=None,since=None):
    """Compte les parties présentes et gagnées par camp et par rôle."""
    query='''SELECT mp.player_id, mp.role, mp.won, m.id AS match_id, m.details
             FROM match_players mp JOIN matches m ON m.id=mp.match_id'''
    clauses=[]; args=[]
    if group_id:
        clauses.append('m.group_id=?'); args.append(group_id)
    if since:
        clauses.append('m.date>=?'); args.append(since)
    if clauses:
        query+=' WHERE '+' AND '.join(clauses)
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    lovers_cache={}
    camps={}
    roles={}
    camp_games={}
    role_games={}
    for r in rows:
        mid=r['match_id']
        if mid not in lovers_cache:
            try: details=json.loads(r['details']) if r['details'] else {}
            except Exception: details={}
            lovers_cache[mid]={str(x) for x in ((details.get('lovers') if isinstance(details,dict) else None) or [])}
        is_lover=str(r['player_id']) in lovers_cache[mid]
        role=r['role'] or 'Inconnu'
        camp=_camp(role, is_lover)
        won=bool(r['won'])
        for store, key in ((camp_games, camp), (role_games, role)):
            store[(mid, key)]=store.get((mid, key), False) or won
    for (mid, camp), won in camp_games.items():
        entry=camps.setdefault(camp, {'label':camp, 'games':0, 'wins':0})
        entry['games']+=1
        entry['wins']+=int(won)
    for (mid, role), won in role_games.items():
        entry=roles.setdefault(role, {'label':role, 'games':0, 'wins':0})
        entry['games']+=1
        entry['wins']+=int(won)
    return camps, roles

def statistics_by_camp_and_role(group_id=None, since=None):
    """Victoires par camp et par rôle, pour tous les joueurs ou un groupe.

    Une partie compte une seule fois par camp et par rôle, même si plusieurs
    joueurs partagent le même rôle ou le même camp. « games » est le nombre
    de parties où le camp ou le rôle était présent ; « wins » le nombre de
    ces parties gagnées. « since » limite aux parties depuis cette date ISO.
    """
    import statistics as bareme
    camps, roles=_role_camp_totals(group_id, since)
    def finish(bucket, order):
        entries=list(bucket.values())
        entries.sort(key=lambda e: (order.index(e['label']) if e['label'] in order else len(order), e['label']))
        return entries
    camp_order=['Village','Loups-Garous','Solitaire','Couple']
    role_order=list(bareme.ROLE_POINTS.keys())
    return {'camps': finish(camps, camp_order),
            'roles': finish(roles, role_order)}

def role_averages(group_id=None, since=None):
    """Taux de victoire de chaque rôle, pour comparer un joueur à la moyenne."""
    _, roles=_role_camp_totals(group_id, since)
    return {label: {'games': entry['games'], 'wins': entry['wins'],
                    'rate': round(100.0*entry['wins']/entry['games'], 1) if entry['games'] else 0.0}
            for label, entry in roles.items()}

def _match_event_ids(details):
    """Identifiants des cartes Événement enregistrées dans une partie archivée."""
    raw=details.get('events') if isinstance(details,dict) else None
    ids=[]
    for item in raw or []:
        card_id=item.get('id') if isinstance(item,dict) else item
        if card_id:
            ids.append(str(card_id))
    return ids

def statistics_by_events(group_id=None, since=None):
    """Tirages de chaque carte Événement et victoires des camps dans ces parties.

    « draws » est le nombre de sorties de la carte. « camps » donne, pour
    chaque camp présent dans les parties où la carte est sortie, le nombre
    de ces parties et le nombre de parties gagnées par ce camp. Une partie
    compte une seule fois par camp, même si la carte est sortie deux fois.
    """
    import events as event_cards
    query='''SELECT m.id AS match_id, m.details, mp.player_id, mp.role, mp.won
             FROM matches m LEFT JOIN match_players mp ON mp.match_id=m.id'''
    clauses=[]; args=[]
    if group_id:
        clauses.append('m.group_id=?'); args.append(group_id)
    if since:
        clauses.append('m.date>=?'); args.append(since)
    if clauses:
        query+=' WHERE '+' AND '.join(clauses)
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    matches={}
    for r in rows:
        item=matches.setdefault(r['match_id'], {'details':r['details'], 'players':[]})
        if r['player_id'] is not None and r['role'] is not None:
            item['players'].append(r)
    cards={}
    for mid, item in matches.items():
        try: details=json.loads(item['details']) if item['details'] else {}
        except Exception: details={}
        ids=_match_event_ids(details)
        if not ids:
            continue
        lovers={str(x) for x in ((details.get('lovers') if isinstance(details,dict) else None) or [])}
        camp_state={}
        for r in item['players']:
            camp=_camp(r['role'] or 'Inconnu', str(r['player_id']) in lovers)
            camp_state[camp]=camp_state.get(camp, False) or bool(r['won'])
        for card_id in ids:
            entry=cards.setdefault(card_id, {'id':card_id, 'draws':0, 'camp_games':{}})
            entry['draws']+=1
            for camp, won in camp_state.items():
                key=(mid, camp)
                entry['camp_games'][key]=entry['camp_games'].get(key, False) or won
    camp_order=['Village','Loups-Garous','Solitaire','Couple']
    result=[]
    for card_id, entry in cards.items():
        card=event_cards.get_event(card_id)
        camps={}
        for (mid, camp), won in entry['camp_games'].items():
            bucket=camps.setdefault(camp, {'label':camp, 'games':0, 'wins':0})
            bucket['games']+=1
            bucket['wins']+=int(won)
        result.append({'id':card_id, 'name':card['name'] if card else card_id,
                       'moon':card['moon'] if card else '',
                       'draws':entry['draws'],
                       'camps':[camps[c] for c in camp_order if c in camps]})
    result.sort(key=lambda e: (-e['draws'], e['name'].casefold(), e['id']))
    return result

def player_progress(pid, group_id=None, since=None):
    """Progression d'un joueur, partie après partie dans l'ordre des dates.

    Chaque entrée donne la date, les points de la partie, le total des points
    cumulés et le taux de victoire cumulé (victoires / parties jouées).
    """
    query='''SELECT mp.points, mp.won, m.date
             FROM match_players mp JOIN matches m ON m.id=mp.match_id
             WHERE mp.player_id=?'''
    args=[pid]
    if group_id: query+=' AND m.group_id=?'; args.append(group_id)
    if since: query+=' AND m.date>=?'; args.append(since)
    query+=' ORDER BY m.date, m.rowid'
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    result=[]; total=0; wins=0
    for index, r in enumerate(rows, 1):
        points=int(r['points'] or 0); won=int(bool(r['won']))
        total+=points; wins+=won
        result.append({'date':r['date'], 'points':points, 'total':total,
                       'won':won, 'games':index, 'wins':wins,
                       'rate_wins':wins, 'rate_games':index,
                       'win_rate':round(100.0*wins/index, 1)})
    return result

def player_history(pid, group_id=None, since=None, limit=None):
    """Historique détaillé d'un joueur, de la partie la plus récente à la plus ancienne.

    Chaque entrée donne la date, le rôle, le camp, le résultat (Victoire ou
    Défaite), les points et l'identifiant de la partie.
    """
    query='''SELECT m.id AS match_id, m.date, m.winner, mp.role, mp.won, mp.points, m.details
             FROM match_players mp JOIN matches m ON m.id=mp.match_id
             WHERE mp.player_id=?'''
    args=[pid]
    if group_id: query+=' AND m.group_id=?'; args.append(group_id)
    if since: query+=' AND m.date>=?'; args.append(since)
    query+=' ORDER BY m.date DESC, m.rowid DESC'
    if limit:
        query+=' LIMIT ?'; args.append(int(limit))
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    result=[]
    for r in rows:
        try: details=json.loads(r['details']) if r['details'] else {}
        except Exception: details={}
        lovers={str(x) for x in ((details.get('lovers') if isinstance(details,dict) else None) or [])}
        role=r['role'] or 'Inconnu'
        won=bool(r['won'])
        result.append({'match_id':r['match_id'], 'date':r['date'], 'role':role,
                       'camp':_camp(role, str(pid) in lovers), 'won':won,
                       'result':'Victoire' if won else 'Défaite',
                       'points':int(r['points'] or 0), 'winner':r['winner']})
    return result

def pair_stats(pid_a, pid_b, group_id=None, since=None):
    """Statistiques de deux joueurs dans les parties jouées ensemble.

    « games » est le nombre de parties où les deux joueurs étaient présents ;
    « wins_a » et « wins_b » leurs victoires dans ces parties ; « points_a »
    et « points_b » leurs points dans ces parties ; « points_total » la somme
    des points des deux joueurs.
    """
    query='''SELECT COUNT(*) AS games,
                     COALESCE(SUM(CASE WHEN a.won != 0 THEN 1 ELSE 0 END),0) AS wins_a,
                     COALESCE(SUM(CASE WHEN b.won != 0 THEN 1 ELSE 0 END),0) AS wins_b,
                     COALESCE(SUM(COALESCE(a.points,0)),0) AS points_a,
                     COALESCE(SUM(COALESCE(b.points,0)),0) AS points_b
             FROM match_players a
             JOIN match_players b ON b.match_id=a.match_id AND b.player_id=?
             JOIN matches m ON m.id=a.match_id
             WHERE a.player_id=?'''
    args=[pid_b, pid_a]
    if group_id: query+=' AND m.group_id=?'; args.append(group_id)
    if since: query+=' AND m.date>=?'; args.append(since)
    with connect() as c:
        r=c.execute(query,tuple(args)).fetchone()
    wins_a=int(r['wins_a'] or 0); wins_b=int(r['wins_b'] or 0)
    points_a=int(r['points_a'] or 0); points_b=int(r['points_b'] or 0)
    return {'games':int(r['games'] or 0), 'wins_a':wins_a, 'wins_b':wins_b,
            'points_a':points_a, 'points_b':points_b, 'points_total':points_a+points_b}

def player_partners(pid, group_id=None, since=None):
    """Statistiques d'un joueur avec chaque joueur rencontré dans une partie.

    Une ligne par partenaire, triée par nombre de parties communes puis par
    total de points. « wins_me » et « wins_partner » sont les victoires dans
    les parties jouées ensemble ; « points_me », « points_partner » et
    « points_total » sont les points de ces parties.
    """
    query='''SELECT other.player_id AS partner_id, p.name AS partner_name,
                     COUNT(*) AS games,
                     COALESCE(SUM(CASE WHEN mine.won != 0 THEN 1 ELSE 0 END),0) AS wins_me,
                     COALESCE(SUM(CASE WHEN other.won != 0 THEN 1 ELSE 0 END),0) AS wins_partner,
                     COALESCE(SUM(COALESCE(mine.points,0)),0) AS points_me,
                     COALESCE(SUM(COALESCE(other.points,0)),0) AS points_partner
             FROM match_players mine
             JOIN match_players other ON other.match_id=mine.match_id AND other.player_id!=mine.player_id
             JOIN matches m ON m.id=mine.match_id
             JOIN players p ON p.id=other.player_id
             WHERE mine.player_id=?'''
    args=[pid]
    if group_id: query+=' AND m.group_id=?'; args.append(group_id)
    if since: query+=' AND m.date>=?'; args.append(since)
    query+=''' GROUP BY other.player_id, p.name
                ORDER BY games DESC, (points_me + points_partner) DESC,
                         p.name COLLATE NOCASE, other.player_id'''
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    result=[]
    for r in rows:
        points_me=int(r['points_me'] or 0); points_partner=int(r['points_partner'] or 0)
        result.append({'partner_id':r['partner_id'], 'partner_name':r['partner_name'],
                       'games':int(r['games'] or 0),
                       'wins_me':int(r['wins_me'] or 0),
                       'wins_partner':int(r['wins_partner'] or 0),
                       'points_me':points_me, 'points_partner':points_partner,
                       'points_total':points_me+points_partner})
    return result

def group_progress(group_id=None, since=None):
    """Progression d'un groupe (ou de tous les joueurs) partie après partie.

    Chaque entrée donne la date, le total des points de la partie pour les
    joueurs, le total cumulé et le taux de victoire cumulé des joueurs
    (victoires des joueurs / participations des joueurs).
    """
    query='''SELECT m.id AS match_id, m.date,
                     COALESCE(SUM(mp.points),0) AS points,
                     COALESCE(SUM(mp.won),0) AS wins,
                     COUNT(mp.player_id) AS players
             FROM matches m JOIN match_players mp ON mp.match_id=m.id'''
    clauses=[]; args=[]
    if group_id:
        clauses.append('m.group_id=?'); args.append(group_id)
    if since:
        clauses.append('m.date>=?'); args.append(since)
    if clauses: query+=' WHERE '+' AND '.join(clauses)
    query+=' GROUP BY m.id ORDER BY m.date, m.rowid'
    with connect() as c:
        rows=list(c.execute(query,tuple(args)))
    result=[]; total=0; wins=0; played=0
    for index, r in enumerate(rows, 1):
        points=int(r['points'] or 0); match_wins=int(r['wins'] or 0)
        match_players=int(r['players'] or 0)
        total+=points; wins+=match_wins; played+=match_players
        result.append({'date':r['date'], 'match_id':r['match_id'],
                       'points':points, 'total':total, 'won':match_wins,
                       'games':index, 'players':match_players,
                       'wins':wins, 'participations':played,
                       'rate_wins':wins, 'rate_games':played,
                       'win_rate':round(100.0*wins/played, 1) if played else 0.0})
    return result

def restore_backup(source):
    global _POINTS_UPDATED
    import sqlite3, os
    test=sqlite3.connect(source)
    try:
        ok=test.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='players'").fetchone()
        if not ok: raise ValueError('Sauvegarde invalide.')
    finally: test.close()
    os.makedirs(os.path.dirname(DB_PATH),exist_ok=True)
    target=sqlite3.connect(DB_PATH); src=sqlite3.connect(source)
    try: src.backup(target)
    finally: src.close(); target.close()
    # Une ancienne sauvegarde n'a pas les nouvelles tables : on les ajoute,
    # puis on recalcule les points avec le barème actuel.
    _ensure_schema()
    _POINTS_UPDATED = False
    _recalculate_points()

def restore_backup_bytes(data):
    """Restaure une sauvegarde reçue sous forme de bytes (Android)."""
    import os, tempfile
    if not data: raise ValueError('Sauvegarde vide.')
    directory=os.path.dirname(DB_PATH)
    os.makedirs(directory,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=directory,suffix='.sqlite3',prefix='restore_')
    try:
        with os.fdopen(fd,'wb') as f: f.write(data)
        restore_backup(tmp)
    finally:
        try: os.remove(tmp)
        except OSError: pass

def couple_stats(pid):
    with connect() as c:
        rows=list(c.execute('SELECT m.date,m.winner,m.details FROM matches m JOIN match_players mp ON mp.match_id=m.id WHERE mp.player_id=?',(pid,)))
    games=wins=0
    for r in rows:
        try: lovers=json.loads(r['details']).get('lovers') or []
        except Exception: lovers=[]
        if pid in lovers or any(str(pid)==str(x) for x in lovers):
            games+=1
            if r['winner']=='Amoureux': wins+=1
    return {'games':games,'wins':wins,'losses':games-wins}

def save_group_members(name, player_ids):
    name=name.strip()
    if not name: raise ValueError('Nom du groupe obligatoire.')
    with connect() as c:
        row=c.execute('SELECT id FROM groups WHERE name=? COLLATE NOCASE',(name,)).fetchone()
        if row: gid=row['id']
        else:
            gid=str(uuid.uuid4()); c.execute('INSERT INTO groups VALUES(?,?,?)',(gid,name,datetime.now().isoformat(timespec='seconds')))
        c.execute('DELETE FROM memberships WHERE group_id=?',(gid,))
        c.executemany('INSERT OR IGNORE INTO memberships VALUES(?,?)',[(gid,p) for p in player_ids])
    return gid


def delete_match(match_id):
    """Supprime une partie précise, donc ses lignes de points associées."""
    with connect() as c:
        c.execute('DELETE FROM matches WHERE id=?',(match_id,))


def delete_player(pid):
    """Supprime une fiche joueur et ses statistiques personnelles, sans effacer les parties archivées."""
    with connect() as c:
        c.execute('DELETE FROM match_players WHERE player_id=?',(pid,))
        c.execute('DELETE FROM memberships WHERE player_id=?',(pid,))
        c.execute('DELETE FROM players WHERE id=?',(pid,))
