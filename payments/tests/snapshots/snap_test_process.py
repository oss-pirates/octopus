# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_process_payment_notification 1'] = '''
    Milý/á Piráte/tko
    next: 10.08.2020
    acccount: 2600643105/2010
    variable: 666
    specific: 42
    note: "členský příspěvek, Freddy Kruger, KS A"
    '''

snapshots['test_process_payment_reminder 1'] = '''
    Milý/á Piráte/tko
    next: 01.08.2020
    acccount: 2600643105/2010
    variable: 1234
    specific: 13
    note: "členský příspěvek, Molotov Girl, KS A"
    deadline: 15.08.2020
    '''
