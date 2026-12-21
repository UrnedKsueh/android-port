#include "public.sdk/source/vst/hosting/module.h"

namespace VST3 {
namespace Hosting {
Module::Ptr Module::create(const std::string& path, std::string& errorDescription)
{
    (void)path;
    errorDescription = "VST3 plugins are not supported on Android";
    return nullptr;
}
}
}
