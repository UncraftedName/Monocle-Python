#include "config.hpp"

static std::list<std::function<void()>> g_shutdownFns;

void mpc::RegisterShutdown(std::function<void()> f)
{
    g_shutdownFns.emplace_back(std::move(f));
}

// This doesn't get called, maybe ever? Oh well, no harm in keeping it.
static void OnModuleShutdown()
{
    while (!g_shutdownFns.empty()) {
        g_shutdownFns.back()();
        g_shutdownFns.pop_back();
    }
}

PYBIND11_MODULE(_monocle_portal_cpp, m)
{
    m.def("_shutdown", &OnModuleShutdown);
    auto atexit = py::module_::import("atexit");
    atexit.attr("register")(m.attr("_shutdown"));

    m.def("_generate_chain_impl",
          &mpc::GenerateChain,
          py::arg(MON_PARAM_NAME_CHAIN_PAIR),
          py::arg(MON_PARAM_NAME_CHAIN_ENT),
          py::arg(MON_PARAM_NAME_CHAIN_ENTRY_PORTAL),
          py::arg(MON_PARAM_NAME_CHAIN_OPTS));
}
