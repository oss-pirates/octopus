# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_send_membership_begin_email 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_person_event_notifications__membership_begin 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_person_event_notifications__supporter_begin 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_supporter_begin_email 1'] = '''
    Milý/á Piráte/tko
    '''
