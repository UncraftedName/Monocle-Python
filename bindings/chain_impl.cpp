#include "decls.hpp"

namespace mon_bindings {

py::object GenerateChain(const py::object& portal_pair, const py::object& entity, const py::object& options)
{
    RequireNonNull(portal_pair, "portal_pair");
    RequireNonNull(entity, "entity");
    RequireNonNull(options, "options");

    const auto blue = portal_pair.attr("blue");
    const auto orange = portal_pair.attr("orange");

	RequireNonNull(blue, "portal_pair.blue");
    RequireNonNull(orange, "portal_pair.orange");

    return py::none{};

    // missing attributes produce attribute error
    // bad types give type error
    // bad array shapes give value error
}

} // namespace mon_bindings
