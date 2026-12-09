// Minimal, dependency-free Windows x64 PE/PDB study fixture.
enum class ExampleState : unsigned char { Idle = 0, Ready = 3 };
struct ExampleRecord {
    unsigned int value;
    ExampleState state;
    unsigned char reserved[3];
};
static_assert(sizeof(ExampleRecord) == 8, "layout must be stable");
__declspec(noinline) unsigned int evaluate(const ExampleRecord& record) {
    return record.value + static_cast<unsigned int>(record.state);
}
extern "C" int main() {
    ExampleRecord record = { 5U, ExampleState::Ready, {0U, 0U, 0U} };
    return static_cast<int>(evaluate(record));
}
