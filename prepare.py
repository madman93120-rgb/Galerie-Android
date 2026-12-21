from pathlib import Path
import os, shutil, re

src = Path("upstream")
app = src / "app"
main = app / "src/main"
def edit(path, old, new):
    data = path.read_text(encoding="utf-8")
    assert data.count(old) == 1, (path, old)
    path.write_text(data.replace(old,new), encoding="utf-8")

gradle = app / "build.gradle.kts"
edit(gradle,'    defaultConfig {','    defaultConfig {\n        ndk { abiFilters.add("arm64-v8a") }')
edit(gradle,'applicationId = "com.librestatic.lightforge"','applicationId = "fr.imad.galerie"')
edit(gradle,'versionName = "1.0.2"',f'versionName = "1.0.{int(os.environ["GITHUB_RUN_NUMBER"])+1}"')
for option in ["isMinifyEnabled","isShrinkResources"]:
    edit(gradle,option+" = true",option+" = false")
for path in (src/"core").glob("*/build.gradle.kts"):
    if "27.1.12297006" in path.read_text(encoding="utf-8"):
        edit(path,"27.1.12297006","27.3.13750724")
for path in (main/"res").glob("values*/strings.xml"):
    data = path.read_text(encoding="utf-8")
    data = re.sub(r'(<string name="app_(?:full_)?name"[^>]*>)[^<]*',r'\1Galerie Imad',data)
    path.write_text(data.replace("Lightforge Studio","Galerie Imad"),encoding="utf-8")
for icon in Path(".").glob("ic_launcher_*.xml"):
    shutil.copy(icon,main/"res/drawable")
edit(main/"AndroidManifest.xml",'<uses-permission android:name="android.permission.INTERNET" />','<uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />')
edit(main/"res/xml/file_paths.xml",'</paths>','<cache-path name="updates" path="updates/" />\n</paths>')
k = main/"kotlin/com/librestatic/lightforge"
edit(k/"AboutContent.kt","            Image(","            GalerieUpdateButton()\n            Image(")
shutil.copy("GalerieUpdate.kt",k)
