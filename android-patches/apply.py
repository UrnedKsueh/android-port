import glob
import os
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


def exclude_android_from_q_os_linux():
    roots = ["src", "muse"]
    exts = (".cpp", ".h", ".hpp", ".cc", ".c")
    p_defined = re.compile(
        r"defined\s*\(\s*Q_OS_LINUX\s*\)(?!\s*&&\s*!defined\(Q_OS_ANDROID\))(?!\s*\|\|\s*defined\(Q_OS_ANDROID\))"
    )
    p_ifdef = re.compile(r"#(\s*)ifdef\s+Q_OS_LINUX\b")
    p_ifndef = re.compile(r"#(\s*)ifndef\s+Q_OS_LINUX\b")
    changed = 0
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            if "thirdparty" in dirpath.split(os.sep):
                continue
            for name in filenames:
                if not name.endswith(exts):
                    continue
                path = os.path.join(dirpath, name)
                try:
                    with open(path, encoding="utf-8") as f:
                        s = f.read()
                except UnicodeDecodeError:
                    continue
                if "Q_OS_LINUX" not in s:
                    continue
                n = p_defined.sub("(defined(Q_OS_LINUX) && !defined(Q_OS_ANDROID))", s)
                n = p_ifdef.sub(r"#\1if defined(Q_OS_LINUX) && !defined(Q_OS_ANDROID)", n)
                n = p_ifndef.sub(r"#\1if !defined(Q_OS_LINUX) || defined(Q_OS_ANDROID)", n)
                if n != s:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(n)
                    changed += 1
    print("files excluded from android linux paths:", changed)


exclude_android_from_q_os_linux()

patch(
    "muse/framework/ui/graphicsapiprovider.cpp",
    "#ifdef Q_OS_WASM\nstatic const std::vector<GraphicsApi > ALLOWED_APIS",
    "#ifdef Q_OS_ANDROID\nstatic const std::vector<GraphicsApi > ALLOWED_APIS = {\n    GraphicsApi::OpenGL,\n    GraphicsApi::Software\n};\n#endif\n\n#ifdef Q_OS_WASM\nstatic const std::vector<GraphicsApi > ALLOWED_APIS",
)

patch(
    "thirdparty/vst3/CMakeLists.txt",
    "        ${VST3_SDK_PATH}/public.sdk/source/common/threadchecker_mac.mm\n        )\nendif()",
    "        ${VST3_SDK_PATH}/public.sdk/source/common/threadchecker_mac.mm\n        )\nelseif(OS_IS_ANDROID)\n    set(PLATFORM_SRC\n        ${CMAKE_SOURCE_DIR}/android-patches/vst3_module_android.cpp\n        )\nendif()",
)

patch(
    "src/app/CMakeLists.txt",
    'elseif(OS_IS_ANDROID)\n\nelse()\n    message(FATAL_ERROR "Unsupported Platform',
    'elseif(OS_IS_ANDROID)\n    get_property(_wx_android_libs GLOBAL PROPERTY wxwidgets_INSTALL_LIBRARIES)\n    list(FILTER _wx_android_libs INCLUDE REGEX "[.]so$")\n    set_property(TARGET ${EXECUTABLE_NAME} APPEND PROPERTY QT_ANDROID_EXTRA_LIBS ${_wx_android_libs})\n\nelse()\n    message(FATAL_ERROR "Unsupported Platform',
)

patch(
    "src/app/main.cpp",
    'if (!qEnvironmentVariableIsSet("AU_ALLOW_MULTIPLE_PROCESSES")) {',
    '#ifdef Q_OS_ANDROID\n        constexpr bool singleInstanceSupported = false;\n#else\n        constexpr bool singleInstanceSupported = true;\n#endif\n        if (singleInstanceSupported && !qEnvironmentVariableIsSet("AU_ALLOW_MULTIPLE_PROCESSES")) {',
)


