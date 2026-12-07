#pragma once

#include <pybind11/pybind11.h>

namespace py = pybind11;

namespace mon_bindings {

#define MON_PACKAGE_NAME "monocle_portal"

py::object GenerateChain(const py::object& portal_pair, const py::object& entity, const py::object& options);

void RequireNonNull(const py::object& o, std::string_view name);

} // namespace mon_bindings
