import pytest
from custom_components.zeal.schedule import current, update, slot

ZONE = 'Europe/London'

@pytest.mark.parametrize('value',['2027-03-28T01:30','2027-10-31T01:15','2027-01-01T14:32','2027-01-01T14:30:10'])
def test_invalid_local_time(value):
    with pytest.raises(ValueError):
        slot(value,ZONE)


def test_calendar_boundaries():
    now = slot('2027-01-01T10:00',ZONE)
    row = dict(action='save',start='2027-02-03T11:05',end='2027-02-07T22:00',floor=12)
    plan=update({},row,now,ZONE)
    start,end=slot(row['start'],ZONE),slot(row['end'],ZONE)
    assert not current(plan,start-1)
    assert current(plan,start)['floor']==12
    assert not current(plan,end)
    with pytest.raises(ValueError): update(plan,dict(row,revision=1),now,ZONE)
    with pytest.raises(ValueError): update(plan,dict(row,action='boost'),now,ZONE)
    more=update(plan,dict(row,revision=1,start=row['end'],end='2027-02-08T00:00'),now,ZONE)
    assert len(more['holidays'])==2
    assert current(update({},dict(row,now=True),now+12,ZONE),now+12)['start']==now+12