def install_portaudio_aaudio():
    import shutil
    dst = "muse_deps/recipes/portaudio/patch/android"
    os.makedirs(dst, exist_ok=True)
    shutil.copy(
        "android-patches/portaudio-aaudio.patch",
        dst + "/0001-android-aaudio-hostapi.patch",
    )
    write_file(
        "muse_deps/recipes/portaudio/android.cmake",
        "set(DEP_PATCHES_ANDROID patch/android/0001-android-aaudio-hostapi.patch)\n",
    )


install_portaudio_aaudio()

patch(
    "src/app/CMakeLists.txt",
    "set_property(TARGET ${EXECUTABLE_NAME} APPEND PROPERTY QT_ANDROID_EXTRA_LIBS ${_wx_android_libs})",
    "set_property(TARGET ${EXECUTABLE_NAME} APPEND PROPERTY QT_ANDROID_EXTRA_LIBS ${_wx_android_libs})\n    set_property(TARGET ${EXECUTABLE_NAME} PROPERTY QT_ANDROID_PACKAGE_SOURCE_DIR \"${CMAKE_SOURCE_DIR}/android-patches/android-package\")",
)

patch(
    "src/app/main.cpp",
    "#include <QApplication>\n",
    "#include <QApplication>\n#ifdef Q_OS_ANDROID\n#include <QPermissions>\n#endif\n",
)

patch(
    "src/app/main.cpp",
    "    commandLineParser.processBuiltinArgs(*qApplication);\n",
    "    commandLineParser.processBuiltinArgs(*qApplication);\n\n#ifdef Q_OS_ANDROID\n    {\n        QMicrophonePermission microphonePermission;\n        if (qApplication->checkPermission(microphonePermission) == Qt::PermissionStatus::Undetermined) {\n            qApplication->requestPermission(microphonePermission, [](const QPermission&) {});\n        }\n    }\n#endif\n",
)

# Android's native picker returns content:// URIs, which project files cannot be
# written to. Qt's own file dialog returns real paths.
patch(
    "src/app/main.cpp",
    "        QMicrophonePermission microphonePermission;\n",
    "        QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs);\n        QMicrophonePermission microphonePermission;\n",
)

# Full screen: hide the system bars and draw under the camera cutout.
patch(
    "muse/framework/ui/internal/guiapplication.cpp",
    "    window->setVisible(true);\n",
    "#ifdef Q_OS_ANDROID\n    window->showFullScreen();\n#else\n    window->setVisible(true);\n#endif\n",
)

# The padding properties need the unversioned import (added in Qt 6.9).
patch(
    "src/appshell/qml/Audacity/AppShell/AppWindow.qml",
    "import QtQuick.Controls 2.15\n",
    "import QtQuick.Controls\n",
)

patch(
    "src/appshell/qml/Audacity/AppShell/AppWindow.qml",
    "    visible: false\n",
    "    visible: false\n\n    topPadding: 0\n    leftPadding: 0\n    rightPadding: 0\n    bottomPadding: 0\n",
)

# Touch screens report a tap as a hover followed by a click. Submenus opened by
# the hover were closed again by the click.
patch(
    "muse/framework/uicomponents/qml/Muse/UiComponents/internal/StyledMenu.qml",
    """                            if (!byHover) {
                                if (subMenuShowed) {
                                    root.subMenuLoader.close()
                                    return
                                }
                            }
""",
    """                            if (!byHover && subMenuShowed) {
                                return
                            }
""",
)

# Same problem in the menu bar: switch menus on tap only, not on hover.
patch(
    "src/appshell/qml/Audacity/AppShell/platform/AppMenuBar.qml",
    "                        appMenuModel.openMenu(radioButtonDelegate.menuId, true)\n",
    "                        // hover switching disabled on touch screens\n",
)

# Dragging a toolbar by its grip crashes on Android, so hide the grip.
patch(
    "muse/framework/dockwindow/qml/Muse/Dock/DockToolBar.qml",
    "            visible: root.floatable\n",
    "            visible: false\n",
)

# A taller clip title strip, so clips can be grabbed and moved with a finger.
patch(
    "src/projectscene/qml/Audacity/ProjectScene/tracksitemsview/TracksItemsView.qml",
    "        readonly property int headerHeight: 20\n",
    "        readonly property int headerHeight: 32\n",
)


