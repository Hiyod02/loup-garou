[app]

# (str) Title of your application
title = Loup-Garou

# (str) Package name
package.name = loupgarumobile

# (str) Package domain (needed for android/ios packaging)
package.domain = org.loupgarou

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,jpeg,mp3,atlas,ttf,json,txt

# (list) Source files to exclude
source.exclude_exts = spec,md

# Les dossiers assets/roles/ et assets/audio/ sont dans source.dir :
# ils sont donc inclus automatiquement (extensions png, jpg, mp3).
source.exclude_patterns = build/*,bin/*,.buildozer/*,__pycache__/*,*.pyc

# (str) Application versioning (method 1)
version = 1.0.0.5

# (list) Application requirements
requirements = python3,kivy==2.3.0,plyer,android

# (str) Presplash of the application (optional)
# presplash.filename = %(source.dir)s/assets/presplash.png

# (str) Icon of the application (optional)
# Décommentez la ligne suivante quand assets/icon.png existe (carré, 512×512 px minimum).
# icon.filename = %(source.dir)s/assets/icon.png

# (str) Supported orientation
orientation = portrait

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# (list) Permissions
android.permissions = VIBRATE

# (int) Target Android API
android.api = 35

# (int) Minimum API your APK / AAB will support.
android.minapi = 24

# (int) Android SDK version to use
#android.sdk = 20

# (str) Android NDK version to use
android.ndk = 28c

# (int) Android NDK API to use
android.ndk_api = 24

# (bool) If True, then skip trying to update the Android SDK
#android.skip_update = False

# (bool) If True, then automatically accept SDK license agreements
android.accept_sdk_license = True

# (str) Android app theme, default is ok for Kivy-based app
# android.apptheme = "@android:style/Theme.NoTitleBar"

# (list) Pattern to whitelist for the .apk packaging
android.whitelist =

# (str) Path to a custom white list
android.whitelist_src =

# (str) Path to a custom blacklist
android.blacklist_src =

# (list) List of Java .jar files to add to the libs
android.add_jars = 

# (list) List of Java files to add to the android project
android.add_src =

# (list) Android AAR archives to add
android.add_aars =

# (list) Put these files or directories in the apk assets directory
android.add_assets =

# (list) Put these files or directories in the apk res directory
android.add_resources =

# (list) Gradle dependencies
android.gradle_dependencies =

# (list) P4a local recipes
p4a.local_recipes =

# (str) python-for-android branch or tag
p4a.branch = develop

# (str) python-for-android git clone directory
#p4a.source_dir =

# (str) The directory in which python-for-android should look for your own build recipes
#p4a.local_recipes =

# (str) Filename to the hook for p4a
#p4a.hook =

# (str) Bootstrap to use
p4a.bootstrap = sdl2

# (int) Port number to specify the debug port
#android.debug_port = 5000

# (str) Android app permissions for the storage
android.private_storage = True

# (str) Android logcat filters
android.logcat_filters = *:S python:D

# (bool) Copy library instead of making a libpymodules.so
android.copy_libs = 1

# (str) The Android arch to build
android.archs = arm64-v8a

# (int) Number of application versions to keep
android.release_artifact = aab

#
# Buildozer
#

[buildozer]

# (int) Log level
log_level = 2

# (str) Warning on build if buildozer version is too old
warn_on_root = 1

# (str) Path to build artifact storage, absolute or relative to spec file
# build_dir = ./.buildozer

# (str) Path to build output (i.e. .apk, .aab)
# bin_dir = ./bin
