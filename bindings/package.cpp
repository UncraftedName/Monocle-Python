#include "decls.hpp"

PYBIND11_MODULE(_monocle_portal_cpp, m)
{
    m.def("_generate_chain_impl",
          &mon_bindings::GenerateChain,
          py::arg(MON_PARAM_NAME_CHAIN_PAIR),
          py::arg(MON_PARAM_NAME_CHAIN_ENT),
          py::arg(MON_PARAM_NAME_CHAIN_OPTS));
}
