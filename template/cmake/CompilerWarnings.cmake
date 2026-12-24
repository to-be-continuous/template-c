# Attach strict GCC and Clang compiler warnings to an INTERFACE target.

function(target_set_strict_warnings target_name)
    option(ENABLE_WERROR "Treat compiler warnings as errors" ON)
    option(ENABLE_GCC_ANALYZER "Enable GCC interprocedural -fanalyzer" OFF)

    set(COMMON_WARNINGS
        -Wall
        -Wextra
        -Wpedantic
        -Wshadow
        -Wconversion
        -Wsign-conversion
        -Wdouble-promotion
        -Wformat=2
        -Werror=format-security
        -Wstrict-prototypes
        -Wold-style-definition
        -Wmissing-prototypes
        -Wnull-dereference
        -Wundef
        -Wvla
        -Wcast-qual
        -Wwrite-strings
        -Wimplicit-fallthrough
        -Wswitch-enum
        -Wuninitialized
        -Werror=date-time
    )

    set(GCC_ONLY_WARNINGS
        -Wcast-align=strict
        -Wduplicated-cond
        -Wduplicated-branches
        -Wlogical-op
        -Wformat-overflow=2
        -Wformat-truncation=2
        -Wtrampolines
    )

    set(CLANG_ONLY_WARNINGS
        -Wcast-align
        -Wshorten-64-to-32
        -Wcomma
        -Wconditional-uninitialized
        -Wthread-safety
    )

    if(ENABLE_WERROR)
        list(APPEND COMMON_WARNINGS -Werror)
    endif()

    if(ENABLE_GCC_ANALYZER)
        list(APPEND GCC_ONLY_WARNINGS -fanalyzer)
    endif()

    target_compile_options(
        ${target_name}
        INTERFACE
            $<$<C_COMPILER_ID:GNU>:${COMMON_WARNINGS}>
            $<$<C_COMPILER_ID:GNU>:${GCC_ONLY_WARNINGS}>
            $<$<C_COMPILER_ID:Clang>:${COMMON_WARNINGS}>
            $<$<C_COMPILER_ID:Clang>:${CLANG_ONLY_WARNINGS}>
    )
endfunction()
