# Attach GCC gcov or Clang source-based coverage flags to an INTERFACE target.

function(target_enable_coverage target_name)
    option(ENABLE_COVERAGE "Enable code coverage instrumentation" OFF)

    if(NOT ENABLE_COVERAGE)
        return()
    endif()

    target_compile_options(
        ${target_name}
        INTERFACE
            $<$<C_COMPILER_ID:GNU>:-O0>
            $<$<C_COMPILER_ID:GNU>:-g>
            $<$<C_COMPILER_ID:GNU>:--coverage>
            $<$<C_COMPILER_ID:Clang>:-O0>
            $<$<C_COMPILER_ID:Clang>:-g>
            $<$<C_COMPILER_ID:Clang>:-fprofile-instr-generate>
            $<$<C_COMPILER_ID:Clang>:-fcoverage-mapping>
    )
    target_link_options(
        ${target_name}
        INTERFACE
            $<$<C_COMPILER_ID:GNU>:--coverage>
            $<$<C_COMPILER_ID:Clang>:-fprofile-instr-generate>
    )
endfunction()
