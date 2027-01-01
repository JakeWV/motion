"""Local MCP stdio server. Each input line is one JSON-RPC message."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from find import search_motions,get_motion,get_credit

TOOLS={}
for name,description in [('search_motions','Search usable clips by plain words.'),
                         ('get_motion','Read one catalog ID, descriptions and timeline.'),
                         ('get_credit','Get the license, credit and changes for one ID.')]:
    key='query' if name=='search_motions' else 'id'
    props={key:{'type':'string'}}
    if key=='query':props['limit']={'type':'integer','minimum':1,'maximum':50}
    TOOLS[name]=dict(name=name,description=description,inputSchema=dict(type='object',properties=props,
                     required=[key],additionalProperties=False))


def dispatch(msg):
    if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0' or not isinstance(msg.get('method'),str):
        return dict(jsonrpc='2.0',id=None,error=dict(code=-32600,message='Invalid request'))
    if 'id' not in msg:return
    reply=dict(jsonrpc='2.0',id=msg['id'])
    method=msg['method']
    p=msg.get('params',{})
    if not isinstance(p,dict):return dict(reply,error=dict(code=-32602,message='Invalid params'))
    if method=='initialize':
        version=p.get('protocolVersion')
        if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):version='2025-06-18'
        result=dict(protocolVersion=version,capabilities={'tools':{}},serverInfo=dict(name='Project Motion',version='1.0'))
    elif method=='ping':result={}
    elif method=='tools/list':result=dict(tools=list(TOOLS.values()))
    elif method=='tools/call':
        try:
            name=p['name']
            args=p['arguments']
            schema=TOOLS[name]['inputSchema']
            key=schema['required'][0]
            if not isinstance(args,dict) or args.keys()-schema['properties'].keys() or not isinstance(args[key],str):raise ValueError
            limit=args.get('limit',10)
            if type(limit)!=int or not 1<=limit<=50:raise ValueError
            if name=='search_motions':data=search_motions(args[key],limit)
            elif name=='get_motion':data=get_motion(args[key])
            else:data=get_credit(args[key])
            result=dict(content=[dict(type='text',text=json.dumps(data,ensure_ascii=False) if data else 'Nothing fits.')])
        except (KeyError,ValueError,TypeError):
            result=dict(isError=True,content=[dict(type='text',text='Unknown tool, invalid arguments or missing motion ID.')])
    else:return dict(reply,error=dict(code=-32601,message='Method not found'))
    return dict(reply,result=result)


if __name__=='__main__':
    # Bytes, not text: requests are UTF-8 on every system, whatever the computer's own code page is.
    for line in sys.stdin.buffer:
        try:reply=dispatch(json.loads(line))
        except ValueError:reply=dict(jsonrpc='2.0',id=None,error=dict(code=-32700,message='Parse error'))
        if reply:print(json.dumps(reply),flush=True)
