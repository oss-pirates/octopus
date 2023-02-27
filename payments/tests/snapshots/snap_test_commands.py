# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_create_summary_email_to_ao 1'] = '''<p>Hi!<br />
overdue:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>15.06.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/404/change/">Tony Stark</a></td>
      <td>tony.stark</td>
      <td>KS B – MS B</td>
      <td><a href="mailto:tony.stark@pirati.cz">tony.stark@pirati.cz</a></td>
      <td>404</td>
      <td>20002</td>
      <td>01.06.2020</td>
      <td>22.06.2020</td>
    </tr>
  
    <tr>
      <td>10.06.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/303/change/">Han Solo</a></td>
      <td>han.solo</td>
      <td>KS A – MS A</td>
      <td><a href="mailto:han.solo@pirati.cz">han.solo@pirati.cz</a></td>
      <td>303</td>
      <td>10001</td>
      <td>27.05.2020</td>
      <td>17.06.2020</td>
    </tr>
  
</table>
<br />
suspended:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>05.05.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/202/change/">Wade Wilson</a></td>
      <td>wade.wilson</td>
      <td>KS B</td>
      <td><a href="mailto:wade.wilson@pirati.cz">wade.wilson@pirati.cz</a></td>
      <td>202</td>
      <td>20002</td>
      <td>21.04.2020</td>
      <td>12.05.2020</td>
    </tr>
  
    <tr>
      <td>01.05.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/101/change/">John Wick</a></td>
      <td>john.wick</td>
      <td>KS A</td>
      <td><a href="mailto:john.wick@pirati.cz">john.wick@pirati.cz</a></td>
      <td>101</td>
      <td>10001</td>
      <td>17.04.2020</td>
      <td>08.05.2020</td>
    </tr>
  
</table>
</p>'''

snapshots['test_create_summary_email_to_koks 1'] = '''<p>Hi!<br />
overdue:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>10.06.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/303/change/">Han Solo</a></td>
      <td>han.solo</td>
      <td>KS A – MS A</td>
      <td><a href="mailto:han.solo@pirati.cz">han.solo@pirati.cz</a></td>
      <td>303</td>
      <td>10001</td>
      <td>27.05.2020</td>
      <td>17.06.2020</td>
    </tr>
  
</table>
<br />
suspended:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>01.05.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/101/change/">John Wick</a></td>
      <td>john.wick</td>
      <td>KS A</td>
      <td><a href="mailto:john.wick@pirati.cz">john.wick@pirati.cz</a></td>
      <td>101</td>
      <td>10001</td>
      <td>17.04.2020</td>
      <td>08.05.2020</td>
    </tr>
  
</table>
</p>'''

snapshots['test_create_summary_email_to_pos__district 1'] = '''<p>Hi!<br />
overdue:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>15.06.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/404/change/">Tony Stark</a></td>
      <td>tony.stark</td>
      <td>KS B – MS B</td>
      <td><a href="mailto:tony.stark@pirati.cz">tony.stark@pirati.cz</a></td>
      <td>404</td>
      <td>20002</td>
      <td>01.06.2020</td>
      <td>22.06.2020</td>
    </tr>
  
</table>
<br />
suspended:<br />
</p>'''

snapshots['test_create_summary_email_to_pos__region 1'] = '''<p>Hi!<br />
overdue:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>15.06.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/404/change/">Tony Stark</a></td>
      <td>tony.stark</td>
      <td>KS B – MS B</td>
      <td><a href="mailto:tony.stark@pirati.cz">tony.stark@pirati.cz</a></td>
      <td>404</td>
      <td>20002</td>
      <td>01.06.2020</td>
      <td>22.06.2020</td>
    </tr>
  
</table>
<br />
suspended:<br />
<table cellpadding="3" cellspacing="0" border="1">
  <tr>
    <th>datum příští platby</th>
    <th>jméno a příjmení</th>
    <th>uživatelské jméno</th>
    <th>sdružení</th>
    <th>e-mail</th>
    <th>VS</th>
    <th>SS</th>
    <th>datum notifikace</th>
    <th>datum upomínky</th>
  </tr>
  
    <tr>
      <td>05.05.2020</td>
      <td><a href="https://chobotnice.pirati.cz/people/person/202/change/">Wade Wilson</a></td>
      <td>wade.wilson</td>
      <td>KS B</td>
      <td><a href="mailto:wade.wilson@pirati.cz">wade.wilson@pirati.cz</a></td>
      <td>202</td>
      <td>20002</td>
      <td>21.04.2020</td>
      <td>12.05.2020</td>
    </tr>
  
</table>
</p>'''
