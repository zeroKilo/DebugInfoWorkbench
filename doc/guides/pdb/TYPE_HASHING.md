# CodeView V1 type-name hashing

API_VERSION=1. Correct the three-byte tail by XORing the little-endian 16-bit word and remaining byte independently. This is the default for all newly written named complete class/structure/union/enum records, including legacy metadata profiles and PE32. The former exact_tail/exact_name_hash keywords are accepted for compatibility; neither True nor False selects a defective writer. Existing supported properties and CRC paths are unchanged. Historical in-range hash entries survive read-only inspection and append unchanged; only new or explicitly replaced entries are recomputed. No automatic producer audit/repair mode is added.

The three-byte tail is independently verified against LLVM. Historical qualification covered 20 regenerated fresh witnesses with no hash discrepancies. Independent transaction validators use the corrected algorithm as well. The complete-empty enum field-list correction remains v17-only.

## Background reading

See [PDB indexing and streams](../../concepts/PDB.md).
