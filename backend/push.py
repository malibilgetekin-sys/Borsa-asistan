"""Single-device pairing and FCM HTTP v1. No portfolio information in payloads."""
import json
import os
import re
import tempfile
from pathlib import Path
from http.client import HTTPSConnection


def settings():
    project=os.environ['FCM_PROJECT_ID']
    app=os.environ['FCM_APP_ID']
    sender=os.environ['FCM_SENDER_ID']
    key=os.environ['FCM_ANDROID_KEY']
    if not (re.fullmatch('[a-z][a-z0-9-]{4,28}[a-z0-9]',project)
            and re.fullmatch('[0-9]+',sender) and app.startswith('1:'+sender+':android:')
            and re.fullmatch('[A-Za-z0-9_-]{20,128}',key)):
        raise ValueError('invalid Firebase configuration')
    result=dict(project=project,app=app,sender=sender,key=key)
    package=os.getenv("FCM_ANDROID_PACKAGE")
    if package:
        if package not in ("com.kisiselborsa.asistani","com.kisiselborsa.asistani.migration"):
            raise ValueError("Invalid package")
        result["package"]=package
    return result


def token_ok(token):
    return isinstance(token,str) and bool(re.fullmatch('[a-zA-Z0-9_:-]{32,4096}',token))


def register(data):
    path=Path(os.environ['FCM_DEVICE_FILE'])
    if os.getenv('FCM_ANDROID_PACKAGE') and (not isinstance(data,dict) or data.get('package')!=settings()['package']):
        raise ValueError('wrong package')
    if not isinstance(data,dict) or not token_ok(data.get('token')) or data.get('project')!=settings()['project']:
        raise ValueError('invalid pairing')
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',delete=False) as f:
        f.write(data['token'])
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


class Firebase:
    def __init__(self):
        import google.auth
        from google.auth.transport.requests import Request
        self.credentials,_=google.auth.default(scopes=['https://www.googleapis.com/auth/firebase.messaging'])
        self.request=Request()
        self.project=os.environ['FCM_PROJECT_ID']
        if not re.fullmatch('[a-z][a-z0-9-]{4,28}[a-z0-9]',self.project):
            raise ValueError('invalid project')
        self.path=Path(os.environ['FCM_DEVICE_FILE'])

    def __call__(self,text):
        token=self.path.read_text().strip()
        if not token_ok(token):
            raise ValueError('invalid registration')
        headers={'Content-Type':'application/json'}
        url='/v1/projects/'+self.project+'/messages:send'
        self.credentials.before_request(self.request,'POST','https://fcm.googleapis.com'+url,headers)
        payload={'message':{'token':token,'notification':{'title':'BIST Asistanı','body':text},
                            'android':{'priority':'high','ttl':'15s'}}}
        conn=HTTPSConnection('fcm.googleapis.com',timeout=8)
        try:
            conn.request('POST',url,json.dumps(payload),headers)
            response=conn.getresponse()
            if response.status!=200 or not json.loads(response.read(65536)).get('name'):
                raise RuntimeError('FCM did not acknowledge')
        finally:
            conn.close()


def renew(data):
    import hmac
    if not isinstance(data,dict) or not token_ok(data.get('previous')) or not token_ok(data.get('token')):
        raise ValueError('missing previous registration')
    current=Path(os.environ['FCM_DEVICE_FILE']).read_text().strip()
    if not (hmac.compare_digest(current,data['previous']) or hmac.compare_digest(current,data['token'])):
        raise ValueError('pairing changed')
    register(data)
