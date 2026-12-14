enum State : unsigned int { Idle=0, Ready=3 };
struct Opaque;
using Callback = unsigned int (__cdecl *)(unsigned int);
struct Record {
    unsigned int value;
    Record* next;
    unsigned int samples[2];
    __declspec(dllexport) unsigned int read(const State& state) const;
    __declspec(dllexport) static unsigned int twice(unsigned int value);
};
static_assert(sizeof(Record)==16 && alignof(Record)==4, "layout");
static_assert(__builtin_offsetof(Record,next)==4 && __builtin_offsetof(Record,samples)==8, "offsets");
unsigned int Record::read(const State& state) const { return value+state; }
unsigned int Record::twice(unsigned int value) { return value*2; }
extern "C" __declspec(dllexport) unsigned int __cdecl call_it(Record* r, Opaque* opaque, Callback cb) { return cb(r->value); }
