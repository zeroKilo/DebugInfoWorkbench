extern "C" __declspec(dllexport) unsigned __cdecl increment(unsigned x) { return x + 1; }
extern "C" __declspec(dllexport) int __stdcall twice(int x) { return x * 2; }
extern "C" __declspec(dllexport) int __fastcall combine(int x, int y) { return x + 3 * y; }
