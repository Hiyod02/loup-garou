"""Outils Android et bureau : partage, sauvegarde, vibration, écran allumé.

Toutes les fonctions sont protégées : sur PC ou si un service Android manque,
elles renvoient une valeur de repli sans faire planter l'application.
"""
import os

BACKUP_MIME = "application/octet-stream"
PICK_BACKUP_REQUEST = 4217


def _platform():
    try:
        from kivy.utils import platform
        return platform
    except Exception:
        return ""


def is_android():
    return _platform() == "android"


def _activity():
    """Activité Android courante, vue comme android.app.Activity."""
    from jnius import autoclass, cast
    return cast("android.app.Activity",
                autoclass("org.kivy.android.PythonActivity").mActivity)


def set_keep_screen_on(enabled):
    """Empêche l'écran de s'éteindre pendant que l'application est ouverte."""
    if not is_android():
        return False
    try:
        from jnius import autoclass
        flag = autoclass("android.view.WindowManager$LayoutParams").FLAG_KEEP_SCREEN_ON
        window = _activity().getWindow()
        if enabled:
            window.addFlags(flag)
        else:
            window.clearFlags(flag)
        return True
    except Exception:
        return False


def vibrate(duration_ms=35):
    """Petite vibration sur Android (sans effet sur les autres plateformes)."""
    if not is_android():
        return False
    try:
        from jnius import autoclass
        Context = autoclass("android.content.Context")
        vibrator = _activity().getSystemService(Context.VIBRATOR_SERVICE)
        if vibrator is None:
            return False
        BuildVersion = autoclass("android.os.Build$VERSION")
        if BuildVersion.SDK_INT >= 26:
            VibrationEffect = autoclass("android.view.VibrationEffect")
            vibrator.vibrate(VibrationEffect.createOneShot(
                int(duration_ms), VibrationEffect.DEFAULT_AMPLITUDE))
        else:
            vibrator.vibrate(int(duration_ms))
        return True
    except Exception:
        return False


def share_text(title, text):
    """Ouvre le partage Android, ou copie le texte dans le presse-papiers."""
    if is_android():
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            intent = Intent(Intent.ACTION_SEND)
            intent.setType("text/plain")
            intent.putExtra(Intent.EXTRA_SUBJECT, title)
            intent.putExtra(Intent.EXTRA_TEXT, text)
            chooser = Intent.createChooser(intent, title)
            _activity().startActivity(chooser)
            return "android"
        except Exception:
            pass
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(text)
        return "clipboard"
    except Exception:
        return "none"


def _share_stream(activity, uri, title, mime=None, subject="Sauvegarde Loup-Garou"):
    """Partage un fichier déjà copié dans Téléchargements (URI de contenu)."""
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        intent = Intent(Intent.ACTION_SEND)
        intent.setType(mime or BACKUP_MIME)
        intent.putExtra(Intent.EXTRA_STREAM, uri)
        intent.putExtra(Intent.EXTRA_SUBJECT, subject)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        try:
            ClipData = autoclass("android.content.ClipData")
            intent.setClipData(ClipData.newRawUri(subject, uri))
        except Exception:
            pass
        activity.startActivity(Intent.createChooser(intent, title))
        return True
    except Exception:
        return False