# File dialogs: start in device storage instead of the app's private folder.
def start_file_dialogs_in_device_storage():
    path = "muse/framework/interactive/internal/interactive.cpp"
    patch(
        path,
        "static io::path_t firstPath(const QStringList& paths)\n",
        """static QString startPath(const QString& path)
{
#ifdef Q_OS_ANDROID
    if (path.isEmpty() || path.startsWith("/data/")) {
        const QString storage = QStringLiteral("/storage/emulated/0");
        const QFileInfo info(path);
        // keep a suggested file name, drop a private folder
        if (path.isEmpty() || info.isDir() || info.fileName().isEmpty()) {
            return storage;
        }
        return storage + "/" + info.fileName();
    }
#endif
    return path;
}

static io::path_t firstPath(const QStringList& paths)
""",
    )
    patch(path, "#include <QFileDialog>\n", "#include <QFileDialog>\n#include <QFileInfo>\n")
    old = "QString::fromStdString(title), dir.toQString()"
    with open(path) as f:
        s = f.read()
    if old not in s:
        print("pattern not found:", path)
        sys.exit(1)
    print("dialogs patched:", s.count(old))
    with open(path, "w") as f:
        f.write(s.replace(old, "QString::fromStdString(title), startPath(dir.toQString())"))


start_file_dialogs_in_device_storage()


# Interface scale slider (Preferences > Appearance), applied at the next start.
def install_interface_scale():
    main = "src/app/main.cpp"
    patch(main, "#include <QApplication>\n", "#include <QApplication>\n#include <QDir>\n#include <QSettings>\n")
    patch(
        main,
        "int main(int argc, char** argv)\n{\n",
        """int main(int argc, char** argv)
{
#ifdef Q_OS_ANDROID
    {
        const QSettings scaleSettings(QDir::homePath() + "/ui-scale.ini", QSettings::IniFormat);
        const double scale = qBound(0.6, scaleSettings.value("scale", 1.0).toDouble(), 1.3);
        qputenv("QT_SCALE_FACTOR", QByteArray::number(scale));
    }
#endif
""",
    )

    model = "src/preferences/qml/Audacity/Preferences/appearancepreferencesmodel"
    patch(
        model + ".h",
        "    Q_INVOKABLE void resetAppearancePreferencesToDefault();\n",
        "    Q_INVOKABLE void resetAppearancePreferencesToDefault();\n"
        "    Q_INVOKABLE double uiScale() const;\n"
        "    Q_INVOKABLE void setUiScale(double scale);\n",
    )
    patch(model + ".cpp", '#include "translation.h"\n', '#include "translation.h"\n\n#include <QDir>\n#include <QSettings>\n')
    with open(model + ".cpp", "a") as f:
        f.write("""
double au::appshell::AppearancePreferencesModel::uiScale() const
{
    const QSettings settings(QDir::homePath() + "/ui-scale.ini", QSettings::IniFormat);
    return settings.value("scale", 1.0).toDouble();
}

void au::appshell::AppearancePreferencesModel::setUiScale(double scale)
{
    QSettings settings(QDir::homePath() + "/ui-scale.ini", QSettings::IniFormat);
    settings.setValue("scale", scale);
}
""")

    patch(
        "src/preferences/qml/Audacity/Preferences/AppearancePreferencesPage.qml",
        "        ThemesSection {\n",
        """        Column {
            width: parent.width
            spacing: 8

            StyledTextLabel {
                text: "Interface scale: " + Math.round(scaleSlider.value * 100) + "% (close and reopen Audacity to apply)"
            }

            StyledSlider {
                id: scaleSlider

                width: Math.min(parent.width, 400)
                height: 40
                from: 0.6
                to: 1.3
                stepSize: 0.05
                value: appearanceModel.uiScale()

                onMoved: appearanceModel.setUiScale(value)
            }
        }

        SeparatorLine {}

        ThemesSection {
""",
    )


install_interface_scale()

