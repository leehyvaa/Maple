"""Reproduce two existing suites with missing host dependencies supplied.

No production patch, no replaced assertion or domain result. The archive suite
already ports UI transport; its handoff singleton is an explicit UI-only port.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/exploration'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))

if sys.argv[1:] == ['takeover']:
    import takeover_cancel_regression as fixture
    fixture.t.base.base.extend('PlayerSaveCoordinatorComponent', {'PrepareInlineCheckpoints'})
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(fixture))
    sys.exit(0 if result.wasSuccessful() else 1)
elif sys.argv[1:] == ['archive']:
    import manual_claim_archive_retry_regression as fixture
    fixture.SETUP += '\n_ManualRewardSummaryHandoffLogic={}\n'
    sys.argv = sys.argv[:1]
    fixture.main()
else:
    raise SystemExit('Choose takeover or archive')
