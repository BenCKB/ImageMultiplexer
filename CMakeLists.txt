cmake_minimum_required(VERSION 3.16)

project(imgmltplx LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(imgmltplx ImageMultiplexer.cpp stb_image.h stb_image_write.h)

target_compile_definitions(imgmltplx PRIVATE $<$<CONFIG:Debug>:DEBUG>)

include(CTest)
if(BUILD_TESTING)
  find_package(Python3 COMPONENTS Interpreter QUIET)
  if(Python3_FOUND)
    add_test(NAME imgmltplx_integration
      COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_imgmltplx.py $<TARGET_FILE:imgmltplx>)
  endif()
endif()