# The "Customize toolbar" popup was taller than a phone screen.
patch(
    "src/projectscene/qml/Audacity/ProjectScene/toolbars/internal/PlaybackToolBarCustomisePopup.qml",
    "    contentHeight: 600\n",
    "    contentHeight: Math.min(600, ui.rootItem.height - 80)\n",
)


# Submenus as separate windows don't work on Android: show their items inside
# the menu that is already open instead. Reopen the menu to go back.
patch(
    "muse/framework/uicomponents/qml/Muse/UiComponents/internal/StyledMenu.qml",
    "                        onOpenSubMenuRequested: function(byHover) {\n",
    """                        onOpenSubMenuRequested: function(byHover) {
                            if (Qt.platform.os === "android") {
                                if (!byHover && hasSubMenu) {
                                    const items = subMenuItems
                                    Qt.callLater(function() { root.model = items })
                                }
                                return
                            }

""",
)

# Moving clips: a touch has no hover before the press, so the clip title strip
# reports the press itself, and the pointer position is updated on press.
clip = "src/projectscene/qml/Audacity/ProjectScene/tracksitemsview/"
patch(clip + "ClipItem.qml", "    signal requestSelected\n", "    signal headerPressed\n    signal requestSelected\n")
patch(
    clip + "ClipItem.qml",
    "                    root.clipItemMousePositionChanged(e.x, e.y)\n\n                    var currentTime",
    "                    root.clipItemMousePositionChanged(e.x, e.y)\n                    root.headerPressed()\n\n                    var currentTime",
)
patch(
    clip + "TrackClipsContainer.qml",
    "                                onHeaderHoveredChanged: function () {\n",
    "                                onHeaderPressed: function () {\n"
    "                                    root.itemHeaderPressed(itemData.key)\n"
    "                                }\n\n"
    "                                onHeaderHoveredChanged: function () {\n",
)
patch(
    clip + "TracksItemsView.qml",
    "                            onItemHeaderHoveredChanged: function (val) {\n",
    "                            onItemHeaderPressed: function (itemKey) {\n"
    "                                root.hoveredItemKey = itemKey\n"
    "                                prv.itemHeaderPressed = true\n"
    "                                Qt.callLater(() => prv.itemHeaderPressed = false)\n"
    "                            }\n\n"
    "                            onItemHeaderHoveredChanged: function (val) {\n",
)
patch(
    clip + "TracksItemsView.qml",
    "                        itemsMoveController.start(hoveredItemKey)\n",
    "                        timeline.updateCursorPosition(e.x, e.y)\n                        itemsMoveController.start(hoveredItemKey)\n",
)


# ---- Diagnostics -----------------------------------------------------------
# The app's crash handler turns a segfault into exit(), which hides the real
# crash. Leave Android's own handler in place so logcat gets the true backtrace.
patch(
    "src/app/main.cpp",
    "#ifndef MUSE_MODULE_DIAGNOSTICS_CRASHPAD_CLIENT\n    signal(SIGSEGV, crashCallback);",
    "#if !defined(MUSE_MODULE_DIAGNOSTICS_CRASHPAD_CLIENT) && !defined(Q_OS_ANDROID)\n    signal(SIGSEGV, crashCallback);",
)

# Also record who calls exit(), if anything else does.
patch(
    "src/app/main.cpp",
    "static void app_init_qrc()\n",
    """#ifdef Q_OS_ANDROID
#include <android/log.h>
#include <cstdlib>
#include <dlfcn.h>
#include <unwind.h>

static _Unwind_Reason_Code logFrame(struct _Unwind_Context* context, void* arg)
{
    int* index = static_cast<int*>(arg);
    const uintptr_t pc = _Unwind_GetIP(context);
    Dl_info info = {};
    if (pc && dladdr(reinterpret_cast<void*>(pc), &info) && info.dli_fname) {
        __android_log_print(ANDROID_LOG_ERROR, "AudacityExit", "#%02d pc %zx %s %s", *index,
                            static_cast<size_t>(pc - reinterpret_cast<uintptr_t>(info.dli_fbase)),
                            info.dli_fname, info.dli_sname ? info.dli_sname : "");
    }
    return ++(*index) < 60 ? _URC_NO_REASON : _URC_END_OF_STACK;
}

static void logExitStack()
{
    int index = 0;
    __android_log_print(ANDROID_LOG_ERROR, "AudacityExit", "exit() was called from:");
    _Unwind_Backtrace(logFrame, &index);
}
#endif

static void app_init_qrc()
""",
)
patch(
    "src/app/main.cpp",
    "    int code = qApplication->exec();\n",
    """#ifdef Q_OS_ANDROID
    std::atexit(logExitStack);
#endif

    int code = qApplication->exec();

#ifdef Q_OS_ANDROID
    __android_log_print(ANDROID_LOG_ERROR, "AudacityExit", "event loop ended, code %d", code);
#endif
""",
)

