static __declspec(noinline) int helper(int v) { return v + 17; }
extern "C" __declspec(noinline) int alpha(int v) {
    if (v > 0) { int adjusted = helper(v); return adjusted + 42; }
    return v;
}
extern "C" int beta(int);
extern "C" int entry() { return alpha(3) + beta(7); }
