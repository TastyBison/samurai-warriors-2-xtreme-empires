#include <rex/runtime.h>
#include <rex/kernel/init.h>
#include <rex/system/kernel_state.h>
#include <rex/system/user_module.h>
#include <rex/system/xex_module.h>
#include <rex/system/interfaces/graphics.h>
#include <rex/system/interfaces/audio.h>
#include <rex/system/interfaces/input.h>
#include <rex/logging.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <windows.h>

// Decode local executable sections for static analysis only. Never launch a
// guest module, create a game window, or attach to a running game.
int main(int argc, char** argv) {
  if (argc != 4) return 2;
  SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
  rex::InitLoggingEarly();
  rex::LogConfig log_config;
  log_config.log_to_console = true;
  rex::InitLogging(log_config);
  std::cerr << "Offline tool: create runtime\n";
  rex::Runtime runtime(argv[1]);
  rex::RuntimeConfig config;
  config.kernel_init = rex::kernel::InitializeKernel;
  config.tool_mode = true;
  std::cerr << "Offline tool: setup analysis runtime\n";
  if (runtime.Setup(std::move(config)) != 0) return 3;
  std::cerr << "Offline tool: decode file\n";
  if (runtime.LoadXexImage(std::string("game:\\") + argv[2]) != 0) return 4;
  auto module = runtime.kernel_state()->GetExecutableModule();
  std::filesystem::create_directories(argv[3]);
  for (const auto& section : module->xex_module()->binary_sections()) {
    if (!section.host_data || !section.virtual_size) continue;
    auto filename = fmt::format("{:08X}_{}.bin", section.virtual_address, section.name);
    std::ofstream output(std::filesystem::path(argv[3]) / filename, std::ios::binary);
    output.write(reinterpret_cast<const char*>(section.host_data), section.virtual_size);
    std::cout << filename << " " << section.virtual_size << "\n";
  }
  runtime.Shutdown();
}