# The app's own log goes to a private file. Copy it to logcat too.
patch(
    "muse/framework/global/globalmodule.cpp",
    '#include "globalmodule.h"\n',
    """#include "globalmodule.h"

#ifdef Q_OS_ANDROID
#include <android/log.h>
#include "logger.h"

namespace {
class AndroidLogDest : public muse::logger::LogDest
{
public:
    AndroidLogDest()
        : muse::logger::LogDest(muse::logger::LogLayout("${type|5} | ${tag|15} | ${message}")) {}

    std::string name() const override { return "AndroidLogDest"; }

    void write(const muse::logger::LogMsg& logMsg) override
    {
        __android_log_write(ANDROID_LOG_INFO, "AudacityApp", m_layout.output(logMsg).c_str());
    }
};
}
#endif
""",
)
patch(
    "muse/framework/global/globalmodule.cpp",
    "    logger->clearDests();\n",
    "    logger->clearDests();\n#ifdef Q_OS_ANDROID\n    logger->addDest(new AndroidLogDest());\n#endif\n",
)
with open("muse/framework/global/CMakeLists.txt", "a") as f:
    f.write("\nif (ANDROID)\n    target_link_libraries(muse_global PRIVATE log)\nendif()\n")

# Adding an effect crashed: the list item can be created before it has an effect,
# and the null pointer was then dereferenced.
patch(
    "src/projectscene/view/trackspanel/realtimeeffectlistitemmenumodel.cpp",
    "        m_effectState = reinterpret_cast<RealtimeEffectState*>(state.toLongLong())->shared_from_this();\n",
    """        auto* pointer = reinterpret_cast<RealtimeEffectState*>(state.toLongLong());
        if (pointer) {
            m_effectState = pointer->shared_from_this();
        } else {
            m_effectState.reset();
        }
""",
)

# Moving clips by touch: the main mouse area never receives a press that lands
# on a clip title. Follow the finger with a passive handler instead, which also
# survives the clip being recreated on another track.
patch(
    clip + "TracksItemsView.qml",
    "                                prv.itemHeaderPressed = true\n                                Qt.callLater(",
    "                                prv.itemHeaderPressed = true\n"
    "                                prv.touchDragKey = itemKey\n"
    "                                Qt.callLater(",
)
patch(
    clip + "TracksItemsView.qml",
    "        property bool itemHeaderPressed: false\n",
    "        property bool itemHeaderPressed: false\n        property var touchDragKey: null\n",
)
patch(
    clip + "TracksItemsView.qml",
    """        MouseArea {
            id: mainMouseArea
""",
    """        Item {
            anchors.fill: parent
            z: 1000
            visible: Qt.platform.os === "android"

            PointHandler {
                id: touchDrag
                target: null

                property bool moving: false

                onPointChanged: {
                    if (!active || prv.touchDragKey === null || splitToolController.active) {
                        return
                    }

                    const pos = point.position
                    if (!moving) {
                        const start = point.pressPosition
                        if (Math.abs(pos.x - start.x) <= 8 && Math.abs(pos.y - start.y) <= 8) {
                            return
                        }
                        timeline.updateCursorPosition(start.x, start.y)
                        itemsMoveController.start(prv.touchDragKey)
                        moving = itemsMoveController.active
                        if (!moving) {
                            return
                        }
                    }

                    timeline.updateCursorPosition(pos.x, pos.y)
                    tracksItemsView.mouseMoveActive = true
                    itemsMoveController.update()
                    tracksItemsView.startAutoScroll()
                }

                onActiveChanged: {
                    if (active) {
                        return
                    }
                    prv.touchDragKey = null
                    if (!moving) {
                        return
                    }
                    moving = false
                    if (itemsMoveController.active) {
                        root.hoveredItemKey = itemsMoveController.finish()
                    }
                    tracksItemsView.mouseMoveActive = false
                    tracksItemsView.stopAutoScroll()
                }
            }
        }

        MouseArea {
            id: mainMouseArea
""",
)


