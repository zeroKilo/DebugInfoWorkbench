// Compiler layout witness: forward declaration, pointer, and by-value consumer.
struct GW09Payload;
GW09Payload* initial_pointer = nullptr;
struct GW09Payload { unsigned value; };
struct GW09Holder { GW09Payload payload; unsigned tag; };
volatile GW09Holder object = {{1},2};
int main() { return (int)(object.payload.value + object.tag + (initial_pointer != nullptr)); }
