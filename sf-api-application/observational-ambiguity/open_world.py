"""R22: open-world diagnostics only, not an authority or a dispatcher."""
from dataclasses import dataclass
import ambiguity as a
import checkpoint as p

@dataclass(frozen=True)
class Assessment:
    status: str
    known_hypotheses: int = 0
    unknown_world: bool = True
    effect_class: str = 'EFFECT_UNKNOWN'
    permitted_actions: tuple = ()
    restart_allowed: bool = False
    admitted: bool = False
    spendable_budget: None = None

class OpenWorld:
    def __init__(self, narrow, broad):
        if type(narrow) is not a.Universe or type(broad) is not a.Universe:
            raise ValueError('universe type')
        self.ready = narrow.complete and broad.complete
        self._indices = ()
        if not self.ready: return
        if (narrow.mode,broad.mode) != a.ENVELOPES or narrow.worlds != broad.worlds:
            raise ValueError('incomparable universes')
        if not all(ids <= broad.index.get(o,frozenset()) for o,ids in narrow.index.items()):
            raise ValueError('nonmonotonic envelopes')
        self._indices = (narrow.index,broad.index)

    def assess(self, observation, envelope):
        if type(envelope) is not str or envelope not in a.ENVELOPES:
            return Assessment('INVALID_ENVELOPE')
        if not self.ready: return Assessment('INCOMPLETE_UNIVERSE')
        if (type(observation) is not a.Observation or not a.valid_media(observation.media)
            or not observation.media.crashed or type(observation.witnesses) is not tuple
            or len(observation.witnesses)!=3 or not all(p.valid_reference(x) for x in observation.witnesses)):
            return Assessment('MALFORMED_OBSERVATION')
        try: ids=self._indices[a.ENVELOPES.index(envelope)].get(observation,frozenset())
        except (TypeError,ValueError,RecursionError): return Assessment('MALFORMED_OBSERVATION')
        # Unknown worlds are never removed by fixture closure.
        return Assessment('OPEN_WORLD_AMBIGUOUS' if ids else 'OUTSIDE_ENUMERATED_MODEL',len(ids))