# Opening a second window (the effect settings) aborted with "Failed to acquire
# deadlock protector for eglSurface()": several render threads ask Android for
# surfaces at once. Draw every window from the one GUI thread instead.
patch(
    "src/app/main.cpp",
    '        qputenv("QT_SCALE_FACTOR", QByteArray::number(scale));\n',
    '        qputenv("QT_SCALE_FACTOR", QByteArray::number(scale));\n        qputenv("QSG_RENDER_LOOP", "basic");\n',
)


# "Remove effect" (and replacing an effect) did nothing: the menu never got the
# effect after first being created without one. Hand it over again on each tap.
patch(
    "src/projectscene/qml/Audacity/ProjectScene/trackspanel/RealtimeEffectListItem.qml",
    "                menuModel.load()\n                effectMenuLoader.toggleOpened(menuModel)\n",
    """                if (root.item) {
                    menuModel.isMasterTrack = root.item.isMasterEffect
                    menuModel.effectState = root.item.effectState()
                }
                menuModel.load()
                effectMenuLoader.toggleOpened(menuModel)
""",
)

# Android draws no title bar, so the effect window needs its own close button.
viewer = "src/effects/effects_base/qml/Audacity/Effects/RealtimeEffectViewerDialog.qml"
patch(
    viewer,
    "                        anchors.leftMargin: headerBar.spacing\n                        anchors.right: parent.right\n",
    "                        anchors.leftMargin: headerBar.spacing\n                        anchors.right: closeButton.left\n                        anchors.rightMargin: headerBar.spacing\n",
)
patch(
    viewer,
    """                    BypassEffectButton {
                        id: bypassBtn
""",
    """                    FlatButton {
                        id: closeButton

                        anchors.right: parent.right
                        width: presetsBar.implicitHeight
                        height: presetsBar.implicitHeight

                        icon: IconCode.CLOSE_X_ROUNDED
                        onClicked: root.hide()
                    }

                    BypassEffectButton {
                        id: bypassBtn
""",
)
# A Row ignores anchors, so use a plain Item to put the close button on the right.
patch(
    viewer,
    """                Row {
                    id: headerBar
                    spacing: 4
""",
    """                Item {
                    id: headerBar
                    readonly property int spacing: 4
""",
)


