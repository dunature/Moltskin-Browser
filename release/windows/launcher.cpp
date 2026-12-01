// Moltskin.exe - Windows launcher for the packaged control panel.
//
// Double-clicking this file starts the bundled portable Python, which serves
// the local API and opens the Chromium app window for the control panel. It is
// the Windows equivalent of the macOS Moltskin.app entry point.
//
// Build (from a Developer Command Prompt):
//   cl /nologo /O2 /EHsc /DUNICODE /D_UNICODE launcher.cpp /link /SUBSYSTEM:WINDOWS
//
// The resulting Moltskin.exe expects this portable layout next to itself:
//   Chromium\chrome.exe
//   python\pythonw.exe
//   chromium\open_panel.py
//   moltskin\ platforms\ web\

#include <windows.h>

#include <string>

namespace {

std::wstring DirectoryOf(const std::wstring& path) {
  const size_t slash = path.find_last_of(L"\\/");
  return slash == std::wstring::npos ? L"." : path.substr(0, slash);
}

bool FileExists(const std::wstring& path) {
  const DWORD attributes = GetFileAttributesW(path.c_str());
  return attributes != INVALID_FILE_ATTRIBUTES &&
         (attributes & FILE_ATTRIBUTE_DIRECTORY) == 0;
}

void SetDefaultEnv(const wchar_t* name, const std::wstring& value) {
  if (GetEnvironmentVariableW(name, nullptr, 0) == 0) {
    SetEnvironmentVariableW(name, value.c_str());
  }
}

void Fail(const std::wstring& message) {
  MessageBoxW(nullptr, message.c_str(), L"Moltskin", MB_OK | MB_ICONERROR);
}

// Chromium's AppContainer sandbox needs read/execute access to Browser\, but a
// portable folder extracted from a ZIP only grants the current user. Chrome's
// installer adds this ACE itself; do the same on first launch. Failure is not
// fatal (the folder may be read-only or already granted).
void GrantSandboxAccess(const std::wstring& root) {
  wchar_t system_dir[MAX_PATH] = {};
  if (GetSystemDirectoryW(system_dir, MAX_PATH) == 0) {
    return;
  }
  const std::wstring icacls = std::wstring(system_dir) + L"\\icacls.exe";
  std::wstring command = L"\"" + icacls + L"\" \"" + root +
                         L"\\Browser\" /grant *S-1-15-2-1:(OI)(CI)RX /T /Q";
  STARTUPINFOW startup = {};
  startup.cb = sizeof(startup);
  startup.dwFlags = STARTF_USESHOWWINDOW;
  startup.wShowWindow = SW_HIDE;
  PROCESS_INFORMATION process = {};
  if (!CreateProcessW(icacls.c_str(), &command[0], nullptr, nullptr, FALSE,
                      CREATE_NO_WINDOW, nullptr, nullptr, &startup, &process)) {
    return;
  }
  WaitForSingleObject(process.hProcess, 30000);
  CloseHandle(process.hThread);
  CloseHandle(process.hProcess);
}

}  // namespace

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR, int) {
  wchar_t module_path[MAX_PATH * 4] = {};
  const DWORD length = GetModuleFileNameW(nullptr, module_path, ARRAYSIZE(module_path));
  if (length == 0 || length == ARRAYSIZE(module_path)) {
    Fail(L"Cannot locate Moltskin.exe. Move the whole folder, not just the executable.");
    return 1;
  }

  const std::wstring root = DirectoryOf(module_path);
  if (!SetCurrentDirectoryW(root.c_str())) {
    Fail(L"Cannot enter the Moltskin folder.");
    return 1;
  }

  const std::wstring chromium = root + L"\\Browser\\chrome.exe";
  const std::wstring pythonw = root + L"\\python\\pythonw.exe";
  const std::wstring script = root + L"\\chromium\\open_panel.py";

  if (!FileExists(chromium)) {
    Fail(L"Browser\\chrome.exe is missing. Extract the complete Moltskin archive.");
    return 1;
  }
  if (!FileExists(script)) {
    Fail(L"chromium\\open_panel.py is missing. Extract the complete Moltskin archive.");
    return 1;
  }
  if (!FileExists(pythonw)) {
    Fail(L"python\\pythonw.exe is missing. Extract the complete Moltskin archive.");
    return 1;
  }

  SetDefaultEnv(L"MOLTSKIN_CHROMIUM_BINARY", chromium);
  SetDefaultEnv(L"MOLTSKIN_DATA_DIR", root + L"\\data");
  SetDefaultEnv(L"MOLTSKIN_ROOT", root);

  GrantSandboxAccess(root);

  std::wstring command = L"\"" + pythonw + L"\" \"" + script + L"\" --show-errors";
  STARTUPINFOW startup = {};
  startup.cb = sizeof(startup);
  PROCESS_INFORMATION process = {};
  if (!CreateProcessW(nullptr, &command[0], nullptr, nullptr, FALSE, 0, nullptr,
                      root.c_str(), &startup, &process)) {
    Fail(L"Could not start the control panel (error " +
         std::to_wstring(GetLastError()) + L").");
    return 1;
  }
  CloseHandle(process.hThread);
  CloseHandle(process.hProcess);
  return 0;
}
