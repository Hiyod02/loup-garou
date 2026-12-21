"""Clavier virtuel Android natif pour les champs de saisie Kivy.

Sur Android, Kivy passe par SDL2 pour ouvrir le clavier. Sur certains
téléphones, le clavier ne s'ouvre pas ou le texte arrive mal. Ce module ajoute
un petit champ Android caché (EditText) qui reçoit le clavier du système et
recopie le texte dans le champ Kivy. La fenêtre Kivy est réduite au-dessus du
clavier et le champ actif est gardé visible. Si ce mécanisme échoue, Kivy
garde son clavier SDL habituel.
"""
import weakref

_bridge = None
_patched = False
_fallback_logged = False


def _log(level, message):
    """Écrit un message clair dans le journal Kivy (visible avec adb logcat)."""
    try:
        from kivy.logger import Logger
        getattr(Logger, level)("AndroidKeyboard: %s", message)
    except Exception:
        pass


def _log_fallback(reason=None):
    """Signale une seule fois le retour au clavier Kivy."""
    global _fallback_logged
    if _fallback_logged:
        return
    _fallback_logged = True
    if reason is None:
        if _bridge is None:
            reason = "initialisation impossible"
        elif _bridge.error:
            reason = _bridge.error
        elif not _bridge.ready:
            reason = "champ natif Android non prêt"
        else:
            reason = "clavier natif inactif"
    _log("warning", "clavier natif indisponible (%s) : retour au clavier Kivy"
         % reason)


def is_active():
    """Vrai si le clavier natif est prêt et remplace le clavier SDL."""
    return _patched and _bridge is not None and _bridge.ready


def setup():
    """Prépare le clavier natif Android. À appeler une fois au démarrage."""
    global _bridge, _fallback_logged
    if _patched:
        return is_active()
    try:
        from kivy.utils import platform
        if platform != "android":
            return False
        _fallback_logged = False
        _patch_window_sdl()
    except Exception as exc:
        _bridge = None
        _log("warning", "échec de la préparation du clavier natif (%s) : "
             "le clavier Kivy reste utilisé" % exc)
        return False
    try:
        _bridge = _AndroidKeyboard()
        _bridge.create()
        return True
    except Exception as exc:
        _bridge = None
        _log_fallback("création du pont impossible (%s)" % exc)
        return False


def show(widget):
    """Ouvre le clavier natif pour un champ Kivy. Renvoie True si lancé."""
    if not is_active():
        _log_fallback()
        return False
    try:
        ok = _bridge.show(widget)
    except Exception as exc:
        reason = "erreur à l'ouverture du clavier natif (%s)" % exc
        _bridge.ready = False
        _bridge.error = reason
        _log_fallback(reason)
        return False
    if not ok:
        _log_fallback()
    return bool(ok)


def hide(widget=None):
    """Ferme le clavier natif si ce champ le possède encore."""
    if not is_active():
        return
    try:
        _bridge.hide(widget)
    except Exception as exc:
        _log("warning", "échec de la fermeture du clavier natif (%s)" % exc)


def _patch_window_sdl():
    """Empêche SDL d'ouvrir son propre clavier quand le clavier natif est prêt."""
    global _patched
    if _patched:
        return
    from kivy.core.window import WindowBase
    from kivy.core.window.window_sdl2 import WindowSDL

    original_request = WindowSDL.request_keyboard
    original_release = WindowSDL.release_keyboard

    def request_keyboard(self, callback, target, input_type="text",
                         keyboard_suggestions=True):
        if is_active():
            # Kivy garde son objet clavier (focus, touches physiques), mais
            # SDL n'ouvre pas le clavier virtuel.
            self._clavier_natif_actif = False
            keyboard = WindowBase.request_keyboard(
                self, callback, target, input_type, keyboard_suggestions)
            self._clavier_natif_actif = True
            self._sdl_keyboard = keyboard
            return keyboard
        _log_fallback()
        self._clavier_natif_actif = False
        return original_request(self, callback, target, input_type,
                                keyboard_suggestions)

    def release_keyboard(self, *largs):
        if getattr(self, "_clavier_natif_actif", False):
            self._clavier_natif_actif = False
            WindowBase.release_keyboard(self, *largs)
            self._sdl_keyboard = None
            return True
        return original_release(self, *largs)

    WindowSDL.request_keyboard = request_keyboard
    WindowSDL.release_keyboard = release_keyboard
    _patched = True


