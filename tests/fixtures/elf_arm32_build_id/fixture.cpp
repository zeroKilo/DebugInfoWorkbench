// Independent, freestanding ARM32 ABI witness.
struct Payload {
    int tag;
    union { int signed_value; unsigned unsigned_value; };
    struct { short left; short right; };
};
template<class T, int N> struct SignedBox { T value; T values[2]; };
template<class T, unsigned N> struct UnsignedBox { T value; };
Payload payload;
SignedBox<int, -3> signed_box;
UnsignedBox<unsigned, 4294967295u> unsigned_box;
extern "C" __attribute__((noinline, used, visibility("hidden"), target("arm"))) int arm_entry(Payload *p, int delta) { return p->tag + delta; }
extern "C" __attribute__((noinline, used, visibility("hidden"), target("thumb"))) unsigned thumb_entry(unsigned value) { return value + 1; }
extern "C" __attribute__((noinline)) int witness_anchor(Payload *p) { return arm_entry(p, signed_box.value) + thumb_entry(unsigned_box.value); }
static_assert(sizeof(Payload) == 12);
static_assert(__builtin_offsetof(Payload, signed_value) == 4);
static_assert(__builtin_offsetof(Payload, unsigned_value) == 4);
static_assert(__builtin_offsetof(Payload, left) == 8);
static_assert(__builtin_offsetof(Payload, right) == 10);
static_assert(sizeof(SignedBox<int, -3>) == 12);
static_assert(sizeof(UnsignedBox<unsigned, 4294967295u>) == 4);
