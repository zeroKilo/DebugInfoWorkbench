extern "C" __declspec(noinline) int folded_a(int x) {return x+7;}
extern "C" __declspec(noinline) int folded_b(int x) {return x+7;}
extern "C" __declspec(noinline) int distinct_c(int x) {return x+8;}
extern "C" int entry(){return folded_a(1)+folded_b(2)+distinct_c(3);}
