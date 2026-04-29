class UnknownStatusException(Exception):
    """Raised when a status from a event in DB is not in the known list."""
    pass

class WrongBatteryException(Exception):
    """Raised when a battery from a event in DB is not between 0 and 100."""
    pass

class WrongTimestampException(Exception):
    """Raised when a date from a event in DB is not already passed"""
    pass