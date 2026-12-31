"""Move the cave scene into its only consumer, without a second APK copy."""
from base64 import b64encode
import json
MOVED=('prison.json','prison.bin','walk.bin')
def render(html, read):
    for name in MOVED:
        token='__CAVE72_'+name+'__'
        assert html.count(token)==1
        data=read(name)
        if name.endswith('.json'):
            assert json.loads(data)['items']
        html=html.replace(token,b64encode(data).decode('ascii'))
    return html
