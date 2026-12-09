static volatile int private_data = 7;
static volatile int private_bss;
__attribute__((noinline,used,target("arm"))) static int hidden_arm(int x) { return x + private_data; }
__attribute__((noinline,used,target("thumb"))) static int hidden_thumb(int x) { private_bss = x; return private_bss + 1; }
__attribute__((visibility("default"))) int public_anchor(int x) { return hidden_arm(x) + hidden_thumb(x); }
