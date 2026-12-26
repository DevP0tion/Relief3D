@echo off
rem usage: build.bat [C:\path\to\Mindustry.jar]   (needs JDK 17 or later)
rem Without a path (for example when double-clicked) it uses %%MINDUSTRY%%, or else Mindustry.jar in the folder above,
rem and then also updates the mod in the game, if it is installed there.
rem With ANDROID_HOME set to an Android SDK (build-tools and a platform installed), the jar also runs on Android.
if "%~1"=="" goto auto
set "GAME=%~f1"
if not exist "%GAME%" goto nogame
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
jar cf relief3d.jar -C out . || goto nojar
echo relief3d.jar done
exit /b 0
:nosdk
echo No build-tools or platform found in %ANDROID_HOME%
exit /b 1
:nojar
echo Could not write relief3d.jar. Close the game if it is using the file.
exit /b 1
:nogame
echo Game not found: %GAME%
echo usage: build.bat C:\path\to\Mindustry.jar
exit /b 1
:auto
set "GAME=%MINDUSTRY%"
if not defined GAME set "GAME=%~dp0..\Mindustry.jar"
call "%~f0" "%GAME%" && call :update
set "CODE=%errorlevel%"
pause
exit /b %CODE%
:update
set "MOD=%APPDATA%\Mindustry\mods\relief3d.zip"
if not exist "%MOD%" echo The mod is not installed in the game yet. Import relief3d.jar once from the Mods menu.& exit /b 0
rem move fails while the game is using the file; copying straight over it would break the running game
copy /y "%~dp0relief3d.jar" "%MOD%.new" >nul && move /y "%MOD%.new" "%MOD%" >nul && echo Mod in the game updated.&& exit /b 0
if exist "%MOD%.new" del "%MOD%.new"
echo Could not update the mod in the game. Close the game and run this again.
exit /b 1
