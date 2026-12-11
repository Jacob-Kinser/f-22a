// Stands in for <windows.h> so the flight model builds on a Mac or Linux box.
// The only Windows calls it makes are to find DCS's cockpit parameter functions.
#pragma once
typedef void* HMODULE;
inline HMODULE GetModuleHandleA(const char*) { return nullptr; }
void* GetProcAddress(HMODULE, const char* name); // in fake_dcs.h
