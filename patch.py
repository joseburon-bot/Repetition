import re, pathlib, shutil

root = pathlib.Path('.')

# === 1. Nettoyage des anciens MainActivity (évite le "duplicate class") ===
android_java = root / 'android/app/src/main/java'
if android_java.exists():
    for p in android_java.rglob('MainActivity.java'):
        print(f'Suppression ancien MainActivity: {p}')
        p.unlink()

# === 2. Création du bon package et copie des fichiers Java ===
jdir = root / 'android/app/src/main/java/com/azzura/skipperais'
jdir.mkdir(parents=True, exist_ok=True)

shutil.copy('NmeaNetPlugin.java', jdir / 'NmeaNetPlugin.java')
shutil.copy('MainActivity.java', jdir / 'MainActivity.java')
print('MainActivity.java et NmeaNetPlugin.java copiés dans com.azzura.skipperais')

# === 3. Permissions ===
mf = root / 'android/app/src/main/AndroidManifest.xml'
t = mf.read_text()
perms = [
    'android.permission.INTERNET',
    'android.permission.ACCESS_NETWORK_STATE',
    'android.permission.ACCESS_WIFI_STATE',
    'android.permission.CHANGE_WIFI_MULTICAST_STATE',
    'android.permission.ACCESS_FINE_LOCATION',
    'android.permission.ACCESS_COARSE_LOCATION',
    'android.permission.WAKE_LOCK'
]
for p in perms:
    if p not in t:
        t = t.replace('</manifest>', f'    <uses-permission android:name="{p}" />\n</manifest>')
mf.write_text(t)

# === 4. Forcer minSdk 24 + targetSdk 27 (compatible Tab A6 Android 8.1) ===
gf = root / 'android/app/build.gradle'
g = gf.read_text()

g = re.sub(r'minSdkVersion\s+\d+', 'minSdkVersion 24', g)
g = re.sub(r'targetSdkVersion\s+\d+', 'targetSdkVersion 27', g)
g = re.sub(r'minSdk\s+\d+', 'minSdk 24', g)
g = re.sub(r'targetSdk\s+\d+', 'targetSdk 27', g)

# Signing config
block = """
    signingConfigs {
        debug {
            storeFile file('../../skipper.keystore')
            storePassword 'skipper123'
            keyAlias 'skipper'
            keyPassword 'skipper123'
            storeType 'pkcs12'
        }
    }
"""
if 'signingConfigs' not in g:
    g = re.sub(r'(\nandroid\s*\{)', lambda m: m.group(1) + block, g, count=1)

if 'signingConfig signingConfigs.debug' not in g:
    g = re.sub(
        r'(buildTypes\s*\{[^}]*debug\s*\{)',
        r'\1\n            signingConfig signingConfigs.debug',
        g,
        count=1
    )

gf.write_text(g)

# === 5. Icônes ===
res = root / 'android/app/src/main/res'
for d in res.glob('mipmap-*'):
    for n, src in (('ic_launcher', 'icon.png'), ('ic_launcher_round', 'icon.png'), ('ic_launcher_foreground', 'icon_foreground.png')):
        dest = d / (n + '.png')
        try:
            shutil.copy(src, dest)
        except Exception:
            pass

(res / 'values/skipper_icon.xml').write_text('<resources><color name="skipper_icon_bg">#0B1E33</color></resources>')

xml = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/skipper_icon_bg"/>
    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
</adaptive-icon>
'''
anydpi = res / 'mipmap-anydpi-v26'
anydpi.mkdir(parents=True, exist_ok=True)
for n in ('ic_launcher.xml', 'ic_launcher_round.xml'):
    (anydpi / n).write_text(xml)

print('patch ok - minSdk 24 / targetSdk 27 + nettoyage MainActivity (compatible Tab A6)')