# Ask for "All files access" (needed to see project files), and make Back close
# the open window, or send the app to the background, instead of quitting.
def install_file_access_and_back():
    path = "src/app/main.cpp"
    patch(
        path,
        "#include <QPermissions>\n",
        "#include <QPermissions>\n#include <QJniObject>\n#include <QKeyEvent>\n#include <QTimer>\n#include <QWindow>\n",
    )
    patch(
        path,
        "static void app_init_qrc()\n",
        r'''#ifdef Q_OS_ANDROID
static void requestAllFilesAccess()
{
    if (QNativeInterface::QAndroidApplication::sdkVersion() < 30
        || QJniObject::callStaticMethod<jboolean>("android/os/Environment", "isExternalStorageManager")) {
        return;
    }

    QJniObject context = QNativeInterface::QAndroidApplication::context();
    const QString package = context.callObjectMethod("getPackageName", "()Ljava/lang/String;").toString();
    const QJniObject action = QJniObject::fromString("android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION");
    const QJniObject uri = QJniObject::callStaticObjectMethod("android/net/Uri", "parse",
                                                              "(Ljava/lang/String;)Landroid/net/Uri;",
                                                              QJniObject::fromString("package:" + package).object<jstring>());
    QJniObject intent("android/content/Intent", "(Ljava/lang/String;Landroid/net/Uri;)V",
                      action.object<jstring>(), uri.object());
    intent.callObjectMethod("addFlags", "(I)Landroid/content/Intent;", jint(0x10000000)); // new task
    context.callMethod<void>("startActivity", "(Landroid/content/Intent;)V", intent.object());
}

class AndroidBackFilter : public QObject
{
public:
    using QObject::QObject;

    bool eventFilter(QObject* watched, QEvent* event) override
    {
        if ((event->type() != QEvent::KeyPress && event->type() != QEvent::KeyRelease)
            || static_cast<QKeyEvent*>(event)->key() != Qt::Key_Back) {
            return QObject::eventFilter(watched, event);
        }

        if (event->type() == QEvent::KeyRelease) {
            handleBack();
        }
        event->accept();
        return true;
    }

private:
    static void handleBack()
    {
        QWindowList windows;
        for (QWindow* window : QGuiApplication::topLevelWindows()) {
            if (window->isVisible()) {
                windows.append(window);
            }
        }

        // The main window is the biggest one; anything else is on top of it.
        QWindow* main = nullptr;
        for (QWindow* window : windows) {
            const bool bigger = !main || window->width() * window->height() > main->width() * main->height();
            if (bigger) {
                main = window;
            }
        }

        if (windows.size() > 1) {
            QWindow* target = QGuiApplication::focusWindow();
            while (target && target->parent()) {
                target = target->parent();
            }
            if (!target || target == main || !windows.contains(target)) {
                for (QWindow* window : windows) {
                    if (window != main) {
                        target = window;
                        break;
                    }
                }
            }
            target->close();
            return;
        }

        QJniObject activity = QNativeInterface::QAndroidApplication::context();
        activity.callMethod<jboolean>("moveTaskToBack", "(Z)Z", jboolean(true));
    }
};
#endif

static void app_init_qrc()
''',
    )
    patch(
        path,
        """        if (qApplication->checkPermission(microphonePermission) == Qt::PermissionStatus::Undetermined) {
            qApplication->requestPermission(microphonePermission, [](const QPermission&) {});
        }
""",
        """        qApplication->installEventFilter(new AndroidBackFilter(qApplication));
        // one system screen at a time: microphone first, then file access
        auto askForFiles = [qApplication]() {
            QTimer::singleShot(3000, qApplication, requestAllFilesAccess);
        };
        if (qApplication->checkPermission(microphonePermission) == Qt::PermissionStatus::Undetermined) {
            qApplication->requestPermission(microphonePermission, [askForFiles](const QPermission&) { askForFiles(); });
        } else {
            askForFiles();
        }
""",
    )


install_file_access_and_back()


# The real cause of "Remove effect" doing nothing: Android puts a tag in the top
# byte of heap pointers, so the address does not fit a signed 64-bit number.
# toLongLong() then returns 0 and the menu loses its effect.
patch(
    "src/projectscene/view/trackspanel/realtimeeffectlistitemmenumodel.cpp",
    "state.toLongLong()",
    "state.toULongLong()",
)


# Toolbar layouts (Classic, Music, Modern) failed to load: their files are
# installed beside the program on desktop and were never put into the APK.
# Embed them, and unpack a writable copy on first use.
for name in ("Classic", "Music", "Modern"):
    patch(
        "src/app/app.qrc",
        "        <file>configs/workspaces.cfg</file>\n",
        "        <file>configs/workspaces.cfg</file>\n"
        f'        <file alias="workspaces/{name}.mws">../../share/workspaces/{name}.mws</file>\n',
    )

