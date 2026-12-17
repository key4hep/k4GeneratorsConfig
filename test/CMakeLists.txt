# general settings:
set(TEST_ENVIRONMENT "PATH=${PROJECT_BINARY_DIR}/bin:$ENV{PATH}")
set(TEST_TIMEOUT 3500)

# we split the execution into four steps:
set(EXECUTABLE "${PROJECT_SOURCE_DIR}/python/k4GeneratorsConfig.py")

# the generators to be run
set(generatorList Babayaga KKMC Madgraph Pythia Sherpa Whizard )

# Herwig: the datacards are always checked, running it needs a working Herwig (key4hep set up with --lcg)
option(TEST_RUN_HERWIG "run the Herwig datacards in the tests" OFF)
set(datacardOnlyList "")
if(TEST_RUN_HERWIG)
  list(APPEND generatorList Herwig)
else()
  list(APPEND datacardOnlyList Herwig)
endif()

# generate the run list for the dependencies
foreach(generator ${generatorList})
  list(APPEND RunList Run_${generator})
  message(${generator} " appended to the runlist ")
endforeach()

# add the first test: setting up the yaml files
add_test(NAME createGeneratorDatacards COMMAND python3 ${EXECUTABLE} --make --outputDir Run-Cards )
set_tests_properties("createGeneratorDatacards"
  PROPERTIES
  WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
  ENVIRONMENT ${TEST_ENVIRONMENT}
  FIXTURES_SETUP  "processYamls"
)

# add the second test: comparing the yaml files to the reference files
function(check_generator_datacards generator)
  add_test(NAME checkGeneratorDatacards_${generator} COMMAND python3 ${EXECUTABLE} --check  --generator ${generator}  --outputDir Run-Cards )
  set_tests_properties("checkGeneratorDatacards_${generator}"
    PROPERTIES
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    ENVIRONMENT ${TEST_ENVIRONMENT}
    FIXTURES_REQUIRED "processYamls"
    FIXTURES_SETUP  "checkGeneratorDatacards_${generator}"
)
endfunction()

foreach(generator ${generatorList} ${datacardOnlyList})
  check_generator_datacards( ${generator} )
endforeach()

# input handling: nothing of the yaml file or the command line is dropped silently
add_test(NAME inputHandling COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/test_input.py )
add_test(NAME inputValidation COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/test_validate.py )

# Herwig datacard content: process, cuts, ISR/FSR, EW scheme, only existing Herwig interfaces
add_test(NAME herwigDatacards COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/test_herwig.py )
# invariant mass cuts in the Whizard and MadGraph datacards
add_test(NAME massCutDatacards COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/test_mass_cuts.py )
if(TEST_RUN_HERWIG)
  # flavours and cuts in the generated events
  add_test(NAME herwigEvents COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/check_herwig_events.py Run-Cards/Herwig )
  set_tests_properties(herwigEvents
    PROPERTIES
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    DEPENDS Run_Herwig
  )
endif()


# third test running the generators (define the function first then call it
function(add_generator_run name generator)
  add_test(NAME ${name}_${generator} COMMAND python3 ${EXECUTABLE} --generate  --generator ${generator}  --outputDir Run-Cards )
  set_tests_properties(${name}_${generator}
    PROPERTIES
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    ENVIRONMENT ${TEST_ENVIRONMENT}
    TIMEOUT ${TEST_TIMEOUT}
    FIXTURES_REQUIRED "checkGeneratorDatacards_${generator}"
  )
endfunction()

foreach(generator ${generatorList})
  add_generator_run(Run ${generator} )
endforeach()

# third test (after all others have been run: gather the xsections
add_test(NAME xsectionRuns COMMAND python3 ${EXECUTABLE} --summary  --outputDir Run-Cards )
set_tests_properties("xsectionRuns"
    PROPERTIES
      WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
      ENVIRONMENT ${TEST_ENVIRONMENT}
      DEPENDS "${RunList}"
)
