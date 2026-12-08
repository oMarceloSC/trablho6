class DomainError(Exception):
    pass


class NotFound(DomainError):
    pass


class InvalidData(DomainError):
    pass


class Duplicate(DomainError):
    pass


class InvalidRelationship(DomainError):
    pass


class RuleViolation(DomainError):
    pass
