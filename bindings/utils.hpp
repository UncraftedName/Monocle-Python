#pragma once

#include <pybind11/pybind11.h>

#include "teleport_chain/generate.hpp"

#include <format>

namespace mpc {

void RequireNonNull(py::handle h, std::string_view name)
{
    if (h.is_none()) [[unlikely]]
        throw py::value_error(std::format("'{}' should not be null", name));
}

mon::Vector GetVec3(py::handle h, std::string_view name)
{
    RequireNonNull(h, name);
    if (!py::isinstance<py::sequence>(h) || py::len(h) != 3)
        throw py::attribute_error(std::format("'{}' must be float-array-like with length 3", name));

    auto seq = py::reinterpret_borrow<py::sequence>(h);
    mon::Vector ret;

    try {
        for (py::ssize_t i = 0; i < 3; i++)
            ret[i] = py::cast<float>(seq[i]);
    } catch (const py::cast_error&) {
        throw py::type_error(std::format("'{}' must be float-array-like with length 3", name));
    }

    return ret;
}

template <typename T>
T GetPrimType(py::handle h, std::string_view name)
{
    RequireNonNull(h, name);
    py::detail::make_caster<T> caster;
    if (caster.load(h, true))
        return py::detail::cast_op<T>(std::move(caster));
    throw py::type_error(std::format("Unexpected type for '{}'", name));
}

} // namespace mpc
