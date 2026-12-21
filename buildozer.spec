[app]
title = Loup-Garou Mobile
package.name = loupgarumobile
package.domain = fr.hiyod02
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,mp3,json,ttf,otf,wav,ogg
source.exclude_dirs = __pycache__,.git,venv,buildozer-env
version = 1.0.0.10
android.numeric_version = 102410010
requirements = python3,kivy,plyer,pyjnius,sqlite3
p4a.branch = develop
orientation = portrait
icon.filename = assets/icon.png
presplash.filename = assets/presplash.png
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.permissions = VIBRATE
android.extra_manifest_xml = android_queries.xml
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
