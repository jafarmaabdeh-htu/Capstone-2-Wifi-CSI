idf_component_register(SRCS "main.c" INCLUDE_DIRS ".")

# Load-test build (D-028): tools/fw.sh flash rx <port> --loadtest passes -D CSI_LOADTEST=1.
# The RX then sends synthetic CSI records at stepped rates instead of real ones.
if(DEFINED CSI_LOADTEST AND CSI_LOADTEST)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE CSI_LOADTEST=1)
endif()
