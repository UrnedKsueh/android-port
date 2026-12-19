# Audacity 4 Android port: working notes

## Setup

Fork github.com/audacity/audacity to your own account, then create a branch called android-port. Upload the file .github/workflows/android-build.yml from this folder into that branch (the GitHub app or website lets you add files directly). Pushing to android-port starts a build automatically, and you can also start one by hand from the Actions tab with Run workflow, where you can change the Qt version, the NDK version and pass extra CMake arguments.

## Reading the first results

Expect the first runs to fail, and treat that as progress. Every run uploads configure.log and build.log as an artifact called build-logs. The first failure will almost certainly be at the CMake configure step, because Audacity 4 was written for desktop Qt and its CMake files probably do not yet know about an Android target. Whatever the log says is missing is your next task. If a run does produce an apk, it lands in an artifact called audacity-android.

## Values to confirm

The workflow guesses Qt 6.8.3 with NDK 26.1.10909125, which is the pairing Qt 6.8 documents for Android. Check Audacity's BUILDING.md and the Qt version its CMake asks for, and change the workflow inputs to match. Qt modules beyond networkauth and qt5compat (for example multimedia) may need adding to the two modules lines. Audacity's third-party libraries may be fetched through a package manager step that the desktop CI scripts under buildscripts/ci/linux do for you; read those scripts and copy what they install into the System packages step.

## Order of work

First get CMake to configure for Android, which usually means adding an ANDROID branch that skips desktop-only parts such as the docking-window library and the plugin scanners. Second get everything to compile and link into one shared library. Third replace the desktop audio backend with Oboe or AAudio so sound can play and record. Fourth switch file open and save to Android's document picker and request the microphone permission. Fifth make the interface usable by touch: larger hit areas, no hover states, and a layout that fits a phone screen. Only after the third step will the app produce any sound, so do not judge the project before then.

## Using an AI agent

Give your coding agent, whether Antigravity or another, one failing log at a time along with the file it points at, and ask for the smallest change that fixes that single error. Commit after every fix so a bad suggestion is easy to undo. Keep Audacity's GPL license and the upstream history intact in your fork.
