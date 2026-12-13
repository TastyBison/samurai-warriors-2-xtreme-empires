# samurai_warriors_2_empires - ReXGlue Recompiled Project
#
# SDK boilerplate lives in generated/rexglue.cmake.

cmake_minimum_required(VERSION 3.25)
project(samurai_warriors_2_empires LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(generated/rexglue.cmake)

# Sources
set(SAMURAIWARRIORS2EMPIRES_SOURCES
    src/main.cpp
    src/recomp/SourceFunctionMap.cpp
    src/recomp/RuntimeHooks.cpp
    src/recomp/BattleStatsDiagnostics.cpp
    src/recomp/AdditionalOfficerSlots.cpp
    src/recomp/GraciaSelection.cpp
    src/recomp/NewOfficerWeapons.cpp
    src/recomp/XlRoster.cpp
    src/recomp/XlExtended.cpp
      src/recomp/XlEffects.cpp
    src/recomp/XlAudio.cpp
      src/recomp/XlDialogue.cpp
    src/recomp/XlPortraits.cpp
    src/recomp/XlWeapons.cpp
    src/recomp/XlMoveList.cpp
    src/game/xbox/app/SMusou4Scene.cpp
)

if(WIN32)
    add_executable(samurai_warriors_2_empires WIN32 ${SAMURAIWARRIORS2EMPIRES_SOURCES})
else()
    add_executable(samurai_warriors_2_empires ${SAMURAIWARRIORS2EMPIRES_SOURCES})
endif()

rexglue_setup_target(samurai_warriors_2_empires GPU_PLUGINS xenos)
