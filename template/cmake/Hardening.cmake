# Apply OpenSSF compiler/linker hardening flags and reproducible prefix maps.

function(target_enable_hardening target_name is_executable)
    option(ENABLE_HARDENING "Enable OpenSSF release hardening flags" OFF)

    target_compile_options(
        ${target_name}
        INTERFACE
            "-ffile-prefix-map=${CMAKE_SOURCE_DIR}=."
            "-ffile-prefix-map=${CMAKE_BINARY_DIR}=build"
    )

    if(NOT ENABLE_HARDENING)
        return()
    endif()

    set(HARDEN_COMPILE_FLAGS
        -O2
        -U_FORTIFY_SOURCE
        -D_FORTIFY_SOURCE=3
        -fstrict-flex-arrays=3
        -ftrivial-auto-var-init=zero
        -fstack-protector-strong
        -fstack-clash-protection
        -fno-delete-null-pointer-checks
        -fno-strict-overflow
    )

    if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|AMD64")
        list(APPEND HARDEN_COMPILE_FLAGS -fcf-protection=full)
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
        list(APPEND HARDEN_COMPILE_FLAGS -mbranch-protection=standard)
    endif()

    set(HARDEN_LINK_FLAGS
        -Wl,-z,relro
        -Wl,-z,now
        -Wl,-z,noexecstack
        -Wl,--as-needed
        -Wl,--no-copy-dt-needed-entries
    )

    if(is_executable)
        list(APPEND HARDEN_COMPILE_FLAGS -fPIE)
        list(APPEND HARDEN_LINK_FLAGS -pie -Wl,-z,nodlopen)
    endif()

    target_compile_options(${target_name} INTERFACE ${HARDEN_COMPILE_FLAGS})
    target_link_options(${target_name} INTERFACE ${HARDEN_LINK_FLAGS})
endfunction()
