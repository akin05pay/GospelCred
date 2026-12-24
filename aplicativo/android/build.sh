#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
: "${TOOLS:?Android Build Tools 35}" "${ANDROID_JAR:?Android SDK platform 35}"
mkdir -p build/res/drawable-nodpi build/classes
mkdir -p build/assets
cp dist/*.{html,js,css,webp,svg,png,webmanifest} build/assets/
cp dist/192.png build/res/drawable-nodpi/icon.png
java com.sun.tools.javac.Main -source 8 -target 8 -bootclasspath "$ANDROID_JAR" -d build/classes android/MainActivity.java
"$TOOLS/d8" --lib "$ANDROID_JAR" --min-api 26 --output build build/classes/app/gospelcred/demo/*.class
"$TOOLS/aapt" package -f -M android/AndroidManifest.xml -S build/res -A build/assets -I "$ANDROID_JAR" -F build/raw.apk
(cd build && zip -q raw.apk classes.dex)
"$TOOLS/zipalign" -f 4 build/raw.apk build/aligned.apk
umask 077
if [ ! -s build/pass ]; then openssl rand -hex 32 > build/pass; fi
if [ ! -s build/demo.jks ]; then
 keytool -genkeypair -keystore build/demo.jks -storepass:file build/pass -keypass:file build/pass -alias demo -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=Gospel Cred Demo' -noprompt
fi
"$TOOLS/apksigner" sign --ks build/demo.jks --ks-pass file:build/pass --out build/Gospel-Cred-Demo.apk build/aligned.apk
"$TOOLS/apksigner" verify --verbose build/Gospel-Cred-Demo.apk
"$TOOLS/aapt" dump badging build/Gospel-Cred-Demo.apk | head -10
