import os, shutil, glob, re
from PIL import Image
main = 'android/app/src/main'
java = main + '/java/fr/azzura/skipper'
for f in ('NmeaNetPlugin.java', 'MainActivity.java'):
    shutil.copy(f, java)
p = main + '/AndroidManifest.xml'
s = open(p).read()
perms = ['INTERNET', 'ACCESS_NETWORK_STATE', 'ACCESS_WIFI_STATE', 'CHANGE_WIFI_MULTICAST_STATE',
         'ACCESS_COARSE_LOCATION', 'ACCESS_FINE_LOCATION', 'VIBRATE']
add = ''.join(f'    <uses-permission android:name="android.permission.{x}" />\n' for x in perms if f'.{x}"' not in s)
open(p, 'w').write(s.replace('</manifest>', add + '</manifest>'))
icon = Image.open('icon-512.png').convert('RGBA')
for d, k in {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}.items():
    for name, size in (('ic_launcher', 48), ('ic_launcher_round', 48), ('ic_launcher_foreground', 108)):
        n = int(size * k)
        icon.resize((n, n), Image.LANCZOS).save(f'{main}/res/mipmap-{d}/{name}.png')
g = 'android/app/build.gradle'
s = open(g).read()
s = re.sub(r'versionCode \d+', 'versionCode ' + os.environ.get('GITHUB_RUN_NUMBER', '1'), s)
open(g, 'w').write(s)
os.makedirs(os.path.expanduser('~/.android'), exist_ok=True)
shutil.copy('skipper.keystore', os.path.expanduser('~/.android/debug.keystore'))
