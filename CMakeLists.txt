cmake_minimum_required(VERSION 3.28)

include(FetchContent)

project(monocle_python LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)

set(MONOCLE_OUTPUT_BIN_DIR "${CMAKE_CURRENT_SOURCE_DIR}/bin/$<CONFIG>")
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${MONOCLE_OUTPUT_BIN_DIR})
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${MONOCLE_OUTPUT_BIN_DIR})
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${MONOCLE_OUTPUT_BIN_DIR})

find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

FetchContent_Declare(
	monocle
	GIT_REPOSITORY https://github.com/UncraftedName/Monocle
	GIT_TAG        9eccd787f6b3bab2b1959f1829674e6718784c63
	EXCLUDE_FROM_ALL
)

FetchContent_MakeAvailable(monocle)

pybind11_add_module(_monocle_portal_cpp
	bindings/chain_impl.cpp
	bindings/package.cpp
	bindings/utils.cpp
)

target_link_libraries(_monocle_portal_cpp PRIVATE monocle_lib)
target_include_directories(_monocle_portal_cpp PRIVATE ${monocle_SOURCE_DIR})

install(TARGETS _monocle_portal_cpp
    LIBRARY DESTINATION monocle_portal
    RUNTIME DESTINATION monocle_portal
)

# python -m pip install -e . -v
# python -m pip install -e . -v -C"cmake.build-type=RelWithDebInfo"
# python -m pip install -e . -v -C"cmake.build-type=Release"
# python -m idlelib
