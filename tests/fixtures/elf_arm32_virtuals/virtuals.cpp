struct VirtualWitness {
    int value;
    virtual int shift(int delta);
    virtual int measure(int delta) const;
};
int VirtualWitness::shift(int delta) { return value + delta; }
int VirtualWitness::measure(int delta) const { return value - delta; }
extern "C" __attribute__((visibility("default"))) int virtual_probe(int a) {
    VirtualWitness v;
    v.value = a;
    return v.shift(1)+v.measure(2);
}
