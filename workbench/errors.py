class WorkbenchError(Exception):
    """Expected input, archive, or validation failure."""
class ArchiveError(WorkbenchError): pass
class PdbError(WorkbenchError): pass
class ValidationError(WorkbenchError): pass
