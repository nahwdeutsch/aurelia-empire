from pathlib import Path
import os
p = Path('android/build.gradle.kts')
s = p.read_text()
old = 'applicationId = BuildConfig.identifier'
assert s.count(old) == 1, 'Upstream applicationId layout changed'
s = s.replace(old, 'applicationId = "com.aurelia.empire"')
sdk = int(os.environ['AURELIA_COMPILE_SDK'])
assert s.count('compileSdk = 37') == 1
s = s.replace('compileSdk = 37', f'compileSdk = {sdk}')
p.write_text(s)
p = Path('android/res/values/strings.xml')
s = p.read_text()
old = '<string name="app_name">Unciv</string>'
assert s.count(old) == 1, 'Upstream app label changed'
p.write_text(s.replace(old, '<string name="app_name">AURELIA F0</string>'))