def export_backup(filename, source_path, mime=None, title=None):
    """Copie la sauvegarde dans Téléchargements et ouvre le partage Android.

    Renvoie un dictionnaire : ok, where (android_downloads, android_external
    ou desktop), display ou path, shared, et error si besoin. « mime » et
    « title » servent aux exports CSV ou à un autre type de fichier.
    """
    mime = mime or BACKUP_MIME
    title = title or "Partager la sauvegarde"
    if not os.path.isfile(source_path):
        return {"ok": False, "error": "Fichier de sauvegarde introuvable."}
    try:
        with open(source_path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    result = {"ok": False, "filename": filename, "source": source_path}

    if is_android():
        error = ""
        try:
            from jnius import autoclass
            activity = _activity()
            BuildVersion = autoclass("android.os.Build$VERSION")
            if BuildVersion.SDK_INT < 29:
                raise RuntimeError("Android 10 ou plus récent requis.")
            resolver = activity.getContentResolver()
            ContentValues = autoclass("android.content.ContentValues")
            MediaColumns = autoclass("android.provider.MediaStore$MediaColumns")
            Downloads = autoclass("android.provider.MediaStore$Downloads")
            values = ContentValues()
            values.put(MediaColumns.DISPLAY_NAME, filename)
            values.put(MediaColumns.MIME_TYPE, mime)
            values.put(MediaColumns.RELATIVE_PATH, "Download/Loup-Garou")
            uri = resolver.insert(Downloads.EXTERNAL_CONTENT_URI, values)
            if uri is None:
                raise RuntimeError("Dossier Téléchargements indisponible.")
            stream = resolver.openOutputStream(uri)
            if stream is None:
                raise RuntimeError("Écriture impossible.")
            try:
                stream.write(bytearray(data), 0, len(data))
                stream.flush()
            except Exception:
                try:
                    resolver.delete(uri, None, None)
                except Exception:
                    pass
                raise
            finally:
                try:
                    stream.close()
                except Exception:
                    pass
            subject = "Sauvegarde Loup-Garou" if mime == BACKUP_MIME else title
            shared = _share_stream(activity, uri, title, mime, subject)
            result.update({"ok": True, "where": "android_downloads",
                           "uri": uri.toString(), "shared": shared,
                           "display": "Téléchargements/Loup-Garou/" + filename})
            return result
        except Exception as exc:
            error = str(exc)
        # Repli : dossier externe de l'application (Android 7 à 9 ou échec
        # de MediaStore), lisible par le gestionnaire de fichiers.
        try:
            ext = _activity().getExternalFilesDir(None)
            if ext is None:
                raise RuntimeError("Stockage externe indisponible.")
            directory = os.path.join(ext.getAbsolutePath(), "sauvegardes")
            os.makedirs(directory, exist_ok=True)
            dest = os.path.join(directory, filename)
            with open(dest, "wb") as handle:
                handle.write(data)
            result.update({"ok": True, "where": "android_external", "path": dest})
            return result
        except Exception as fallback_exc:
            error = (error + " " + str(fallback_exc)).strip()
        result["error"] = error or "Export impossible."
        return result

    # Bureau : copie dans ~/Downloads (ou le dossier personnel).
    try:
        base = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(base):
            base = os.path.expanduser("~")
        dest = os.path.join(base, filename)
        with open(dest, "wb") as handle:
            handle.write(data)
        result.update({"ok": True, "where": "desktop", "path": dest})
    except Exception as exc:
        result["error"] = str(exc)
    return result


def _read_uri_bytes(uri):
    """Lit le contenu d'une URI Android (sauvegarde choisie par l'utilisateur)."""
    stream = _activity().getContentResolver().openInputStream(uri)
    if stream is None:
        raise RuntimeError("Fichier illisible.")
    try:
        chunks = bytearray()
        buffer = bytearray(32768)
        while True:
            count = stream.read(buffer, 0, len(buffer))
            if count <= 0:
                break
            chunks.extend(buffer[:count])
        return bytes(chunks)
    finally:
        try:
            stream.close()
        except Exception:
            pass


def pick_backup_file(callback):
    """Ouvre le sélecteur de fichiers Android pour choisir une sauvegarde.

    Appelle callback(data, error) sur le fil principal de Kivy :
    data vaut bytes si un fichier est choisi, None si l'utilisateur annule.
    Renvoie False si le sélecteur n'a pas pu être ouvert.
    """
    if not is_android():
        return False
    try:
        from android import activity
        from jnius import autoclass
        from kivy.clock import Clock
        Intent = autoclass("android.content.Intent")
        Activity = autoclass("android.app.Activity")
        intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
        intent.addCategory(Intent.CATEGORY_OPENABLE)
        intent.setType("*/*")
        state = {"finished": False}

        def deliver(data, error=None):
            Clock.schedule_once(lambda *_: callback(data, error), 0)

        def on_result(request_code, result_code, data):
            if request_code != PICK_BACKUP_REQUEST or state["finished"]:
                return
            state["finished"] = True
            try:
                activity.unbind(on_activity_result=on_result)
            except Exception:
                pass
            if result_code != Activity.RESULT_OK or data is None:
                deliver(None)
                return
            try:
                uri = data.getData()
                if uri is None:
                    raise RuntimeError("Aucun fichier sélectionné.")
                payload = _read_uri_bytes(uri)
            except Exception as exc:
                deliver(None, str(exc) or "Lecture impossible.")
                return
            deliver(payload)

        activity.bind(on_activity_result=on_result)
        try:
            _activity().startActivityForResult(intent, PICK_BACKUP_REQUEST)
        except Exception:
            try:
                activity.unbind(on_activity_result=on_result)
            except Exception:
                pass
            raise
        return True
    except Exception:
        return False
