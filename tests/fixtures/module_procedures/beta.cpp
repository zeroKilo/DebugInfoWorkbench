static __declspec(noinline) int helper(int v) { return v * 3; }
__declspec(noinline) int scale(int v) { return helper(v) + 2; }
__declspec(noinline) int scale(int v, int b) { return helper(v) - b; }
extern "C" __declspec(noinline) int beta(int v) {
    return scale(v) + scale(v, 5);
}
