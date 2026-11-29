"""Explicit vendor attribution mapped through the reusable display interface."""
import json

import httpx
import pytest
from pydantic import ValidationError
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_distribution import consumption_distribution, distribution_items
from solar_fleet.adapters.goodwe_plus import ALLOCATION, STATION_INFO, STATISTICS, GoodWePlus
from solar_fleet.energy_distribution import EnergySplit


def payload(**overrides):
    return dict(proSelfConsum=371.2, proGrid=0, proAcTotal=371.2,
                proPvStoreContribution=371.2, proPurchaseLoad=662.65,
                proDieselLoad=0, proAcException=False, proConsumException=False, **overrides)


def test_explicit_kwh_components_not_standalone_rates_or_independent_totals():
    data=payload(proSelfConsumRate=99,contributionRate=49,proPurchaseStats=689.42)
    result=consumption_distribution(data)
    assert result.ac_generation.status == 'REPORTED'
    assert result.ac_generation.parts_kwh == {'load':371.2,'grid':0.0}
    assert result.consumption.parts_kwh == {'pv_storage':371.2,'grid':662.65,'generator':0.0}
    assert result.consumption.total_kwh == pytest.approx(1033.85)
    assert consumption_distribution({'proSelfConsumRate':99,'contributionRate':49}) is None


@pytest.mark.parametrize('bad',[None,True,-1,'NaN','Infinity',{},[], ''])
def test_bad_component_never_becomes_zero_or_drawable_allocation(bad):
    data=payload()
    data['proPurchaseLoad']=bad
    result=consumption_distribution(data)
    assert result.consumption.status=='INCOMPLETE'
    assert result.consumption.parts_kwh['grid'] is None
    assert result.consumption.total_kwh is None


def test_exceptions_mismatch_missing_generator_and_zero():
    data=payload()
    data['proAcException']=True
    assert consumption_distribution(data).ac_generation.status=='INVALID'
    data=payload()
    data['proAcTotal']=999999
    assert consumption_distribution(data).ac_generation.status=='INVALID'
    data=payload()
    del data['proDieselLoad']
    assert consumption_distribution(data).consumption.status=='INCOMPLETE'
    data={key:False if key.endswith('Exception') else 0 for key in payload()}
    result=consumption_distribution(data)
    assert result.ac_generation.status==result.consumption.status=='REPORTED'
    assert result.consumption.total_kwh==0
    with pytest.raises(ValidationError):
        EnergySplit(status='REPORTED',total_kwh=5.0,parts_kwh={'load':4.0,'grid':0.0})


async def test_distribution_items_use_existing_period_reads_and_not_daily_buckets():
    calls=[]
    def handler(req):
        calls.append(req)
        if req.url.path==STATION_INFO:
            return envelope({'stationId':'fixture-plant','chartMap':{'generate_flow_column':','.join(payload())}})
        if req.url.path==STATISTICS:
            base=reply(req).json()
            base['data'].update(payload())
            return httpx.Response(200,json=base)
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter=GoodWePlus(CONFIG,CREDENTIALS,client=client)
        await adapter.stations()
        report=await adapter.station_report('fixture-plant')
    stats=[json.loads(call.content) for call in calls if call.url.path==STATISTICS]
    assert len(stats)==4
    assert all('proSelfConsum' in row['items'] for row in stats[:3])
    assert 'proSelfConsum' not in stats[-1]['items']
    assert report.periods['today'].distribution.ac_generation.total_kwh==371.2
    assert all(row.distribution is None for row in report.daily_energy)
    assert distribution_items({'chartMap':{'generate_flow_column':'unknown,proSelfConsum,proSelfConsum'}})==['proSelfConsum']


async def test_allocation_advertisement_cache_and_neutral_report_roundtrip():
    calls=[]
    def handler(req):
        calls.append(req)
        if req.url.path==STATION_INFO:
            return envelope({'stationId':'fixture-plant','chartMap':{
                'generate_flow_snaki':'proPvStats,proCharStats,proConsumStats'}})
        if req.url.path==ALLOCATION:
            return envelope({'proPvStats':12.5,'proCharStats':2.5,'proConsumStats':10,
                             'links':{'proPvStats:proCharStats':2.5,'proPvStats:proConsumStats':10}})
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter=GoodWePlus(CONFIG,CREDENTIALS,client=client)
        await adapter.stations()
        report=await adapter.station_report('fixture-plant')
        await adapter.station_report('fixture-plant')
        assert len([c for c in calls if c.url.path==ALLOCATION])==3
        assert len(adapter.allocation_cache)==3
        adapter.allocation_cache.clear()
        await adapter.station_report('fixture-plant')
        assert len([c for c in calls if c.url.path==ALLOCATION])==6
    value=report.periods['today'].allocation
    assert value.status=='REPORTED'
    assert value.edges[0].energy_kwh==2.5
    assert value.sources_kwh=={'solar':12.5}
    assert value.targets_kwh=={'battery':2.5,'load':10}
    assert type(report).model_validate_json(report.model_dump_json()).periods['today'].allocation==value
    assert type(report).model_validate(json.loads(report.model_dump_json())).periods['today'].allocation==value
    assert all(row.allocation is None for row in report.daily_energy)


@pytest.mark.parametrize('code,status',[('P0360','UNAVAILABLE'),('GY0429','vendor_rate_limited')])
async def test_allocation_failure_is_not_measured_zero_and_quota_stops_reads(code,status):
    from solar_fleet.domain import VendorError
    calls=[]
    def handler(req):
        calls.append(req.url.path)
        if req.url.path==STATION_INFO:
            return envelope({'stationId':'fixture-plant','chartMap':{'generate_flow_snaki':'proPvStats,proConsumStats'}})
        if req.url.path==ALLOCATION:
            return httpx.Response(200,json={'code':code,'data':None})
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter=GoodWePlus(CONFIG,CREDENTIALS,client=client)
        await adapter.stations()
        if code=='GY0429':
            with pytest.raises(VendorError,match=status):
                await adapter.station_report('fixture-plant')
            assert calls.count(ALLOCATION)==1
            assert calls[-1]==ALLOCATION
        else:
            report=await adapter.station_report('fixture-plant')
            assert all(period.allocation.status==status and not period.allocation.edges for period in report.periods.values())
