class WorkbenchError(Exception):
    """Expected input, archive, or validation failure."""
class ArchiveError(WorkbenchError): pass
class PdbError(WorkbenchError): pass
class ValidationError(WorkbenchError): pass

class DwarfMetadataError(WorkbenchError):
    """Invalid ELF/DWARF input or native encoding operation."""
