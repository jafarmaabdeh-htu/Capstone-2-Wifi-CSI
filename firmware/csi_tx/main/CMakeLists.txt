idf_component_register(SRCS "main.c" INCLUDE_DIRS ".")

# TX ID 1..CSI_NUM_TX (docs/DECISIONS.md D-025) and packet rate (D-028). tools/fw.sh sets them per build:
#   idf.py -D CSI_TX_ID=N -D CSI_TX_RATE_HZ=R -B build-txN-rR ...   (one build folder per ID and rate)
if(NOT DEFINED CSI_TX_ID)
    message(FATAL_ERROR "CSI_TX_ID is not set: build the TX with  tools/fw.sh build tx --id N  (N = 1, 2 or 3)")
endif()
target_compile_definitions(${COMPONENT_LIB} PRIVATE CSI_TX_ID=${CSI_TX_ID})
if(DEFINED CSI_TX_RATE_HZ)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE CSI_TX_RATE_HZ=${CSI_TX_RATE_HZ})
endif()
