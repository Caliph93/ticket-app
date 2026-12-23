[app]

title = بلیت‌فروش
package.name = ticketapp
package.domain = ir.ticketapp

source.dir = .
source.include_exts = py,png,jpg,jpeg,atlas,ttf,otf,json
source.exclude_dirs = tests,bin,.github,.venv,venv,__pycache__,build,dist
source.exclude_patterns = buildozer.spec,requirements.txt,README.md,.gitignore

version = 1.0.0

requirements = python3,kivy==2.3.2,arabic-reshaper==3.1.0,python-bidi==0.4.2

presplash.filename = %(source.dir)s/assets/presplash.png
icon.filename = %(source.dir)s/assets/icon.png

orientation = portrait
fullscreen = 0

# Android
android.permissions =
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
# Packages are preinstalled in CI (latest preview build-tools breaks sdkmanager)
android.skip_update = True

p4a.bootstrap = sdl2

[buildozer]

log_level = 2
warn_on_root = 1
