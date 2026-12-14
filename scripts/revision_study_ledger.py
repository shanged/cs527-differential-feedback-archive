"""Study-sized journal using the original money, locking and uncertainty guards."""
import json
from differential_feedback.spend_ledger import SpendLedger


class RevisionStudyLedger(SpendLedger):
    # 200 arms * 4 candidates * (generation + review + one format repair).
    MAX_REQUESTS = 2400
    MAX_BYTES = 4_000_000

    def __init__(self,path,*,max_calls=MAX_REQUESTS,max_cost_usd):
        if type(max_calls) is not int or not 1<=max_calls<=self.MAX_REQUESTS:
            raise ValueError('invalid revision-study call envelope')
        # The legacy constructor permits 2,000 calls. Extend only its structural
        # journal capacity; all original reserve/settle/locking methods remain.
        super().__init__(path,max_calls=min(max_calls,2000),max_cost_usd=max_cost_usd)
        self.max_calls=max_calls

    def _events(self):
        if not self.path.exists():return []
        if self.path.stat().st_size>self.MAX_BYTES:
            raise RuntimeError('revision-study ledger is too large; stop and inspect it')
        raw=self.path.read_text(encoding='utf-8')
        if raw and not raw.endswith('\n'):
            raise RuntimeError('spend ledger has an incomplete final record')
        try:events=[json.loads(line) for line in raw.splitlines()]
        except (ValueError,TypeError):raise RuntimeError('spend ledger is malformed') from None
        if any(not isinstance(event,dict) for event in events):
            raise RuntimeError('spend ledger is malformed')
        return events
