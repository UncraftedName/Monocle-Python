#include "decls.hpp"

#include <format>

namespace mon_bindings {

void RequireNonNull(const py::object& o, std::string_view name)
{
    if (o.is_none()) [[unlikely]]
        throw py::value_error(std::format("'{}' should not be null", name));
}

} // namespace mon_bindings
