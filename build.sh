#!/bin/sh
# usage: ./build.sh /path/to/Mindustry.jar   (needs JDK 17 or later)
# With ANDROID_HOME set to an Android SDK (build-tools and a platform installed), the jar also runs on Android.
set -e
[ -n "$1" ] || { echo "usage: ./build.sh /path/to/Mindustry.jar"; exit 1; }
game="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
cd "$(dirname "$0")"
rm -rf out && mkdir out
javac --release 17 -encoding UTF-8 -cp "$game" -d out src/relief3d/*.java
if [ -n "$ANDROID_HOME" ]; then
    d8="$(ls "$ANDROID_HOME"/build-tools/*/lib/d8.jar | sort -V | tail -1)"
    sdk="$(ls "$ANDROID_HOME"/platforms/*/android.jar | sort -V | tail -1)"
    jar cf classes.jar -C out .
    java -cp "$d8" com.android.tools.r8.D8 --release --min-api 21 --lib "$sdk" --classpath "$game" --output out classes.jar
    rm classes.jar
else
    echo "ANDROID_HOME is not set: building for PC only"
fi
cp -r assets/* mod.hjson icon.png LICENSE baked/* out/
jar cf relief3d.jar -C out .
echo "relief3d.jar done"
