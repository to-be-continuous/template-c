# Attach ASan, UBSan, TSan, and libFuzzer instrumentation to an INTERFACE target.

function(target_enable_sanitizers target_name)
    option(ENABLE_ASAN "Enable AddressSanitizer and LeakSanitizer" OFF)
    option(ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer" OFF)
    option(ENABLE_TSAN "Enable ThreadSanitizer" OFF)
    option(ENABLE_FUZZING "Enable libFuzzer instrumentation" OFF)

    if(ENABLE_TSAN AND (ENABLE_ASAN OR ENABLE_FUZZING))
        message(
            FATAL_ERROR
            "ENABLE_TSAN cannot be combined with ENABLE_ASAN or ENABLE_FUZZING."
        )
    endif()

    set(SANITIZERS "")
    if(ENABLE_ASAN)
        list(APPEND SANITIZERS address)
    endif()
    if(ENABLE_UBSAN)
        list(APPEND SANITIZERS undefined)
    endif()
    if(ENABLE_TSAN)
        list(APPEND SANITIZERS thread)
    endif()
    if(ENABLE_FUZZING)
        list(APPEND SANITIZERS fuzzer-no-link)
    endif()

    if(NOT SANITIZERS)
        return()
    endif()

    list(JOIN SANITIZERS "," SANITIZER_LIST)
    set(SAN_COMPILE_FLAGS
        "-fsanitize=${SANITIZER_LIST}"
        -fno-omit-frame-pointer
        -fno-optimize-sibling-calls
    )
    set(SAN_LINK_FLAGS "-fsanitize=${SANITIZER_LIST}")

    if(ENABLE_UBSAN)
        list(APPEND SAN_COMPILE_FLAGS -fno-sanitize-recover=all)
    endif()

    target_compile_options(${target_name} INTERFACE ${SAN_COMPILE_FLAGS})
    target_link_options(${target_name} INTERFACE ${SAN_LINK_FLAGS})
endfunction()
