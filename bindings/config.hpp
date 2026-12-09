#pragma once

#include <pybind11/pybind11.h>

#include <functional>

namespace py = pybind11;

#define MON_PACKAGE_NAME "monocle_portal"

#define MON_PARAM_NAME_CHAIN_PAIR "portal_pair"
#define MON_PARAM_NAME_CHAIN_ENT "entity"
#define MON_PARAM_NAME_CHAIN_ENTRY_PORTAL "entry_portal"
#define MON_PARAM_NAME_CHAIN_OPTS "options"

#define MON_PY_ENT_PLAYER_CLASS "PlayerEntity"
#define MON_PY_ENT_BALL_CLASS "BallEntity"

#define MON_BLUE_PORTAL 1
#define MON_ORANGE_PORTAL 2

namespace mpc {

py::object GenerateChain(const py::object& portal_pair,
                         const py::object& entity,
                         const py::object& entry_portal,
                         const py::object& options);

// add anything here that needs to be cleaned up (e.g. leftover global handles)
void RegisterShutdown(std::function<void()> f);

} // namespace mpc
