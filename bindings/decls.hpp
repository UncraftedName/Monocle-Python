#pragma once

#include <pybind11/pybind11.h>

#include "teleport_chain/generate.hpp"

#include <format>

namespace py = pybind11;

namespace mon_bindings {

#define MON_PACKAGE_NAME "monocle_portal"

#define MON_PARAM_NAME_CHAIN_PAIR "portal_pair"
#define MON_PARAM_NAME_CHAIN_ENT "entity"
#define MON_PARAM_NAME_CHAIN_OPTS "options"

py::object GenerateChain(const py::object& portal_pair, const py::object& entity, const py::object& options);

void RequireNonNull(py::handle h, std::string_view name);

mon::Vector GetVec3(py::handle h, std::string_view name);

template <typename T>
T GetPrimType(py::handle h, std::string_view name)
{
    RequireNonNull(h, name);
    py::detail::make_caster<T> caster;
    if (caster.load(h, true))
        return py::detail::cast_op<T>(std::move(caster));
    throw py::type_error(std::format("Unexpected type for '{}'", name));
}

} // namespace mon_bindings
