"""Drive the local MCP server over stdio, using only the standard library."""
import itertools
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
ids = itertools.count(1)


def rpc(method, **params):
    request = dict(jsonrpc='2.0', method=method, params=params)
    if not method.startswith('notifications/'):
        request['id'] = next(ids)
    print(json.dumps(request), file=client.stdin, flush=True)
    if 'id' in request:
        reply = json.loads(client.stdout.readline())
        assert reply['jsonrpc'] == '2.0' and reply['id'] == request['id'], reply
        return reply['result']


def call(name, **args):
    assert name in tools
    response = rpc('tools/call', name=name, arguments=args)
    assert not response.get('isError'), response
    block = response['content'][0]
    assert block['type'] == 'text'
    return [] if block['text'] == 'Nothing fits.' else json.loads(block['text'])


def exercise(query, expected=True):
    matches = call('search_motions', query=query)
    print(query, matches[0]['name'] if matches else 'Nothing fits.')
    cli = subprocess.check_output([sys.executable, '-I', root/'find.py', query], text=True).strip()
    assert matches == ([] if cli == 'Nothing fits.' else json.loads(cli))
    assert bool(matches) == expected
    if matches:
        move = call('get_motion', id=matches[0]['id'])
        for key in filter(None, [move['id'], move['partner']]):
            clip = call('get_motion', id=key)
            credit = call('get_credit', id=key)
            assert clip['credit'] == credit['credit'] and clip['license'] == credit['license']
            assert credit['credit'] in (root/'clips'/(key+'.credits.txt')).read_text(encoding='utf-8')
            assert (root/clip['path']).is_file() and clip['frames'] == move['frames']


with subprocess.Popen([sys.executable, '-I', root/'mcp_server.py'], stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE, text=True) as client:
    try:
        version = '2025-06-18'
        info = rpc('initialize', protocolVersion=version, capabilities={},
                   clientInfo={'name':'Local library client','version':'1.0'})
        assert info['protocolVersion'] == version and 'tools' in info['capabilities']
        assert info['serverInfo']['name'] == 'Project Motion'
        rpc('notifications/initialized')
        tools = {item['name'] for item in rpc('tools/list')['tools']}
        assert tools == {'search_motions','get_motion','get_credit'}
        for q in ['someone blocks a kick to the head','leg check','free punch animation for a game',
                  'looping walk','two people fighting','spinning back kick','front kick on a pad',
                  'push reaction','light push two steps','overarm throws','dodge left','zombie walk']:
            exercise(q)
        for q in ['two people hugging','person falls down stairs']:
            exercise(q, False)
        assert rpc('tools/call',name='get_motion',arguments={'id':'unknown'})['isError']
        assert rpc('ping') == {}
    finally:
        client.stdin.close()
        assert client.wait(timeout=5) == 0
