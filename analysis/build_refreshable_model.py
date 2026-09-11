"""Connect native tables to one coherent validated snapshot per Refresh."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
from .native_refresh_bundle import schema_hash
from .build_powerbi_model import quote

TYPES={'Int64':('int64','Int64.Type'),'Double':('double','type number'),'String':('string','type text'),'Boolean':('boolean','type logical')}


def mtext(value):
    return '"'+value.replace('"','""')+'"'


def build(project, endpoint='http://127.0.0.1:8781/v1/snapshot'):
    project=Path(project);definition=project/'Montgomery.SemanticModel/definition'
    contract=json.loads((project/'data/model_contract.json').read_text())
    pairs=sorted({(c['name'],c['kind']) for t in contract['tables'].values() for c in t['columns']})
    columns={pair:f'C{i:03d}' for i,pair in enumerate(pairs)}
    stage={'Table Name':'String','Bundle Release ID':'String','Source Modified UTC':'String',
           'Acquired UTC':'String','Data Through':'String','Model Refreshed UTC':'String',
           **{columns[pair]:pair[1] for pair in pairs}}
    expressions=[]
    for name,info in contract['tables'].items():
        source=f'Payload[tables][{mtext(name)}]'
        # Record.Field supports punctuation in table names without identifier guessing.
        source=f'Record.Field(Payload[tables], {mtext(name)})'
        transforms=', '.join('{'+mtext(c['name'])+', '+TYPES[c['kind']][1]+'}' for c in info['columns'])
        renames=', '.join('{'+mtext(c['name'])+', '+mtext(columns[(c['name'],c['kind'])])+'}' for c in info['columns'])
        expressions.append(f'''let
    Part = {source},
    Raw = Csv.Document(Binary.Decompress(Binary.FromText(Part[csv_gzip_base64], BinaryEncoding.Base64), Compression.GZip), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{{transforms}}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{{renames}}}),
    Checked = if Table.RowCount(Renamed) = Part[rows] then Renamed else error "Validated bundle row count differs",
    Named = Table.AddColumn(Checked, "Table Name", each {mtext(name)}, type text)
in Named''')
        file=definition/'tables'/(name+'.tmdl');content=file.read_text(encoding='utf-8')
        content=content[:content.index('\n\tpartition ')]
        content=content.split("\n\tcolumn 'Refresh release ID'")[0]
        content=re.sub(r'(?m)^(\t\tsourceColumn: )(.+)$',lambda m:m[1]+(m[2] if m[2].startswith('[') else '['+m[2]+']'),content)
        content+="\n\tcolumn 'Refresh release ID'\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: [Refresh release ID]\n"
        projections=[]
        for c in info['columns']:
            value="'Refresh Source'["+columns[(c['name'],c['kind'])]+']'
            if name=='Selections' and c['name']=='Release':
                value=f'IF(LEFT({value}, 13) = "Latest source", "Latest official source", {value})'
            if name=='Selections' and c['name']=='Period':
                value=f'LEFT({value}, SEARCH(" (", {value}, 1, LEN({value})+1)-1)'
            projections.append(mtext(c['name'])+', '+value)
        projection=',\n'.join(projections)
        dax=f'SELECTCOLUMNS(FILTER(\'Refresh Source\', \'Refresh Source\'[Table Name] = {mtext(name)}),\n{projection},\n"Refresh release ID", \'Refresh Source\'[Bundle Release ID])'
        content+=f'\n\tpartition {quote(name)} = calculated\n\t\tmode: import\n\t\tsource = ```\n'+''.join('\t\t\t'+ln+'\n' for ln in dax.splitlines())+'\t\t\t```\n'
        file.write_text(content,encoding='utf-8')
    m=f'''let
    Response = Json.Document(Web.Contents({mtext(endpoint)}, [Timeout=#duration(0,0,30,0), IsRetry=true])),
    Payload = if Response[version] = 1 and Response[schema_sha256] = "{schema_hash(contract)}" then Response else error "Native source schema changed; validated prior model retained",
    Tables = {{ {', '.join(expressions)} }},
    Combined = Table.Combine(Tables),
    Release = Table.AddColumn(Combined, "Bundle Release ID", each Payload[release_id], type text),
    Modified = Table.AddColumn(Release, "Source Modified UTC", each Payload[source_modified_utc], type text),
    Acquired = Table.AddColumn(Modified, "Acquired UTC", each Payload[source][completed_at_utc], type text),
    Through = Table.AddColumn(Acquired, "Data Through", each Payload[data_through], type text),
    RefreshedAt = DateTimeZone.ToText(DateTimeZone.FixedUtcNow(), "yyyy-MM-ddTHH:mm:ssZ", "en-US"),
    Refreshed = Table.AddColumn(Through, "Model Refreshed UTC", each RefreshedAt, type text),
    Selected = Table.SelectColumns(Refreshed, {{{', '.join(mtext(c) for c in stage)}}}, MissingField.UseNull)
in Selected'''
    content="/// Hidden staging table: exactly one imported validated release for the entire model.\ntable 'Refresh Source'\n\tisHidden\n"
    for name,kind in stage.items():
        content+=f'\n\tcolumn {quote(name)}\n\t\tdataType: {TYPES[kind][0]}\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: {name}\n'
    content+="\n\tpartition 'Refresh Source' = m\n\t\tmode: import\n\t\tsource =\n"+''.join('\t\t\t'+ln+'\n' for ln in m.splitlines())
    (definition/'tables/Refresh Source.tmdl').write_text(content,encoding='utf-8')
    meta=['Bundle Release ID','Source Modified UTC','Acquired UTC','Data Through','Model Refreshed UTC']
    content="/// Operational source and model freshness; independent of report slicers.\ntable 'Refresh Status'\n"
    for name,dax in {
        'Freshness summary': '"Data through " & SELECTEDVALUE(\'Refresh Status\'[Data Through], "pending refresh") & UNICHAR(10) & "Validated source data" & UNICHAR(10) & "Desktop: press Refresh"',
        'Refresh audit': '"Source modified (UTC): " & SELECTEDVALUE(\'Refresh Status\'[Source Modified UTC], "pending") & UNICHAR(10) & "Acquired (UTC): " & SELECTEDVALUE(\'Refresh Status\'[Acquired UTC], "pending") & UNICHAR(10) & "Model refreshed (UTC): " & SELECTEDVALUE(\'Refresh Status\'[Model Refreshed UTC], "pending")',
    }.items():
        content+=f'\n\tmeasure {quote(name)} = {dax}\n\t\tformatString: @\n\t\tdisplayFolder: Freshness\n'
    for name in meta:
        content+=f'\n\tcolumn {quote(name)}\n\t\tdataType: string\n\t\tsummarizeBy: none\n\t\tsourceColumn: [{name}]\n'
    projection=', '.join(mtext(c)+", 'Refresh Source'["+c+']' for c in meta)
    content+="\n\tpartition 'Refresh Status' = calculated\n\t\tmode: import\n\t\tsource = DISTINCT(SELECTCOLUMNS('Refresh Source', "+projection+'))\n'
    (definition/'tables/Refresh Status.tmdl').write_text(content,encoding='utf-8')
    model=definition/'model.tmdl'
    original='\n'.join(line for line in model.read_text().splitlines() if line not in ("ref table 'Refresh Source'","ref table 'Refresh Status'"))
    model.write_text(original.rstrip()+"\nref table 'Refresh Source'\nref table 'Refresh Status'\n",encoding='utf-8')
    return {'tables':27,'import_partitions':1,'calculated_tables':26,'stage_columns':len(stage),'endpoint':endpoint}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);p.add_argument('--endpoint',default='http://127.0.0.1:8781/v1/snapshot')
    a=p.parse_args();print(json.dumps(build(a.project,a.endpoint),indent=2))
