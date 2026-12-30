cmake_minimum_required(VERSION 3.16)

project(imgmltplx LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(imgmltplx ImageMultiplexer.cpp stb_image.h stb_image_write.h)
target_compile_definitions(imgmltplx PRIVATE $<$<CONFIG:Debug>:DEBUG>)