#!/usr/bin/env python3
"""Reproduce and verify four exploratory OpenAlex CSV outputs from saved award JSON.

Standard-library only. Run from a repository root containing data/raw and
 data/derived, or supply --root. No API calls and no credentials needed.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

SOURCES = ('crossref_work_funders', 'nih_exporter', 'kaken')
FIELDS = ('display_name','funder','amount','start_year','institution_awarded','recipient_countries','primary_topic','funded_outputs_count','research_scope')

def present(r, f):
    v = r.get(f)
    if f in ('funder','primary_topic'):
        return isinstance(v,dict) and bool(v.get('id'))
    if f == 'research_scope':
        return isinstance(v,dict) and v.get('is_research') is not None
    if f == 'funded_outputs_count':
        return isinstance(v,int) and not isinstance(v,bool)
    if f in ('institution_awarded','recipient_countries'):
        return isinstance(v,list) and bool(v)
    return v is not None and v != ''

def country(items):
    return isinstance(items,list) and any(isinstance(x,dict) and bool(x.get('country_code')) for x in items)

def label(v,field):
    return ((v or {}).get(field) or {}).get('display_name','') if isinstance(v,dict) else ''

def expected(data):
    completeness, geo_details, geo_summary, topics = [],[],[],[]
    for source in SOURCES:
        records=data[source]
        n=len(records)
        for field in FIELDS:
            k=sum(present(r,field) for r in records)
            completeness.append(dict(source=source,field=field,observed=str(k),n=str(n),completeness_percent=str(round(100*k/n,1))))
        sr=[]
        for r in records:
            ic=country(r.get('institution_awarded'))
            rc=country(r.get('recipient_countries'))
            rep=country(r.get('recipients'))
            out=r.get('funded_outputs_count')
            out_int=isinstance(out,int) and not isinstance(out,bool)
            row=dict(source=source,award_id=r.get('id',''),institution_country=int(ic),recipient_country=int(rc),reported_recipient_country=int(rep),any_country_evidence=int(ic or rc or rep),amount_usd_present=int(r.get('amount_usd') is not None and r.get('amount_usd')!=''),output_count_present=int(out_int),has_linked_outputs=int(out_int and out>0),funded_outputs_count=out if out_int else '')
            sr.append(row)
            geo_details.append(row)
            primary=r.get('primary_topic')
            if not isinstance(primary,dict):
                primary={}
            assigned=r.get('topics') or []
            topics.append(dict(source=source,award_id=r.get('id',''),award_title=r.get('display_name') or '',primary_domain=label(primary,'domain'),primary_field=label(primary,'field'),primary_subfield=label(primary,'subfield'),primary_topic=primary.get('display_name',''),all_assigned_topics=' | '.join(t.get('display_name','') for t in assigned if isinstance(t,dict)),number_of_topics=len(assigned)))
        for measure in ('institution_country','recipient_country','reported_recipient_country','any_country_evidence','amount_usd_present','output_count_present','has_linked_outputs'):
            k=sum(r[measure] for r in sr)
            geo_summary.append(dict(source=source,measure=measure,observed=k,sample_size=n,percentage=round(k/n*100,1)))
    return {'field_completeness.csv':completeness,'geography_record_indicators.csv':geo_details,'geography_summary.csv':geo_summary,'topic_exploration.csv':topics}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('.'))
    a=p.parse_args()
    raw=a.root/'data'/'raw'
    derived=a.root/'data'/'derived'
    data={}
    for source in SOURCES:
        f=raw/f'{source}_sample.json'
        with f.open(encoding='utf-8') as fd:
            rows=json.load(fd)
        if not isinstance(rows,list) or not rows:
            raise ValueError(f'Invalid records: {f}')
        ids=[r.get('id') for r in rows]
        if len(ids)!=len(set(ids)):
            raise ValueError(f'Duplicate award IDs: {source}')
        data[source]=rows
        print(f'{source}: {len(rows)} raw records')
    all_ok=True
    for filename,expected_rows in expected(data).items():
        with (derived/filename).open(newline='',encoding='utf-8-sig') as fd:
            actual=list(csv.DictReader(fd))
        normalized=[{k:str(v) for k,v in row.items()} for row in expected_rows]
        ok=actual==normalized
        print(f'{"PASS" if ok else "FAIL"}: {filename} ({len(actual)} rows)')
        all_ok &= ok
    if not all_ok:
        raise SystemExit('At least one derived table differs from saved source records.')
    print('All four derived tables match the saved sample records.')

if __name__=='__main__':
    main()
