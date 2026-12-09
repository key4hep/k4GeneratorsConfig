
project(Proc_P2_2 LANGUAGES C CXX)
cmake_minimum_required(VERSION 3.11.0)
find_package(SHERPA-MC PATHS /Users/alanprice/software/sherpa-worktree/rel-3-0-x/build/share/SHERPA-MC REQUIRED)
include("GNUInstallDirs")
set(libProc_P2_2_la_SOURCES  ./2_2__em__ep__mum__mup__O0_2/V.C ./2_2__em__ep__mum__mup__O0_2/V_Z.C )
add_library( Proc_P2_2 SHARED ${libProc_P2_2_la_SOURCES})
amegic_handle_shared_library(Proc_P2_2)
set(CMAKE_INSTALL_PREFIX ${PROJECT_SOURCE_DIR}/../)
install(TARGETS Proc_P2_2 DESTINATION ${CMAKE_INSTALL_PREFIX}/${CMAKE_INSTALL_LIBDIR})

add_subdirectory(./fsrchannels2)
