"""Tests du clavier Android natif (simulation de classes Java) et de la version.

La simulation Android tourne dans un sous-processus pour ne pas mélanger les
fausses classes Kivy/Java avec les autres tests.

Lancement : python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run_simulation():
    """Simule Android, SDL, pyjnius et un EditText pour tester le clavier."""
    import types

    sys.path.insert(0, ROOT)
    events = []

    # ---- Fausse couche Kivy ----
    kivy = types.ModuleType("kivy")
    kivy_utils = types.ModuleType("kivy.utils")
    kivy_utils.platform = "android"
    kivy_clock = types.ModuleType("kivy.clock")

    class Clock:
        @staticmethod
        def schedule_once(fn, dt=0):
            events.append(("clock", round(dt, 2)))
            fn(dt)
            return True

    kivy_clock.Clock = Clock

    kivy_logger = types.ModuleType("kivy.logger")

    class FakeLogger:
        logs = []

        @classmethod
        def _write(cls, level, message, *args):
            cls.logs.append((level, message % args if args else message))

        @classmethod
        def info(cls, message, *args):
            cls._write("info", message, *args)

        @classmethod
        def warning(cls, message, *args):
            cls._write("warning", message, *args)

        @classmethod
        def error(cls, message, *args):
            cls._write("error", message, *args)

        @classmethod
        def exception(cls, message, *args):
            cls._write("exception", message, *args)

    kivy_logger.Logger = FakeLogger
    kivy_metrics = types.ModuleType("kivy.metrics")
    kivy_metrics.dp = lambda value: value
    kivy_core = types.ModuleType("kivy.core")
    kivy_window = types.ModuleType("kivy.core.window")
    kivy_sdl2 = types.ModuleType("kivy.core.window.window_sdl2")

    class FakeSystemKeyboard:
        callback = None
        target = None

    class WindowBase:
        def __init__(self):
            self._system_keyboard = FakeSystemKeyboard()
            self._sdl_keyboard = None
            self.sdl_shows = 0
            self.sdl_hides = 0

        def request_keyboard(self, callback, target, input_type="text",
                             keyboard_suggestions=True):
            self.release_keyboard(target)
            keyboard = self._system_keyboard
            keyboard.callback = callback
            keyboard.target = target
            events.append(("windowbase_request", target))
            return keyboard

        def release_keyboard(self, target=None):
            keyboard = self._system_keyboard
            callback = keyboard.callback
            keyboard.callback = None
            keyboard.target = None
            if callback:
                callback()
            events.append(("windowbase_release", target))

    class WindowSDL(WindowBase):
        def request_keyboard(self, callback, target, input_type="text",
                             keyboard_suggestions=True):
            self._sdl_keyboard = super().request_keyboard(
                callback, target, input_type, keyboard_suggestions)
            self.sdl_shows += 1
            events.append(("sdl_show", target))
            return self._sdl_keyboard

        def release_keyboard(self, *largs):
            super().release_keyboard(*largs)
            self._sdl_keyboard = None
            self.sdl_hides += 1
            events.append(("sdl_hide", None))
            return True

    kivy_window.WindowBase = WindowBase
    kivy_window.WindowSDL = WindowSDL
    kivy_sdl2.WindowSDL = WindowSDL
    kivy_core.window = kivy_window
    kivy.core = kivy_core
    kivy.utils = kivy_utils
    kivy.clock = kivy_clock
    for name, module in (
            ("kivy", kivy), ("kivy.utils", kivy_utils), ("kivy.clock", kivy_clock),
            ("kivy.logger", kivy_logger), ("kivy.metrics", kivy_metrics),
            ("kivy.core", kivy_core), ("kivy.core.window", kivy_window),
            ("kivy.core.window.window_sdl2", kivy_sdl2)):
        sys.modules[name] = module

    # ---- Faux android.runnable ----
    android_mod = types.ModuleType("android")
    runnable_mod = types.ModuleType("android.runnable")

    def run_on_ui_thread(fn):
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)
        return wrapper

    runnable_mod.run_on_ui_thread = run_on_ui_thread
    android_mod.runnable = runnable_mod
    sys.modules["android"] = android_mod
    sys.modules["android.runnable"] = runnable_mod

    # ---- Fausses classes Java ----
    class FakeEditable:
        def __init__(self, text):
            self._text = text

        def toString(self):
            return self._text

    class FakeEditText:
        created = []
        fail = False

        def __init__(self, activity):
            if FakeEditText.fail:
                raise RuntimeError("EditText indisponible")
            self.activity = activity
            self.text = ""
            self.selection = None
            self.focused = False
            self.cleared = False
            self.listeners = []
            self.window_token = "token"
            self.alpha = None
            self.single_line = False
            self.input_type = None
            self.ime_options = None
            self.focusable = False
            self.touch_mode = False
            FakeEditText.created.append(self)
            events.append(("edit_create", None))

        def setSingleLine(self, value):
            self.single_line = bool(value)

        def setInputType(self, value):
            self.input_type = value

        def setImeOptions(self, value):
            self.ime_options = value

        def setAlpha(self, value):
            self.alpha = value

        def setFocusable(self, value):
            self.focusable = bool(value)

        def setFocusableInTouchMode(self, value):
            self.touch_mode = bool(value)

        def addTextChangedListener(self, listener):
            self.listeners.append(listener)

        def setText(self, text):
            self.text = str(text)
            events.append(("edit_set_text", self.text))
            for listener in list(self.listeners):
                listener.afterTextChanged(FakeEditable(self.text))

        def getText(self):
            return FakeEditable(self.text)

        def setSelection(self, value):
            self.selection = value

        def requestFocus(self):
            self.focused = True
            self.cleared = False
            self.activity.focused_view = self
            events.append(("edit_focus", None))
            return True

        def clearFocus(self):
            self.focused = False
            self.cleared = True
            if self.activity.focused_view is self:
                self.activity.focused_view = None
            events.append(("edit_clear_focus", None))

        def getWindowToken(self):
            return self.window_token

        def getWindowInsetsController(self):
            return FakeInsetsController(self.activity)

    class FakeInsetsController:
        def __init__(self, activity):
            self.activity = activity

        def show(self, types_mask):
            self.activity.imm.keyboard_shown = True
            events.append(("insets_show", types_mask))

    class FakeIMM:
        def __init__(self):
            self.keyboard_shown = False
            self.restarted = 0
            self.shown = 0
            self.hidden = 0

        def restartInput(self, view):
            self.restarted += 1
            events.append(("imm_restart", None))

        def showSoftInput(self, view, flags):
            self.shown += 1
            self.keyboard_shown = True
            events.append(("imm_show", flags))
            return True

        def hideSoftInputFromWindow(self, token, flags):
            self.hidden += 1
            self.keyboard_shown = False
            events.append(("imm_hide", flags))
            return True

        def isAcceptingText(self):
            return self.keyboard_shown

    class FakeContext:
        INPUT_METHOD_SERVICE = "input_method"

    class FakeWindow:
        def __init__(self):
            self.soft_input_mode = None

        def setSoftInputMode(self, mode):
            self.soft_input_mode = mode
            events.append(("soft_input_mode", mode))

    class FakeActivity:
        def __init__(self):
            self.imm = FakeIMM()
            self.window = FakeWindow()
            self.added_views = []
            self.focused_view = None

        def getSystemService(self, name):
            assert name == "input_method"
            return self.imm

        def getWindow(self):
            return self.window

        def addContentView(self, view, params):
            self.added_views.append((view, params.width, params.height))
            events.append(("add_content_view", (params.width, params.height)))

    activity = FakeActivity()

    class FakeWindowManagerLayoutParams:
        SOFT_INPUT_ADJUST_RESIZE = 16

    class FakeInsets:
        def __init__(self, bottom):
            self.bottom = bottom

    class FakeWindowInsets:
        def __init__(self, ime_bottom):
            self.ime_bottom = ime_bottom

        def getInsets(self, mask):
            return FakeInsets(self.ime_bottom)

    class FakeLayout:
        def __init__(self):
            self.listener = None
            self.padding = [0, 0, 0, 0]
            self.requested = 0

        def setOnApplyWindowInsetsListener(self, listener):
            self.listener = listener

        def requestApplyInsets(self):
            self.requested += 1

        def setPadding(self, left, top, right, bottom):
            self.padding = [left, top, right, bottom]

    layout = FakeLayout()

    class FakeLayoutParams:
        def __init__(self, width, height):
            self.width = width
            self.height = height

    class FakeInputType:
        TYPE_CLASS_TEXT = 1

    class FakeEditorInfo:
        IME_ACTION_DONE = 6

    class FakeVersion:
        SDK_INT = 35

    class FakeWindowInsetsType:
        @staticmethod
        def ime():
            return 8

    class FakePythonActivity:
        mActivity = activity

        @staticmethod
        def getLayout():
            return layout

    class FakePythonJavaClass:
        def __init__(self):
            pass

    def java_method(signature):
        def decorator(fn):
            return fn
        return decorator

    classes = {
        "android.widget.EditText": FakeEditText,
        "android.view.ViewGroup$LayoutParams": FakeLayoutParams,
        "android.view.WindowManager$LayoutParams": FakeWindowManagerLayoutParams,
        "android.text.InputType": FakeInputType,
        "android.view.inputmethod.EditorInfo": FakeEditorInfo,
        "android.os.Build$VERSION": FakeVersion,
        "android.view.WindowInsets$Type": FakeWindowInsetsType,
        "android.view.WindowInsetsController": object,
        "android.content.Context": FakeContext,
        "org.kivy.android.PythonActivity": FakePythonActivity,
    }

    def autoclass(name):
        return classes[name]

    def cast(cls_name, obj):
        return obj

    jnius_mod = types.ModuleType("jnius")
    jnius_mod.autoclass = autoclass
    jnius_mod.cast = cast
    jnius_mod.PythonJavaClass = FakePythonJavaClass
    jnius_mod.java_method = java_method
    sys.modules["jnius"] = jnius_mod

    import android_keyboard

    class FakeWidget:
        def __init__(self, text=""):
            self.text = text
            self.parent = None

    class FakeScrollView:
        def __init__(self):
            self.calls = []
            self.parent = None

        def scroll_to(self, widget, padding=10, animate=True):
            self.calls.append((widget, padding, animate))

    def check(condition, message):
        if not condition:
            raise AssertionError(message)

    # 1. Mise en place
    check(android_keyboard.setup() is True, "setup doit reussir")
    check(android_keyboard.is_active() is True,
          "clavier natif actif : " + str(getattr(android_keyboard._bridge, "error", "")))
    check(len(FakeEditText.created) == 1, "un seul EditText cree")
    edit = FakeEditText.created[0]
    check(edit.single_line and edit.input_type == 1, "EditText configure")
    check(edit.alpha == 0.0 and edit.focusable and edit.touch_mode,
          "EditText invisible et focusable")
    check(activity.added_views and activity.added_views[0][1:] == (1, 1),
          "EditText ajoute en 1x1")
    check(activity.window.soft_input_mode == 16,
          "fenetre Android en mode adjustResize")
    check(layout.listener is not None and layout.requested == 1,
          "surveillance des insets du clavier installee")
    check(any("clavier natif Android prêt" in msg for _, msg in FakeLogger.logs),
          "journal : clavier natif pret")

    # 1b. Hauteur du clavier Android 15 : la surface est reduite puis restauree
    insets = FakeWindowInsets(320)
    check(layout.listener.onApplyWindowInsets(layout, insets) is insets,
          "le listener rend les insets")
    check(layout.padding == [0, 0, 0, 320],
          "la fenetre est reduite de la hauteur du clavier")
    layout.listener.onApplyWindowInsets(layout, FakeWindowInsets(0))
    check(layout.padding == [0, 0, 0, 0],
          "la fenetre reprend sa taille apres le clavier")

    # 2. Le clavier SDL n'est plus appele
    window = WindowSDL()
    t1 = FakeWidget("Jean")
    window.request_keyboard(lambda: None, t1)
    check(window.sdl_shows == 0, "SDL ne doit pas ouvrir le clavier")
    check(window._system_keyboard.target is t1, "Kivy garde le focus du champ")

    # 3. Ouverture pour un champ
    w1 = FakeWidget("Jean")
    scroll = FakeScrollView()
    row = FakeWidget()
    row.parent = scroll
    w1.parent = row
    events.clear()
    check(android_keyboard.show(w1) is True, "show doit reussir")
    check(edit.text == "Jean" and edit.selection == 4, "texte initial copie")
    check(edit.focused is True, "EditText doit prendre le focus")
    names = [event[0] for event in events]
    check("insets_show" in names and "imm_show" in names,
          "le clavier doit etre demande (WindowInsets + showSoftInput)")
    check(("clock", 0.3) in events, "une seconde tentative est planifiee")
    check(scroll.calls and scroll.calls[-1][0] is w1,
          "le champ actif est defile pour rester visible")
    check(scroll.calls[-1][1:] == (14, False), "defilement sans animation")

    # 3b. Le clavier change de hauteur : le champ actif est redefile
    scroll.calls.clear()
    layout.listener.onApplyWindowInsets(layout, FakeWindowInsets(300))
    check(layout.padding == [0, 0, 0, 300], "nouvelle hauteur appliquee")
    check(scroll.calls and scroll.calls[-1][0] is w1,
          "le champ actif est redefile apres changement du clavier")
    layout.listener.onApplyWindowInsets(layout, FakeWindowInsets(0))
    check(layout.padding == [0, 0, 0, 0], "clavier ferme : taille rendue")

    # 4. Saisie utilisateur -> texte Kivy
    edit.setText("Jeanne")
    check(w1.text == "Jeanne", "le texte saisi doit arriver dans Kivy")
    check(len(FakeEditText.created) == 1, "pas de nouvel EditText")

    # 5. Changement de champ dans l'ordre normal (ancien lache puis nouveau)
    w2 = FakeWidget("")
    android_keyboard.hide(w1)
    check(activity.imm.hidden == 1, "l'ancien champ ferme le clavier")
    android_keyboard.show(w2)
    check(edit.text == "" and edit.selection == 0, "nouveau champ vide")
    check(activity.imm.keyboard_shown is True, "le clavier se rouvre")
    check(activity.imm.hidden == 1, "pas de fermeture apres la reouverture")
    edit.setText("Paul")
    check(w2.text == "Paul", "saisie du second champ")
    check(w1.text == "Jeanne", "le premier champ garde son texte")

    # 6. Changement de champ dans l'ordre inverse (nouveau pris puis ancien lache)
    w3 = FakeWidget("Lucie")
    android_keyboard.show(w3)
    hidden_before = activity.imm.hidden
    android_keyboard.hide(w2)
    check(activity.imm.hidden == hidden_before,
          "l'ancien champ ne doit pas fermer le nouveau clavier")
    check(edit.text == "Lucie", "texte du troisieme champ")
    check(activity.imm.keyboard_shown is True, "clavier reste ouvert")
    edit.setText("Lucie B")
    check(w3.text == "Lucie B", "saisie du troisieme champ")

    # 7. Appui sur un champ deja actif : relance
    activity.imm.keyboard_shown = False
    edit.focused = False
    android_keyboard.show(w3)
    check(edit.focused is True and activity.imm.keyboard_shown is True,
          "un nouvel appui relance le clavier")
    check(edit.text == "Lucie B" and edit.selection == len("Lucie B"),
          "le texte est conserve au nouvel appui")

    # 8. Fermeture
    android_keyboard.hide(w3)
    check(activity.imm.hidden == 2, "hide ferme le clavier")
    check(edit.cleared is True, "hide libere le focus Android")
    check(android_keyboard.show(w3) is True, "show reste possible apres hide")

    # 9. Liberation Kivy sans clavier SDL
    hides_before = window.sdl_hides
    window.release_keyboard()
    check(window.sdl_shows == 0 and window.sdl_hides == hides_before,
          "release Kivy ne touche pas a SDL")

    # 10. Repli si le champ natif ne peut pas etre cree
    FakeLogger.logs.clear()
    android_keyboard._patched = False
    android_keyboard._bridge = None
    FakeEditText.fail = True
    check(android_keyboard.setup() is True, "setup ne plante pas")
    check(android_keyboard.is_active() is False, "clavier natif inactif si echec")
    fallbacks = [msg for level, msg in FakeLogger.logs
                 if level == "warning" and "retour au clavier Kivy" in msg]
    check(len(fallbacks) == 1 and "EditText indisponible" in fallbacks[0],
          "journal : echec clair du clavier natif")
    window2 = WindowSDL()
    t2 = FakeWidget("x")
    window2.request_keyboard(lambda: None, t2)
    check(window2.sdl_shows == 1,
          "repli : le clavier SDL s'ouvre si le natif echoue")
    check(android_keyboard.show(t2) is False, "show renvoie False si inactif")
    fallbacks = [msg for _, msg in FakeLogger.logs
                 if "retour au clavier Kivy" in msg]
    check(len(fallbacks) == 1, "journal : le repli n'est pas repete")
    print("ANDROID KEYBOARD ALL OK")


class ClavierAndroidTest(unittest.TestCase):
    def test_simulation_android(self):
        result = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--simulate"],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ANDROID KEYBOARD ALL OK", result.stdout)

    def test_version_1_0_0_10(self):
        with open(os.path.join(ROOT, "buildozer.spec"), encoding="utf-8") as handle:
            spec = handle.read()
        self.assertIn("version = 1.0.0.10", spec)
        self.assertIn("android.numeric_version = 102410010", spec)
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        self.assertIn("Version 1.0.0.10", main)


if __name__ == "__main__":
    if "--simulate" in sys.argv:
        _run_simulation()