workspaces = "muse/framework/workspace/internal/workspaceconfiguration.cpp"
patch(
    workspaces,
    '#include "settings.h"\n',
    '#include "settings.h"\n\n#include <QDir>\n#include <QFile>\n#include <QStandardPaths>\n',
)
patch(
    workspaces,
    '        result.emplace_back(appDir + "/workspaces/" + builtinWorkspaceFileVal.toString());\n',
    """#ifdef Q_OS_ANDROID
        const QString name = QString::fromStdString(builtinWorkspaceFileVal.toString());
        const QString dir = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation) + "/builtin-workspaces";
        const QString target = dir + "/" + name;
        if (!QFile::exists(target)) {
            QDir().mkpath(dir);
            if (QFile::copy(":/workspaces/" + name, target)) {
                QFile::setPermissions(target, QFileDevice::ReadOwner | QFileDevice::WriteOwner);
            }
        }
        result.emplace_back(target);
#else
        result.emplace_back(appDir + "/workspaces/" + builtinWorkspaceFileVal.toString());
#endif
""",
)


# FFmpeg (M4A, WMA, ...): put the libraries built by ffmpeg-android.sh in the APK.
patch(
    "src/app/CMakeLists.txt",
    "APPEND PROPERTY QT_ANDROID_EXTRA_LIBS ${_wx_android_libs})\n",
    """APPEND PROPERTY QT_ANDROID_EXTRA_LIBS ${_wx_android_libs})
    foreach(_ffmpeg_lib avutil swresample avcodec avformat)
        set(_ffmpeg_so "$ENV{FFMPEG_ANDROID_DIR}/lib/lib${_ffmpeg_lib}.so")
        if(NOT EXISTS "${_ffmpeg_so}")
            message(FATAL_ERROR "FFmpeg library missing: ${_ffmpeg_so}")
        endif()
        set_property(TARGET ${EXECUTABLE_NAME} APPEND PROPERTY QT_ANDROID_EXTRA_LIBS "${_ffmpeg_so}")
    endforeach()
""",
)

# Libraries inside an APK cannot carry a version suffix, so also look for the
# plain name.
patch(
    "au3/modules/import-export/mod-ffmpeg/lib-ffmpeg-support/FFmpegFunctions.cpp",
    """#elif defined(__OpenBSD__)
        wxString::Format("libavformat.so"),""",
    """#elif defined(__OpenBSD__) || defined(__ANDROID__)
        wxString::Format("libavformat.so"),""",
)


# Buttons stayed grey after switching menus quickly: a finger never "leaves" a
# button the way a mouse does, so don't track hover on touch screens.
ui = "muse/framework/uicomponents/qml/Muse/UiComponents/"
patch(
    ui + "FlatButton.qml",
    "        hoverEnabled: true\n",
    '        hoverEnabled: Qt.platform.os !== "android"\n',
)

# A menu that was reopened while its old close was still pending got destroyed
# afterwards. Keep it if it is open again.
patch(
    ui + "StyledMenuLoader.qml",
    "        function unloadMenu(force) {\n",
    """        function unloadMenu(force) {
            if (Qt.platform.os === "android" && !force && loader.menu && loader.menu.isOpened) {
                return
            }

""",
)


# Temporary trace for the stuck menu bar (search the log for MENUDBG).
bar = "src/appshell/qml/Audacity/AppShell/platform/AppMenuBar.qml"
patch(
    bar,
    """                onClicked: {
                    appMenuModel.openMenu(radioButtonDelegate.menuId, false)
""",
    """                onClicked: {
                    console.warn("MENUDBG tap", radioButtonDelegate.menuId, "loaderActive", menuLoader.isMenuOpened,
                                 "shown", menuLoader.menu ? menuLoader.menu.isOpened : "none", "current", menuLoader.menuId)
                    appMenuModel.openMenu(radioButtonDelegate.menuId, false)
""",
)
patch(
    bar,
    "            appMenuModel.openedMenuId = menuLoader.menuId\n",
    """            console.warn("MENUDBG opened", menuLoader.menuId, "shown", menuLoader.menu ? menuLoader.menu.isOpened : "none")
            appMenuModel.openedMenuId = menuLoader.menuId
""",
)
patch(
    bar,
    '            appMenuModel.openedMenuId = ""\n',
    """            console.warn("MENUDBG closed", menuLoader.menuId)
            appMenuModel.openedMenuId = ""
""",
)
