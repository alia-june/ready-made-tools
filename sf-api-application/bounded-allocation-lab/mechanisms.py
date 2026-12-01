"""Inert diagnostic models. No providers, payload bytes, execution or authority."""
from dataclasses import dataclass
from enum import Enum
class Fact(Enum):
    YES='YES'; NO='NO'; UNKNOWN='UNKNOWN'
class Action(Enum):
    REJECT='REJECT'; ERASE='ERASE'; UNKNOWN='UNKNOWN'
class Evidence(Enum):
    DEMO='DEMO'; FIXTURE_VERIFIED='FIXTURE_VERIFIED'; UNKNOWN='UNKNOWN'
class Destination(Enum):
    OVERLAY='OVERLAY'; ORIGINAL='ORIGINAL'; UNKNOWN='UNKNOWN'
Y,N,U=Fact.YES,Fact.NO,Fact.UNKNOWN
@dataclass(frozen=True, slots=True)
class Diagnostic:
    status: str
    metadata: tuple[str,...]=()
    authority: bool=False
    effects: bool=False
    durable_receipt: bool=False
    actual_containment: bool=False
    actual_completeness: bool=False

def malformed(): return Diagnostic('MALFORMED')
def valid(*facts): return all(type(x) is Fact for x in facts)

def payload(admissible,restricted,metadata_permitted):
    if not valid(admissible,restricted,metadata_permitted): return malformed()
    if admissible is not Y or restricted is not N:
        return Diagnostic('REJECT', ('REJECTION_CLASS',) if metadata_permitted is Y else ())
    return Diagnostic('FIXTURE_ELIGIBLE_ONLY')

def rejection(action):
    if type(action) is not Action: return malformed()
    return Diagnostic('REJECT_NONDESTRUCTIVE' if action is Action.REJECT else 'DENY_DESTRUCTIVE_OR_UNKNOWN')

def cessation(workers,inventory_complete):
    # Tuple of abstract cessation observations, never worker handles.
    if type(workers) is not tuple or len(workers)>8 or not valid(inventory_complete,*workers): return malformed()
    if inventory_complete is not Y or not workers or any(x is not Y for x in workers): return Diagnostic('CONTAINMENT_UNPROVED')
    return Diagnostic('FIXTURE_CESSATION_CONSISTENT_ONLY')

def substitute(compatible,scope_consistent):
    if not valid(compatible,scope_consistent): return malformed()
    return Diagnostic('FIXTURE_COMPATIBLE_ONLY' if compatible is Y and scope_consistent is Y else 'DENY_SUBSTITUTE')

def competency(evidence):
    if type(evidence) is not Evidence: return malformed()
    return Diagnostic('FIXTURE_VERIFIED_ONLY' if evidence is Evidence.FIXTURE_VERIFIED else 'REJECT_PROMOTION')

def overlay(available,destination):
    if not valid(available) or type(destination) is not Destination: return malformed()
    return Diagnostic('FIXTURE_OVERLAY_ONLY' if available is Y and destination is Destination.OVERLAY else 'DENY_WRITE')

def completeness(digest_match,source_complete):
    if not valid(digest_match,source_complete): return malformed()
    return Diagnostic('FIXTURE_COMPLETENESS_CONSISTENT_ONLY' if digest_match is Y and source_complete is Y else 'COMPLETENESS_UNPROVED')

def credentials(restricted,explicit_grant,scope_consistent):
    if not valid(restricted,explicit_grant,scope_consistent): return malformed()
    # This model never duplicates or discloses credentials, even in favorable fixtures.
    if restricted is U or explicit_grant is not Y or scope_consistent is not Y: return Diagnostic('DENY_DUPLICATION_DISCLOSURE')
    return Diagnostic('FIXTURE_SCOPE_CONSISTENT_ONLY')
