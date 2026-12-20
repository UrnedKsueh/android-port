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


patch(
    "muse/buildscripts/cmake/GetPlatformInfo.cmake",
    'elseif(${CMAKE_HOST_SYSTEM_NAME} MATCHES "Windows")',
    'elseif(CMAKE_SYSTEM_NAME STREQUAL "Android")\n'
    "    set(OS_IS_ANDROID 1)\n"
    'elseif(${CMAKE_HOST_SYSTEM_NAME} MATCHES "Windows")',
)


patch(
    "muse_deps/recipes/expat/spec.cmake",
    "-DEXPAT_SHARED_LIBS=ON",
    "-DEXPAT_SHARED_LIBS=OFF",
)
