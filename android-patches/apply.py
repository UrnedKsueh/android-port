import glob
import re
import sys


def patch(path, old, new):
    with open(path) as f:
        s = f.read()
    if new in s:
        print("already patched:", path)
        return
    if old not in s:
        print("pattern not found:", path)
        sys.exit(1)
    with open(path, "w") as f:
        f.write(s.replace(old, new, 1))
    print("patched:", path)


def force_static_recipes():
    pattern = re.compile(
        r"(-D(?:BUILD_SHARED_LIBS|EXPAT_SHARED_LIBS|PNG_SHARED|PA_BUILD_SHARED|BUILD_SHARED))=ON"
    )
    changed = 0
    for path in sorted(glob.glob("muse_deps/recipes/*/spec.cmake")):
        with open(path) as f:
            s = f.read()
        n = pattern.sub(r"\1=OFF", s)
        if n != s:
            with open(path, "w") as f:
                f.write(n)
            print("static:", path)
            changed += 1
    print("recipes switched to static:", changed)


patch(
    "muse/buildscripts/cmake/GetPlatformInfo.cmake",
    'elseif(${CMAKE_HOST_SYSTEM_NAME} MATCHES "Windows")',
    'elseif(CMAKE_SYSTEM_NAME STREQUAL "Android")\n'
    "    set(OS_IS_ANDROID 1)\n"
    'elseif(${CMAKE_HOST_SYSTEM_NAME} MATCHES "Windows")',
)

force_static_recipes()

patch(
    "muse_deps/recipes/lame/build.cmake",
    'if(BD_OS STREQUAL "windows")',
    'if(BD_OS STREQUAL "windows" OR BD_OS STREQUAL "android")',
)

patch(
    "muse_deps/recipes/portaudio/spec.cmake",
    "-DPA_BUILD_STATIC=OFF",
    "-DPA_BUILD_STATIC=ON",
)

patch(
    "muse_deps/recipes/libpng/spec.cmake",
    "-DPNG_STATIC=OFF",
    "-DPNG_STATIC=ON",
)


patch(
    "muse_deps/recipes/wxwidgets/spec.cmake",
    "    -DwxUSE_SECRETSTORE=OFF\n)",
    "    -DwxUSE_SECRETSTORE=OFF\n    -DwxUSE_GUI=OFF\n    -DCMAKE_C_FLAGS=-DHAVE_UNISTD_H\n)",
)


WX_ANDROID_PATCH = '--- a/include/wx/android/config_android.h\t2026-12-20 08:35:30.041463063 +0000\n+++ b/include/wx/android/config_android.h\t2026-12-20 08:35:30.042662341 +0000\n@@ -39,16 +39,9 @@\n #define HAVE_SSIZE_T 1\n #define HAVE_WPRINTF 1\n \n-#define SIZEOF_INT 4\n-#define SIZEOF_LONG 4\n-#define SIZEOF_LONG_LONG 8\n-#define SIZEOF_SIZE_T 4\n-#define SIZEOF_VOID_P 4\n-#define SIZEOF_WCHAR_T 4\n \n #define wxHAVE_PTHREAD_CLEANUP 1\n #define wxNO_WOSTREAM\n-#define wxSIZE_T_IS_UINT 1\n #define wxWCHAR_T_IS_REAL_TYPE 1\n \n #define wxTYPE_SA_HANDLER int\n'


def write_file(path, text):
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    print("written:", path)


write_file(
    "muse_deps/recipes/wxwidgets/patch/android/wx-config-android.patch",
    WX_ANDROID_PATCH,
)
write_file(
    "muse_deps/recipes/wxwidgets/android.cmake",
    "set(DEP_PATCHES_ANDROID patch/android/wx-config-android.patch patch/android/wx-chkconf-android.patch)\n",
)


WX_CHKCONF_PATCH = "--- a/include/wx/android/chkconf.h\t2026-12-20 08:51:33.139086203 +0000\n+++ b/include/wx/android/chkconf.h\t2026-12-20 08:51:33.140277792 +0000\n@@ -15,7 +15,7 @@\n // For Qt under Android, use default configuration procedure as most features\n // should be supported (see documentation for more information)\n \n-#ifndef __WXQT__\n+#if 0\n \n // ----------------------------------------------------------------------------\n // Disable features which don't work (yet) or don't make sense under Android.\n"

write_file(
    "muse_deps/recipes/wxwidgets/patch/android/wx-chkconf-android.patch",
    WX_CHKCONF_PATCH,
)


for recipe in ["sbsms", "sqlite", "twolame"]:
    patch(
        "muse_deps/recipes/%s/build.cmake" % recipe,
        'if(BD_OS STREQUAL "windows")',
        'if(BD_OS STREQUAL "windows" OR BD_OS STREQUAL "android")',
    )

patch(
    "src/appshell/qml/Audacity/AppShell/CMakeLists.txt",
    "elseif(OS_IS_LIN OR OS_IS_FREEBSD)",
    "elseif(OS_IS_LIN OR OS_IS_FREEBSD OR OS_IS_ANDROID)",
)

patch(
    "src/app/CMakeLists.txt",
    'elseif(OS_IS_WASM)\n\nelse()\n    message(FATAL_ERROR "Unsupported Platform: ${CMAKE_HOST_SYSTEM_NAME}")',
    'elseif(OS_IS_WASM)\n\nelseif(OS_IS_ANDROID)\n\nelse()\n    message(FATAL_ERROR "Unsupported Platform: ${CMAKE_HOST_SYSTEM_NAME}")',
)

patch(
    "au3/au3defs.cmake",
    "if(OS_IS_LIN)\n    set(WXPLATFORM_DEFS -D__WXGTK__)",
    "if(OS_IS_LIN OR OS_IS_ANDROID)\n    set(WXPLATFORM_DEFS -D__WXGTK__)",
)
