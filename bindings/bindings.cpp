#include "decls.hpp"

#include <pybind11/pybind11.h>

int add(int a, int b) {
	return a + b;
}

PYBIND11_MODULE(_monocle_portal, m) {
	m.def("add", &add, "Adds two integers");
}
