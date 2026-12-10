#pragma once

#include <pybind11/pybind11.h>

#include <functional>

namespace py = pybind11;

#define MPC_MODULE_NAME "monocle_portal"

#define MPC_PARAM_NAME_PORTAL_PAIR "portal_pair"
#define MPC_PARAM_NAME_ENT "entity"
#define MPC_PARAM_NAME_ENTRY_PORTAL "entry_portal"
#define MPC_PARAM_NAME_OPTS "options"
#define MPC_PARAM_NAME_CUSTOM_RECORD_FLAGS "custom_record_flags"

#define MPC_PY_ENT_PLAYER_CLASS "PlayerEntity"
#define MPC_PY_ENT_BALL_CLASS "BallEntity"
#define MPC_PY_PLANE_DIFF_CLASS "PointToPortalUlpDist"

#define MPC_BLUE_PORTAL 1
#define MPC_ORANGE_PORTAL 2

#define MPC_CUSTOM_RECORD_FLAG_MINI (1 << 0)
#define MPC_CUSTOM_RECORD_FLAG_FLOWCHART (1 << 1)
#define MPC_CUSTOM_RECORD_FLAG_PRECISION_CSV (1 << 2)

namespace mpc {

py::object GenerateChain(const py::object& portal_pair,
                         const py::object& entity,
                         const py::object& options,
                         const py::object& entry_portal,
                         const py::object& custom_record_flags);

// add anything here that needs to be cleaned up (e.g. leftover global handles)
void RegisterShutdown(std::function<void()> f);

} // namespace mpc
