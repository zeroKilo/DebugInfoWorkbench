// Generic synthetic DWARF reference fixture; no Android SDK or app source needed.
namespace wbcr {
enum class Mode : unsigned char { Idle = 0, Active = 2, Failed = 7 };
struct Vector2 { float x; float y; };
union Value { unsigned int raw; float fraction; };
struct Base {
    unsigned int base_id;
    virtual int dispatch(Mode m);
};
struct Derived : public Base {
    unsigned short samples[3];
    Value value;
    Mode mode;
    unsigned enabled: 1;
    unsigned priority: 3;
    Vector2 point;
    int dispatch(Mode m) override;
    int scale(const Vector2& v, unsigned factor) const;
};
int Base::dispatch(Mode m) { return static_cast<int>(m) + static_cast<int>(base_id); }
int Derived::dispatch(Mode m) { mode = m; return Base::dispatch(m) + samples[0]; }
int Derived::scale(const Vector2& v, unsigned factor) const {
    return static_cast<int>((v.x + v.y + point.x) * static_cast<float>(factor));
}
}
extern "C" __attribute__((visibility("default"))) int wbcr_probe(wbcr::Derived* object, unsigned count) {
    if (!object) return -1;
    return object->dispatch(wbcr::Mode::Active) + object->scale(object->point, count);
}
