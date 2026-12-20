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
