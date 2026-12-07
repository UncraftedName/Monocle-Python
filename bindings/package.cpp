#include "decls.hpp"

PYBIND11_MODULE(_monocle_portal, m)
{
    auto portal_pair_t = m.attr("PortalPair");

    m.def("_generate_chain_impl",
          &mon_bindings::GenerateChain,
          py::arg("portal_pair"),
          py::arg("entity"),
          py::arg("options"));
}
