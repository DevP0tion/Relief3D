@echo off
rem usage: build.cmd C:\path\to\Mindustry.jar   (needs JDK 17 or later)
rem With ANDROID_HOME set to an Android SDK (build-tools and a platform installed), the jar also runs on Android.
if "%~1"=="" goto usage
set "GAME=%~f1"
cd /d "%~dp0"
if exist out rmdir /s /q out
mkdir out
javac --release 17 -encoding UTF-8 -cp "%GAME%" -d out src\relief3d\*.java || exit /b 1
if not defined ANDROID_HOME goto desktop
set "D8="
set "SDK="
for /d %%d in ("%ANDROID_HOME%\build-tools\*") do if exist "%%~d\lib\d8.jar" set "D8=%%~d\lib\d8.jar"
for /d %%d in ("%ANDROID_HOME%\platforms\*") do if exist "%%~d\android.jar" set "SDK=%%~d\android.jar"
if not defined D8 goto nosdk
if not defined SDK goto nosdk
jar cf classes.jar -C out .
java -cp "%D8%" com.android.tools.r8.D8 --release --min-api 21 --lib "%SDK%" --classpath "%GAME%" --output out classes.jar || exit /b 1
del classes.jar
goto pack
:desktop
echo ANDROID_HOME is not set: building for PC only
:pack
xcopy /e /i /y assets out >nul
copy /y mod.hjson out >nul
copy /y icon.png out >nul
copy /y LICENSE out >nul
copy /y baked\* out >nul
jar cf relief3d.jar -C out .
echo relief3d.jar done
exit /b 0
:nosdk
echo No build-tools or platform found in %ANDROID_HOME%
exit /b 1
:usage
echo usage: build.cmd C:\path\to\Mindustry.jar
exit /b 1
