"""Version official public MDOT sources separately from the original crash data.

No credentials, paid API or source replacement. The raw ESRI JSON preserves M
coordinates, coded domains and source metadata. Public deliverables can use the
manifest and this script without redistributing every acquired source snapshot.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request

BASE='https://services.arcgis.com/njFNhDsUCentVYJW/arcgis/rest/services/'
SOURCES={
    'aadt_segments':('MDOT_SHA_Annual_Average_Daily_Traffic/FeatureServer/1',
                     '77010abe7558425997b4fcdab02e2b64','COUNTY_ID = 15'),
    'maintenance_responsibility':('MDOT_SHA_Roadway_Maintenance_Responsibility_view/FeatureServer/0',
                                 '55e9522288084a9298dead461df2bb93','COUNTY = 15'),
    'roadway_routes':('MDOT_SHA_Roadway_Routes/FeatureServer/0',
                      'a5319b120e1e48e283f84d172637e4e5','COUNTY = 15'),
    'official_hin_2015_19':('https://services.arcgis.com/hdlG36cOubTzNDBb/arcgis/rest/services/High_Injury_Network/FeatureServer/0',
                           '277b381cf56748edb573aae0fa9c3375','1=1'),
}


def get_json(url, **params):
    encoded=urlencode({'f':'json',**params})
    # ArcGIS supports read-only query POSTs; long object-ID GETs exceed gateway
    # URL limits and can produce an HTTP 404 despite a valid layer.
    use_post=url.endswith('/query') and len(url)+len(encoded)>1800
    request=Request(url if use_post else url+'?'+encoded,
                    data=encoded.encode('utf-8') if use_post else None,
                    headers={'User-Agent':'Montgomery-Portfolio-Research/1.0 (public data; no authentication)'})
    with urlopen(request,timeout=45) as response:
        result=json.load(response)
    if 'error' in result:
        raise RuntimeError(f'Official source query failed: {result["error"]}')
    return result


def write_json(path, value):
    data=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    path.write_bytes(data)
    return {'file':path.name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}


def acquire(name, output_dir):
    service,item_id,where=SOURCES[name]
    root=Path(output_dir)/name
    # Acquisition never silently overwrites a dated snapshot.
    root.mkdir(parents=True,exist_ok=False)
    url=service if service.startswith('https://') else BASE+service
    metadata=get_json(url)
    item=get_json('https://www.arcgis.com/sharing/rest/content/items/'+item_id)
    ids=get_json(url+'/query',where=where,returnIdsOnly='true')
    object_ids=sorted(ids.get('objectIds') or [])
    if not object_ids:
        raise ValueError('No county objects returned; do not infer empty coverage.')
    if len(object_ids)!=len(set(object_ids)):
        raise ValueError('Source object-ID inventory contains duplicate IDs.')
    oid=ids['objectIdFieldName']
    receipts=[write_json(root/'layer_metadata.json',metadata),write_json(root/'item_metadata.json',item)]
    seen=set()
    features=[]
    for start in range(0,len(object_ids),500):
        requested=object_ids[start:start+500]
        page=get_json(url+'/query',objectIds=','.join(map(str,requested)),outFields='*',
                      returnGeometry='true',returnM='true',returnZ='false')
        if page.get('exceededTransferLimit'):
            raise ValueError('Source truncated an object-ID batch.')
        batch=page.get('features',[])
        found={row['attributes'][oid] for row in batch}
        if len(found)!=len(batch):
            raise ValueError('Source batch contains duplicate object rows.')
        if found != set(requested) or seen & found:
            raise ValueError('Source object coverage changed or a batch is incomplete.')
        seen.update(found)
        features.extend(batch)
    assert seen==set(object_ids)
    if len(features)!=len(object_ids):
        raise ValueError('Source raw-row cardinality does not match the object-ID inventory.')
    snapshot={'source_url':url,'query':where,'spatialReference':metadata.get('extent',{}).get('spatialReference'),
              'geometryType':metadata.get('geometryType'),'hasM':metadata.get('hasM'),
              'fields':metadata['fields'],'features':features}
    receipts.append(write_json(root/'county_features.esri.json',snapshot))
    record={'source_id':name,'source_url':url,'item_url':'https://www.arcgis.com/home/item.html?id='+item_id,
        'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_title':item.get('title'),'source_modified_unix_ms':item.get('modified'),
        'query':where,'mdot_county_code':None if name=='official_hin_2015_19' else 15,
        'county_name':'Montgomery','county_fips':'24031',
        'features':len(features),'object_ids_complete':True,
        'terms':item.get('licenseInfo'),'attribution':item.get('accessInformation'),
        'license_note':'Preserved official terms; public access is not a warranty or proof of historical completeness.',
        'purpose':{'aadt_segments':'Audit historical exposure and route/measure matching; counted and factored estimates remain distinguished.',
                   'maintenance_responsibility':'Audit responsible maintenance agency; do not equate it automatically with ownership/approval authority.',
                   'roadway_routes':'Official route/measure identity anchor; item/layer vintage discrepancy must be resolved or disclosed.',
                   'official_hin_2015_19':'Official County Vision Zero HIN, 2015-19 plan-era overlay; exclusions and outcome definition differ from the project population.'}[name],
        'files':receipts}
    write_json(root/'acquisition_manifest.json',record)
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--source',choices=list(SOURCES),required=True)
    args=parser.parse_args()
    result=acquire(args.source,args.output_dir)
    print(json.dumps({k:v for k,v in result.items() if k not in ['terms','files']},indent=2))
