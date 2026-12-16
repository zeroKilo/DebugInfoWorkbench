// Deterministic compiler geometry witness for bounded mixed-candidate proof.
class GW08Root {
private: unsigned root_value;
public:
    GW08Root() : root_value(1) {}
    unsigned value() const { return root_value; }
};
class GW08Middle : protected GW08Root {
private: unsigned middle_value;
public:
    GW08Middle() : middle_value(2) {}
    unsigned mid() const { return value() + middle_value; }
};
class GW08Final : public GW08Middle {
public:
    GW08Root by_value_root;
    GW08Final() : by_value_root() {}
    unsigned total() const { return mid() + by_value_root.value(); }
};
int main() { GW08Final f; return static_cast<int>(f.total()); }