class _AndroidKeyboard:
    """Champ EditText invisible et synchronisation avec le champ Kivy."""

    def __init__(self):
        self.ready = False
        self.error = ""
        self.edit = None
        self.owner = None
        self.ignore = False
        self._watcher = None
        self._listener = None
        self._root = None
        self._imm_service = None
        self._ime_bottom = 0
        self._logged = set()

    # ------------------------------------------------------------------
    # Mise en place (fil principal Kivy puis fil interface Android)
    # ------------------------------------------------------------------
    def create(self):
        from android.runnable import run_on_ui_thread
        from kivy.clock import Clock
        self._clock = Clock
        # run_on_ui_thread met en cache un Runnable par fonction : chaque
        # méthode a donc son propre lanceur, sans mélange d'arguments.
        self._show_ui = run_on_ui_thread(self._show_on_ui)
        self._retry_ui = run_on_ui_thread(self._retry_on_ui)
        self._hide_ui = run_on_ui_thread(self._hide_on_ui)
        run_on_ui_thread(self._build_view)()

    def _build_view(self):
        try:
            from jnius import autoclass
            import platform_tools
            activity = platform_tools._activity()
            EditText = autoclass("android.widget.EditText")
            InputType = autoclass("android.text.InputType")
            EditorInfo = autoclass("android.view.inputmethod.EditorInfo")
            LayoutParams = autoclass("android.view.ViewGroup$LayoutParams")

            edit = EditText(activity)
            edit.setSingleLine(True)
            edit.setInputType(InputType.TYPE_CLASS_TEXT)
            edit.setImeOptions(EditorInfo.IME_ACTION_DONE)
            edit.setAlpha(0.0)
            edit.setFocusable(True)
            edit.setFocusableInTouchMode(True)
            activity.addContentView(edit, LayoutParams(1, 1))

            self.edit = edit
            self._watcher = _make_watcher(self)
            edit.addTextChangedListener(self._watcher)
            self._configure_window(activity)
            self.ready = True
            _log("info", "clavier natif Android prêt")
        except Exception as exc:
            self.ready = False
            self.error = "%s: %s" % (type(exc).__name__, exc)
            _log_fallback("création du champ natif impossible (%s)" % self.error)

    def _configure_window(self, activity):
        """Laisse la place au clavier pour que le champ actif reste visible."""
        try:
            from jnius import autoclass
            params = autoclass("android.view.WindowManager$LayoutParams")
            activity.getWindow().setSoftInputMode(
                params.SOFT_INPUT_ADJUST_RESIZE)
            version = autoclass("android.os.Build$VERSION")
            if version.SDK_INT < 35:
                # Avant Android 15, adjustResize réduit déjà la fenêtre.
                return
            layout = autoclass("org.kivy.android.PythonActivity").getLayout()
            if layout is None:
                self._warn_once("layout", "vue racine Android introuvable : "
                                "champ non remonté au-dessus du clavier")
                return
            self._root = layout
            self._listener = _make_insets_listener(self)
            layout.setOnApplyWindowInsetsListener(self._listener)
            layout.requestApplyInsets()
        except Exception as exc:
            self._warn_once("window", "réglage de la fenêtre clavier impossible", exc)

    # ------------------------------------------------------------------
    # API appelée par les champs Kivy (fil principal)
    # ------------------------------------------------------------------
    def show(self, widget):
        if not self.ready or self.edit is None:
            return False
        self.owner = weakref.ref(widget)
        owner_ref = self.owner
        self._show_ui(owner_ref, widget.text or "")
        self._clock.schedule_once(lambda dt: self._retry(owner_ref), 0.3)
        self._schedule_reveal(owner_ref, (0.2, 0.6))
        return True

    def hide(self, widget=None):
        if not self.ready or self.edit is None:
            return
        owner = self.owner() if self.owner is not None else None
        if widget is not None and owner is not None and owner is not widget:
            # Un autre champ vient déjà de prendre le clavier.
            return
        self.owner = None
        # Ferme après un court délai : un changement de champ immédiat
        # annule la fermeture au profit du nouveau champ.
        self._clock.schedule_once(lambda dt: self._hide_if_idle(), 0.05)

    def _hide_if_idle(self):
        if self.owner is not None or not self.ready or self.edit is None:
            return
        try:
            self._hide_ui()
        except Exception as exc:
            self._warn_once("hide", "fermeture du clavier Android impossible", exc)

    # ------------------------------------------------------------------
    # Garder le champ actif visible au-dessus du clavier
    # ------------------------------------------------------------------
    def _on_window_insets(self, insets):
        """Reçoit la hauteur du clavier sur Android 15 et plus."""
        try:
            from jnius import autoclass
            types = autoclass("android.view.WindowInsets$Type")
            bottom = insets.getInsets(types.ime()).bottom
        except Exception as exc:
            self._warn_once("ime", "lecture de la hauteur du clavier impossible", exc)
            return
        if bottom == self._ime_bottom:
            return
        self._ime_bottom = bottom
        if self._root is None:
            return
        try:
            # Réduit la surface SDL : la fenêtre Kivy se replace au-dessus du
            # clavier, puis les dialogues et les listes se réajustent.
            self._root.setPadding(0, 0, 0, bottom)
        except Exception as exc:
            self._warn_once("padding", "réduction de la fenêtre impossible", exc)
        self._schedule_reveal(None, (0.15, 0.45))

    def _schedule_reveal(self, owner_ref=None, delays=(0.2, 0.6)):
        try:
            for delay in delays:
                self._clock.schedule_once(
                    lambda dt, ref=owner_ref: self._reveal_owner(ref), delay)
        except Exception as exc:
            self._warn_once("reveal", "défilement du champ impossible", exc)

    def _reveal_owner(self, owner_ref=None):
        """Défile la liste du champ actif pour qu'il reste au-dessus du clavier."""
        if owner_ref is None:
            owner_ref = self.owner
        if owner_ref is None or not self._is_owner(owner_ref):
            return
        widget = owner_ref()
        if widget is None:
            return
        parent = getattr(widget, "parent", None)
        while parent is not None and not hasattr(parent, "scroll_to"):
            parent = getattr(parent, "parent", None)
        if parent is None:
            return
        try:
            # ScrollView.scroll_to attend une marge en dp et l'applique lui-même.
            parent.scroll_to(widget, padding=14, animate=False)
        except Exception as exc:
            self._warn_once("reveal", "défilement vers le champ impossible", exc)

    # ------------------------------------------------------------------
    # Fil interface Android
    # ------------------------------------------------------------------
    def _is_owner(self, owner_ref):
        return (owner_ref is not None and self.owner is owner_ref
                and owner_ref() is not None)

    def _warn_once(self, key, action, exc=None):
        if key in self._logged:
            return
        self._logged.add(key)
        _log("warning", "%s (%s)" % (action, exc) if exc is not None else action)

    def _imm(self):
        if self._imm_service is None:
            from jnius import autoclass
            import platform_tools
            Context = autoclass("android.content.Context")
            self._imm_service = platform_tools._activity().getSystemService(
                Context.INPUT_METHOD_SERVICE)
        return self._imm_service

    def _show_on_ui(self, owner_ref, text):
        if self.edit is None or not self._is_owner(owner_ref):
            return
        try:
            self.ignore = True
            try:
                self.edit.setText(text)
                self.edit.setSelection(len(text))
            finally:
                self.ignore = False
            self.edit.requestFocus()
            self._open_ime()
        except Exception as exc:
            self._warn_once("show", "échec de l'ouverture du clavier Android", exc)

    def _retry_on_ui(self, owner_ref):
        if self.edit is None or not self._is_owner(owner_ref):
            return
        try:
            imm = self._imm()
            if imm is not None and not imm.isAcceptingText():
                self.edit.requestFocus()
                self._open_ime()
        except Exception as exc:
            self._warn_once("retry", "seconde ouverture du clavier Android impossible", exc)

    def _open_ime(self):
        imm = self._imm()
        if imm is None:
            raise RuntimeError("service de clavier Android introuvable")
        try:
            imm.restartInput(self.edit)
        except Exception:
            pass  # Facultatif : showSoftInput reste disponible.
        try:
            from jnius import autoclass
            version = autoclass("android.os.Build$VERSION")
            if version.SDK_INT >= 30:
                controller = self.edit.getWindowInsetsController()
                if controller is not None:
                    types = autoclass("android.view.WindowInsets$Type")
                    controller.show(types.ime())
        except Exception:
            pass  # Facultatif : showSoftInput reste disponible.
        imm.showSoftInput(self.edit, 0)

    def _hide_on_ui(self):
        if self.edit is None:
            return
        try:
            imm = self._imm()
            token = self.edit.getWindowToken()
            if imm is not None and token is not None:
                imm.hideSoftInputFromWindow(token, 0)
            self.edit.clearFocus()
        except Exception as exc:
            self._warn_once("hide", "fermeture du clavier Android impossible", exc)

    # ------------------------------------------------------------------
    # Texte saisi (fil interface Android -> fil principal Kivy)
    # ------------------------------------------------------------------
    def _native_text_changed(self, editable):
        if self.ignore or not self.ready:
            return
        owner_ref = self.owner
        if owner_ref is None or owner_ref() is None:
            return
        try:
            text = str(editable.toString())
            self._clock.schedule_once(
                lambda dt: self._apply_text(owner_ref, text), 0)
        except Exception as exc:
            self._warn_once("text", "lecture du texte saisi impossible", exc)

    def _apply_text(self, owner_ref, text):
        if not self._is_owner(owner_ref):
            return
        widget = owner_ref()
        if widget is None or widget.text == text:
            return
        try:
            widget.text = text
        except Exception as exc:
            self._warn_once("text", "écriture dans le champ Kivy impossible", exc)

    def _retry(self, owner_ref):
        if not self._is_owner(owner_ref):
            return
        try:
            self._retry_ui(owner_ref)
        except Exception as exc:
            self._warn_once("retry", "seconde tentative impossible", exc)


def _make_watcher(bridge):
    from jnius import PythonJavaClass, java_method

    class TextWatcher(PythonJavaClass):
        __javainterfaces__ = ["android/text/TextWatcher"]
        __javacontext__ = "app"

        @java_method("(Ljava/lang/CharSequence;III)V")
        def beforeTextChanged(self, text, start, count, after):
            pass

        @java_method("(Ljava/lang/CharSequence;III)V")
        def onTextChanged(self, text, start, before, count):
            pass

        @java_method("(Landroid/text/Editable;)V")
        def afterTextChanged(self, editable):
            bridge._native_text_changed(editable)

    return TextWatcher()


def _make_insets_listener(bridge):
    from jnius import PythonJavaClass, java_method

    class InsetsListener(PythonJavaClass):
        __javainterfaces__ = ["android/view/View$OnApplyWindowInsetsListener"]
        __javacontext__ = "app"

        @java_method("(Landroid/view/View;Landroid/view/WindowInsets;)"
                     "Landroid/view/WindowInsets;")
        def onApplyWindowInsets(self, view, insets):
            bridge._on_window_insets(insets)
            return insets

    return InsetsListener()
